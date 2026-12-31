"""Ramble — voice-first frontline reporting engine.

Speak (voice note) -> Show (register photo) -> Generate (structured report)
-> Review (supervisor approve/edit). Local-first: faster-whisper transcription,
Ollama vision (auto-detected installed model), template merge that flags
missing fields instead of guessing, auditable red-flag rules, Mermaid diagram.
Nothing is auto-submitted anywhere.
"""
import base64
import json
import os
import re
import sqlite3
import tempfile
import time
from typing import Optional

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_VISION_MODEL", "qwen3.8:27b")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "large-v3-turbo")
WHISPER_DOWNLOAD_ROOT = os.environ.get("WHISPER_DOWNLOAD_ROOT", r"D:\ramble-models")
DB_PATH = os.path.join(os.path.dirname(__file__), "ramble.db")
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

app = FastAPI(title="Ramble")

_resolved_model = None
_whisper = None


def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at REAL, worker TEXT, transcript TEXT,
            register_json TEXT, report_json TEXT, status TEXT DEFAULT 'draft')"""
    )
    return conn


def _installed_models():
    try:
        tags = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5).json()
        return [(m["name"], m.get("size", 0)) for m in tags.get("models", [])]
    except Exception:
        return []


def resolve_model(mode: str = "full") -> str:
    """full = configured model; light = smallest installed model (low-resource)."""
    models = _installed_models()
    names = [n for n, _ in models]
    if mode == "light" and models:
        return min(models, key=lambda x: x[1])[0]
    if OLLAMA_MODEL in names:
        return OLLAMA_MODEL
    pref = [n for n in names if "qwen" in n.lower()] or names
    return pref[0] if pref else OLLAMA_MODEL


def call_ollama(prompt: str, image_b64: Optional[str] = None,
                num_predict: int = 700, timeout: int = 300, mode: str = "full") -> str:
    msg = {"role": "user", "content": prompt}
    if image_b64:
        msg["images"] = [image_b64.split(",", 1)[-1]]
    r = requests.post(
        f"{OLLAMA_HOST}/api/chat",
        json={"model": resolve_model(mode), "messages": [msg], "stream": False,
              "think": False, "keep_alive": "30m", "options": {"num_predict": num_predict, "temperature": 0.2}},
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def transcribe(audio_b64: str, language: str = None) -> dict:
    global _whisper
    raw = base64.b64decode(audio_b64.split(",", 1)[-1])
    suffix = ".wav" if raw[:4] == b"RIFF" else ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(raw)
        path = f.name
    try:
        if _whisper is None:
            from faster_whisper import WhisperModel
            _whisper = WhisperModel(WHISPER_MODEL, device="cpu", download_root=WHISPER_DOWNLOAD_ROOT)
        kwargs = {"vad_filter": True, "beam_size": 5, "initial_prompt": "ASHA worker report, Hindi Telugu English mix, BP, dawai, bukhar, parso, ghar gayi."}
        if language and language != "auto":
            kwargs["language"] = language
        try:
            segments, info = _whisper.transcribe(path, **kwargs)
            segments = list(segments)
        except TypeError:
            # PyAV/faster-whisper version mismatch on some containers:
            # decode 16kHz mono WAV ourselves and pass raw samples.
            import wave as _wave
            import numpy as _np
            with _wave.open(path) as w:
                frames = w.readframes(w.getnframes())
                audio = _np.frombuffer(frames, dtype=_np.int16).astype(_np.float32) / 32768.0
            segments, info = _whisper.transcribe(audio, **kwargs)
            segments = list(segments)
        return {"transcript": " ".join(s.text.strip() for s in segments).strip(),
                "language": getattr(info, "language", language or "auto"),
                "language_probability": getattr(info, "language_probability", None)}
    finally:
        os.unlink(path)


def extract_register(image_b64: str, mode: str = "full") -> dict:
    prompt = (
        "Read this register/form photo verbatim. Return ONLY JSON with keys: "
        "person_name, location, date, previous_values (list of strings), "
        "other_fields (object). Use null for anything not visible. "
        "Preserve exact values, do not infer."
    )
    text = call_ollama(prompt, image_b64, num_predict=500, mode=mode)
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return {"raw": text}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {"raw": text}


# --- Red-flag rules: explicit, auditable, separate from the LLM ---
def red_flags(transcript: str, register: dict) -> list:
    flags = []
    text = transcript.lower()
    bp = re.search(r"(\d{2,3})\s*(?:/|by|बाय|x)\s*(\d{2,3})", text)
    if bp and (int(bp.group(1)) >= 140 or int(bp.group(2)) >= 90):
        flags.append({"type": "high_bp", "value": f"{bp.group(1)}/{bp.group(2)}",
                      "action": "Escalate to supervisor / medical officer"})
    if re.search(r"dawai.*band|medicine.*stop|missed.*dose|dawa.*nahi|दवाई.*(बंद|बंध|नहीं)|दवा.*(बंद|बंध|नहीं)|mandulu.*aap|మందులు.*ఆప", text):
        flags.append({"type": "medication_gap", "value": "medication stopped/missed",
                      "action": "Counsel and re-check within 2 days"})
    if re.search(r"bukhar|fever|temperature|बुखार|jwaram|జ్వరం", text):
        flags.append({"type": "fever", "value": "fever reported",
                      "action": "Refer for examination"})
    return flags


def generate_report(transcript: str, register: dict, worker: str, mode: str = "full") -> dict:
    flags = red_flags(transcript, register)
    prompt = f"""Create a structured frontline-worker report ONLY from the transcript and register data below.
