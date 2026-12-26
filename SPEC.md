# Ramble — Project Spec & Progress (for AI handoff)

Last updated: 2026-12-26 (IST). Owner: Haadil Hayath Basha (basha), B.Tech CSE UG2, IIIT Sri City.
Repo: https://github.com/Haadil-IIITS/BolReport (main). Local PC copy: C:\Users\haadi\BolReport\ (backend\main.py, frontend\index.html). VM source: ~/workspace/projects/ramble/.

## What this is
Ramble — "Just ramble. We'll report it." Voice-first frontline reporting engine for EY Techathon 7.0, category **AI for Every Worker**, theme "AI for a Billion Voices".
Problem: ASHA/anganwadi/ANM frontline health workers do duplicate reporting (paper registers + multiple apps + WhatsApp), losing time and introducing errors. Evidence cited in submission: PMC qualitative study (Muzaffarpur) on dual reporting burden; ABDM provider-perspectives study (Karnataka/AP) on repeated entry across portals.
Solution flow: **Speak -> Show -> Generate -> Review**. Worker records a Hindi/Telugu/English (code-mixed) voice note and optionally photographs a register/board; system transcribes, extracts register fields, merges into a fixed report template, flags missing fields (never guesses), applies auditable red-flag rules, renders a Mermaid flowchart + checklist; supervisor approves/rejects. Nothing is auto-submitted anywhere.

## Honest status (do not overclaim)
- Prior pipeline proof: **FocusLens** (github.com/Haadil-IIITS/focuslens), student note-making app: shared window/tab audio only (never mic), board OCR + transcript -> styled notes with diagrams. Built locally; end-to-end trial with LSTM lecture video in C:\Users\haadi\OneDrive\Desktop\pr1 still not run/confirmed.
- Ramble engine: built 2026-12-26, demo verified end-to-end for typed transcript -> report (see Demo proof). Hindi voice transcription added same day; accuracy was poor with whisper `small`, upgraded to `large-v3-turbo` (downloaded, retest pending).
- EY Techathon: registered solo on Unstop (team 1/5, since 25 Dec 2026). Round 1 idea submission: user said already submitted 26 Dec 2026 (final report PDF: Ramble_AI_for_Every_Worker.pdf). Round 1 deadline 17 Jan 2027 11:59 PM IST; registration deadline 15 Jan 2027.
- No field deployment, no ASHA/anganwadi validation, no campus validation yet. All demo cases are mock/illustrative, labelled as such.
- Compute honesty: local qwen3.8:27b (17 GB, Ollama) will NOT run on workers' basic phones. Demo runs on laptop; deployment path is server/edge gateway. This was Claude's review flag #1; submission states it.

## Architecture
- Backend: Python FastAPI, single file backend/main.py. Frontend: single file frontend/index.html (vanilla JS, Mermaid CDN handDrawn theme).
- Endpoints: GET /health, POST /transcribe {audio_base64, language}, POST /extract (register photo -> JSON fields), POST /generate-report {worker, transcript, language, register?}, GET /reports, POST /reports/{id}/review {decision: approve|reject}, GET / (frontend), /static.
- Storage: SQLite backend/ramble.db (reports table). .gitignore excludes *.db, .env, __pycache__.
- Vision/text LLM: local Ollama http://localhost:11434, model auto-detected from installed models (prefers qwen-vl, then qwen3.8*, then qwen, then llava/vision); configured default qwen3.8:27b. Requests use think:false, temperature 0.2, keep_alive 30m, num_predict 350 for reports (speed tuning 26 Dec).
- Transcription: faster-whisper, model **large-v3-turbo**, download_root **D:\ramble-models** (external HDD, user instruction 26 Dec; model.bin 1.62 GB verified downloaded 26 Dec 16:24 IST). beam_size 5, vad_filter true, initial_prompt with domain words (ASHA, BP, dawai, bukhar, parso, ghar gayi). Language selectable: auto/hi/te/en.
- Audio capture: browser WebAudio -> 16 kHz mono WAV segments (MediaRecorder WebM failed with faster-whisper/PyAV `metadata_errors` TypeError; backend also has WAV-decode fallback via wave+numpy int16->float32). Ramble recording uses microphone WITH consent notice in UI (different from FocusLens window-only rule).
- Report template fields: person, location, finding, issue, action_taken, next_step, next_step_when, escalate_to, key_values[]. Missing fields flagged, not guessed.
- Red-flag rules (auditable, in code, tests in tests/test_ramble.py): BP >=140/90 -> high_bp escalate to supervisor/medical officer; medication-gap Hindi/English patterns (dawai band etc.) -> counsel/re-check within 2 days; fever pattern.
- Output: report table, red flags, missing fields, checklist, Mermaid flowchart, supervisor Approve/Reject.

