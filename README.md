# Ramble — Voice-First Frontline Reporting

**"Just ramble. We'll report it."**
EY Techathon 7.0 · AI for Every Worker · Theme: AI for a Billion Voices
Solo submission by Haadil Hayath Basha, B.Tech CSE (UG2), IIIT Sri City.

Frontline workers (ASHA/anganwadi, ANMs, field technicians) record field
information in code-mixed Hindi/Telugu/English voice notes and paper registers,
then re-key it into structured English forms across multiple portals.
Ramble turns one voice note + one register photo into a structured,
supervisor-reviewable report — no typing, no translation, no new app to learn.

## Flow
1. **Speak** — short voice note in the worker's own language mix (consent-first).
2. **Show** — photo of the register/form, if one exists.
3. **Generate** — faster-whisper transcription + local Ollama vision
   (qwen3.8:27b, auto-detected if another model is installed) read verbatim,
   template merge fills only spoken/visible fields, missing fields are flagged
   never guessed, auditable red-flag rules highlight risk values, Mermaid
   flow diagram + checklist attached.
4. **Review** — supervisor approves/edits in one tap. Nothing is auto-submitted.

## Status (honest)
- FocusLens voice+photo pipeline: built, working locally (lecture notes use case).
- Ramble engine (this repo): worker templates, red-flag rules, supervisor
  review — in active development for EY Techathon Round 1 (due 17 Jan 2027).
- No field deployment yet; impact claims are hypotheses to validate.
- Compute note: Round 1 demo runs locally on a laptop; a 27B model will not
  run on basic worker smartphones, so field deployment needs a server/edge
  gateway design (Round 2 decision).

## Run
```powershell
cd backend
python -m pip install -r ../requirements.txt
python -m uvicorn main:app --port 8000
```
Open http://localhost:8000/ — try the demo transcript in `demo/`.
Ollama must be running locally with a vision model pulled.

## API
- `GET /health`
- `POST /transcribe` {audio_base64}
- `POST /extract` {image_base64}
- `POST /generate-report` {worker, transcript|audio_base64, register|image_base64}
- `GET /reports`
- `POST /reports/{id}/review` {status: approved|rejected|draft, report?}

## Tests
```bash
python -m pytest tests/
```
