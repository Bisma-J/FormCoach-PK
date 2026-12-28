# FormCoach PK

Voice, vision, and agent coaching for muscle training.

The user speaks or types in English or Roman Urdu. A LangGraph agent builds a muscle plan. The camera checks squat and push-up form. The voice coach speaks a short cue when form breaks. After the set, the same agent updates the next workout.

This is a training assistant. It does not diagnose injury.

## What you can demo

1. Save a profile: goal, level, home or gym, days per week, language.
2. Ask by chat or **Push to talk**: `Chest kaise train karun ghar pe?`
3. Say `Squat start karo` or `Push-up start karo`.
4. Let the camera count clean reps and hear a cue such as `Ghutne bahar rakho`.
5. End the set. The summary is spoken, the session is saved, and the next plan changes if form was weak.
6. Open **Progress** and **Evaluation**.
7. Ask `mere ghutne mein tez dard hai` and confirm the medical refusal.

## Setup

```powershell
cd "D:\AI Bootcamp 19\Muscle_Coach_Agent"
python -m pip install -r requirements.txt
python -m vision.train
python -m evaluation.run_eval
python -m pytest test_agent.py -q
python -m uvicorn app:app --reload
```

Or double-click `start.bat`.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Do not open `static/index.html` directly. The chat, plan, and camera only work through the running server.

## Mobile demo on Render

1. Create a private GitHub repo and upload this project.
2. On [Render](https://dashboard.render.com), choose **New → Web Service** and connect that repo.
3. Use the **Free** plan.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
6. After deploy, open the `https://....onrender.com` link in Chrome on the phone.

The first visit can take about a minute if the free app was sleeping. Saved profiles use SQLite on the server disk, so they can reset when the free app sleeps or redeploys. That is fine for a short demo.

Camera form needs a webcam. The pose model loads from a CDN on first use, so allow camera permission and keep internet on for that first load. Voice uses the browser microphone and works best in Chrome or Edge. The mic opens only when you press **Push to talk**. Workout video is not uploaded.

## Project layout

- `app.py` — FastAPI routes for profile, chat, voice, rep scoring, sessions, dashboard, and evaluation
- `graph.py` — LangGraph workflow: route, profile, retrieve, plan, coach, update, refuse
- `tools.py` — `get_profile`, `retrieve_exercise_notes`, `build_workout_plan`, `get_session_history`, `update_plan_from_form_result`, `speak_cue`, `refuse_medical_question`
- `nlp.py` — Roman Urdu normalization and intent detection
- `retrieval.py` — hybrid retrieval with citations
- `vision/` — rule baseline, trained form classifier, and scoring
- `knowledge/` — training notes and the spoken command list
- `static/` — web demo
- `data/formcoach.db` — profiles, plans, sessions, voice turns, evaluation logs

## Spoken commands

See `knowledge/phrases.json` and `PHRASES.md`.

## Limits

- Speech recognition can fail in a noisy gym or with unusual Roman Urdu spelling.
- Camera form depends on lighting, clothing, and a full-body view.
- A 2D camera cannot see every fault.
- Version 1 stores scores and summaries, not raw workout video.