Never invent values. If a field is not supported, set it to "not stated".
Return ONLY JSON with keys: person, location, finding, key_values (list of strings),
issue, action_taken, next_step, next_step_when, escalate_to.
Transcript may be Hindi/Telugu/English code-mixed (Roman or native script). Glossary: ee roju=today, intiki vellanu=went to house, mandulu=medicine, aapesindi=stopped, ellundi=day after tomorrow, malli=again, check cheyyali=must check, aaj=today, ghar gayi=went home, dawai=medicine, band=stopped, parso=day after tomorrow. Person is only the person's name, never include time words like ee roju/aaj.

Transcript: {transcript}
Register: {json.dumps(register)}
"""
    text = call_ollama(prompt, num_predict=350, mode=mode)
    m = re.search(r"\{.*\}", text, re.S)
    report = {}
    if m:
        try:
            report = json.loads(m.group(0))
        except json.JSONDecodeError:
            report = {}
    for k in ["person", "location", "finding", "issue", "action_taken",
              "next_step", "next_step_when", "escalate_to"]:
        report.setdefault(k, "not stated")
    report.setdefault("key_values", [])
    report["worker"] = worker
    report["mode"] = mode
    report["model"] = resolve_model(mode)
    report["red_flags"] = flags
    report["missing_fields"] = [k for k, v in report.items()
                                 if v == "not stated"]
    esc = "Escalate" if flags else "Close"
    report["diagram"] = (
        "flowchart TD\n"
        "  A[Visit] --> B[Finding recorded]\n"
        "  B --> C[Action taken]\n"
        f"  C --> D[Re-check]\n  D --> E[{esc}]"
    )
    report["checklist"] = [
        "Supervisor review", "Confirm next step date",
    ] + [f["action"] for f in flags]
    return report


class ReportRequest(BaseModel):
    worker: str = "worker"
    transcript: Optional[str] = None
    audio_base64: Optional[str] = None
    image_base64: Optional[str] = None
    register: Optional[dict] = None
    language: Optional[str] = None  # hi | te | en | auto
    mode: str = "full"  # full | light (smallest installed model)


class ReviewRequest(BaseModel):
    status: str  # approved | rejected | draft
    report: Optional[dict] = None


@app.get("/health")
def health():
    return {"status": "ok", "model": resolve_model(), "light_model": resolve_model("light"), "installed_models": [n for n, _ in _installed_models()]}


@app.post("/transcribe")
def api_transcribe(req: ReportRequest):
    if not req.audio_base64:
        raise HTTPException(400, "audio_base64 required")
    try:
        return transcribe(req.audio_base64, req.language)
    except ImportError:
        raise HTTPException(503, "faster-whisper not installed: pip install faster-whisper")
    except Exception as e:
        raise HTTPException(500, f"transcription failed: {e}")


@app.post("/extract")
def api_extract(req: ReportRequest):
    if not req.image_base64:
        raise HTTPException(400, "image_base64 required")
    try:
        return {"register": extract_register(req.image_base64, req.mode), "mode": req.mode, "model": resolve_model(req.mode)}
    except Exception as e:
        raise HTTPException(503, f"vision extraction failed (is Ollama running?): {e}")


@app.post("/generate-report")
def api_generate(req: ReportRequest):
    transcript = req.transcript or ""
    if req.audio_base64 and not transcript:
        transcript = transcribe(req.audio_base64, req.language)["transcript"]
    register = req.register or {}
    if req.image_base64 and not register:
        register = extract_register(req.image_base64, req.mode)
    if not transcript and not register:
        raise HTTPException(400, "provide transcript/audio and/or register/image")
    try:
        report = generate_report(transcript, register, req.worker, req.mode)
    except Exception as e:
        raise HTTPException(503, f"report generation failed (is Ollama running?): {e}")
    conn = _db()
    cur = conn.execute(
        "INSERT INTO reports(created_at, worker, transcript, register_json, report_json) VALUES(?,?,?,?,?)",
        (time.time(), req.worker, transcript, json.dumps(register), json.dumps(report)),
    )
    conn.commit()
    rid = cur.lastrowid
    conn.close()
    return {"id": rid, "transcript": transcript, "register": register,
            "report": report, "status": "draft"}


@app.get("/reports")
def list_reports():
    conn = _db()
    rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    conn.close()
    return [{"id": r["id"], "created_at": r["created_at"], "worker": r["worker"],
             "status": r["status"], "report": json.loads(r["report_json"])}
            for r in rows]


@app.post("/reports/{rid}/review")
def review(rid: int, req: ReviewRequest):
    if req.status not in ("approved", "rejected", "draft"):
        raise HTTPException(400, "status must be approved|rejected|draft")
    conn = _db()
    row = conn.execute("SELECT * FROM reports WHERE id=?", (rid,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "report not found")
    report_json = json.dumps(req.report) if req.report else row["report_json"]
    conn.execute("UPDATE reports SET status=?, report_json=? WHERE id=?",
                 (req.status, report_json, rid))
    conn.commit()
    conn.close()
    return {"id": rid, "status": req.status}


@app.get("/")
def index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