## Demo proof (verified)
26 Dec 2026 ~15:23 IST, typed transcript: "Aaj Sunita ke ghar gayi, BP 150/95 hai, dawai kal se band hai, parso phir check karna hai", worker Meena (ASHA).
Generated: person Sunita, location Sunita's home, finding BP 150/95, issue high BP + medication lapse, action home visit + BP recorded, next step check BP again day after tomorrow, key values BP 150/95 + medication stopped, red flags high_bp + medication_gap, missing escalate_to flagged, checklist + supervisor review shown. Saved to ramble.db.
Counter-example same day 15:56 IST: Hindi voice note via whisper `small` mis-transcribed ("...बी बी एक सु पचास है, दवाई कल से बन दे है..."), report wrongly said issue "Vomiting", BP missed, no red flags. Do not approve/use that report. Fix: large-v3-turbo upgrade; retest pending.

## Key commits (BolReport main)
- 95dae93 Initial commit (README only)
- 4b28db4 Build Ramble engine: voice+photo report generation, red-flag rules, supervisor review
- 86fd7e3 Hindi/Telugu/English voice-note recording + transcription with language select
- 583938d whisper small for accuracy (superseded)
- b3784b0 Fix transcription: 16kHz WAV recording + WAV decode fallback
- 7937989 Speed: lower token budget, keep model loaded
- 6a352e8 whisper large-v3-turbo + beam search + domain prompt
- 3e7ea8f Download whisper model to external HDD D:\ramble-models
Pushes are snapshot pushes via GitHub connector (never use PATs pasted in chat; user pasted one 26 Dec, told to revoke).

## How to run (user PC, PowerShell)
```
cd C:\Users\haadi\BolReport\backend; python -m uvicorn main:app --port 8001
```
Frontend http://localhost:8001/ . Port 8001 because FocusLens uses 8000. If bind error 10048, old server still on 8001: kill by port then restart. First transcription loads large-v3-turbo from D:\ramble-models (external HDD must be plugged in). First report generation is slow (27B CPU model, 1-3 min); keep backend running between reports (keep_alive).
Requirements: fastapi, uvicorn, requests, faster-whisper.

## User rules (must follow)
- Do not download/install anything on user's machine without permission for that specific item; state size/free-key/limits first. (large-v3-turbo ~1.6 GB to D: was approved 26 Dec.)
- Act yourself, don't hand troubleshooting homework; if a physical step only user can do remains, reduce to one paste (clipboard command works well) and do everything around it.
- Lead status with done/not done/blocked/waiting. Volunteer progress; setup != working, say so.
- Don't push/publish without explicit say-so for that push (BolReport pushes above were authorized 26 Dec).
- FocusLens captures shared window/tab audio only, never microphone. Ramble voice notes are the exception (user-requested, consent notice).
- Don't use Antigravity when out of tokens (was quota-blocked 23 Dec; recheck before assuming reset).
- Face-replacement lip-sync redo: leave until user says retry.
- RL 10-images report due Wed 30 Dec 2026, daily reminders ~10:17 AM IST; exact instruction/images still needed from user. Stop reminders when user says submitted.

## Remaining / next steps
1. Retest Hindi voice note with large-v3-turbo: same Sunita line, check transcript accuracy (measure word errors vs spoken), then Generate; verify BP/red flags correct. Then Telugu transcript test.
2. Register-photo extraction test (/extract with a sample register image).
3. Supervisor Approve click verification.
4. Screenshot + 60-second demo video for later EY rounds; judge Q&A prep (compute feasibility answer above).
5. Campus validation: 15-min test with hostel/mess/maintenance staff, 5 questions, no personal data (pack: workspace/proactivity/bolreport-validation-pack.md). Only claim validation after it happens.
6. Consent/retention policy detail; measured metrics (time saved, error rate) — currently hypotheses only.
7. FocusLens trial (LSTM video) still open; local FocusLens commits e098c6c..1d07280 not pushed.
8. RL report (30 Dec) takes priority over Ramble polish until submitted.

## Related files
- workspace/goals/ey-techathon-7-0-bolreport-submission/files/: Ramble-structure-and-daywise-plan.md, BolReport-engine-spec-and-demo.md, BolReport_Voice-First-Frontline-Reporting.pdf (+rectified md), FocusLens-EY-Techathon-7-submission.md
- workspace/user/files/Ramble_AI_for_Every_Worker.pdf (user's final Round 1 report)
- demo/demo-cases.md (Hinglish BP, Telugu facility, normal case; mock)
- Claude review chat 26 Dec: 16 issues, biggest = 27B not on basic phones; rectified submission addressed citations/status/risks/solo roadmap.
