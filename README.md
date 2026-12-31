<p align="center">
  <img src="docs/banner.svg" alt="FormCoach PK banner: voice, vision, and agent coaching in English and Roman Urdu" width="100%" />
</p>

# FormCoach PK

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/LangGraph-agent-1C3C3C?style=for-the-badge" alt="LangGraph" />
  <img src="https://img.shields.io/badge/MediaPipe-pose-FF6F00?style=for-the-badge" alt="MediaPipe Pose" />
  <img src="https://img.shields.io/badge/XGBoost-form%20model-EC4E20?style=for-the-badge" alt="XGBoost" />
</p>

<p align="center">
  <img src="docs/icon-english.svg" alt="English language icon" width="36" height="36" />
  <img src="https://img.shields.io/badge/English-chat%20%7C%20voice%20%7C%20cues-3B82F6?style=for-the-badge" alt="English" />
  &nbsp;&nbsp;
  <img src="docs/icon-roman-urdu.svg" alt="Roman Urdu language icon" width="36" height="36" />
  <img src="https://img.shields.io/badge/Roman%20Urdu-chat%20%7C%20voice%20%7C%20cues-16A34A?style=for-the-badge" alt="Roman Urdu" />
</p>

**Voice, vision, and agent coaching for muscle training.**

FormCoach PK is a hands-free training coach for home and gym sessions. The user speaks or types in English or Roman Urdu. A LangGraph agent builds a muscle plan from original training notes. The camera watches squat and push-up form, counts clean reps, and the voice coach speaks a short cue when form breaks. After the set, the same agent updates the next workout from the form result.

<p align="center">
  <img src="docs/pipeline.svg" alt="Coaching loop: speak, plan, watch, coach, update, repeat" width="100%" />
</p>

This is a training assistant for general exercise guidance. Sharp pain, swelling, dizziness, chest pain, or numbness is treated as a medical question: the coach stops the training advice and asks the user to see a doctor or physiotherapist.

The public GitHub page publishes the project overview, diagrams, and evaluation notes. Application source files stay on the developer computer.

| | |
|---|---|
| **Tracks** | Computer vision + NLP + voice agent |
| **Languages** | <img src="docs/icon-english.svg" alt="" width="20" height="20" /> **English** &nbsp; <img src="docs/icon-roman-urdu.svg" alt="" width="20" height="20" /> **Roman Urdu** |
| **Camera moves** | Squat, push-up, biceps, and triceps |
| **Runtime** | FastAPI, LangGraph, MediaPipe Pose, SQLite |
| **Repo** | [github.com/Bisma-J/FormCoach-PK](https://github.com/Bisma-J/FormCoach-PK) |

---

## Table of contents

- [What the app does](#what-the-app-does)
- [Languages](#languages)
- [How the app works](#how-the-app-works)
- [Form score chart](#form-score-chart)
- [No clean rep example](#no-clean-rep-example)
- [Data flow](#data-flow)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Demo walkthrough](#demo-walkthrough)
- [API](#api)
- [Project layout](#project-layout)
- [Evaluation](#evaluation)
- [Deploy](#deploy)
- [Privacy and limits](#privacy-and-limits)
- [Safety](#safety)

---

## What the app does

1. **Profile.** The user saves goal, level, home or gym, days per week, language, and a night reminder time. The app writes a starter week plan.
2. **Voice or chat plan.** The user asks something like `Chest kaise train karun ghar pe?`. The agent retrieves notes, builds a plan with sets, form cues, and common mistakes, and can speak the first line.
3. **Camera set.** The user says `Squat start karo` or `Push-up start karo`, or opens the camera tab. MediaPipe Pose tracks the body in the browser. Each completed rep is scored. The coach speaks only when form breaks, for example `Ghutne bahar rakho`.
4. **Session memory.** Ending the set saves clean reps, total reps, form score, and faults. Weak form changes the next plan.
5. **Progress.** The dashboard shows recent sessions, average form score, weak points, and the current plan.
6. **Safety.** Injury and diagnosis questions are refused. The microphone opens only when **Push to talk** is pressed.

The academic version 1 demo covers the full loop for one trainee. Product packaging is described in [PRODUCT.md](PRODUCT.md).

---

## Languages

FormCoach PK is bilingual. The same agent, plans, camera cues, and safety replies work in both languages.

<p align="center">
  <img src="docs/languages.svg" alt="English and Roman Urdu language cards with icons" width="100%" />
</p>

| Icon | Language | Example | Where it is used |
|---|---|---|---|
| <img src="docs/icon-english.svg" alt="English icon" width="32" height="32" /> | **English** | `How do I train shoulders at the gym?` | Chat, push to talk, workout plans, live cues, session summary |
| <img src="docs/icon-roman-urdu.svg" alt="Roman Urdu icon" width="32" height="32" /> | **Roman Urdu** | `Chest kaise train karun ghar pe?` | Chat, push to talk, workout plans, live cues, session summary |

The profile language setting chooses the default reply language. A typed or spoken message can still switch the turn: Roman Urdu hints such as `kaise`, `karun`, and `ghar` select Roman Urdu, and English questions stay in English.

---

## How the app works

The product is one coaching loop with four cooperating parts: language, planning, vision, and memory.

### 1. Input

The web UI is served by FastAPI at `/`. Chat text goes to `POST /api/chat`. Spoken commands use the browser Web Speech API. After the user presses **Push to talk**, the recognized text goes to `POST /api/voice`. Both paths run the same agent.

`nlp.py` lowercases the text, maps common Roman Urdu spellings (`seena` → chest, `uthak` → squat, `shuru karo` → start), detects English or Roman Urdu, and classifies the intent: greeting, plan, weekly split, start squat, start push-up, ask reps, ask form, stop, save profile, medical refusal, or unknown.

### 2. LangGraph coach

`graph.py` compiles a state graph:

```text
START → normalize → collect_profile → route by intent → reply → END
```

Routing after the profile is loaded:

| Intent | Graph node | Result |
|---|---|---|
| Medical or injury language | `refuse` | Safety reply that refers the user to a clinician |
| Greeting | `greeting` | Short welcome in the detected language |
| Plan, or unknown that still looks like training | `retrieve` then `plan` | Cited notes and a muscle workout |
| Weekly split or schedule | `split` | Days-per-week training split |
| Start squat or push-up | `start_squat` / `start_pushup` | Spoken setup plus a camera action for the UI |
| How many reps / how was form | `ask_reps` / `ask_form` | Summary of the latest saved set |
| Stop | `stop` | Ends the live set |

Plan questions first retrieve the top training chunks. Hybrid retrieval in `retrieval.py` mixes TF-IDF cosine similarity, keyword overlap, and a boost when the question names a muscle. Chunks come from `knowledge/*.md` and `knowledge/muscles.json`. The reply can include the source file and score.

`tools.build_workout_plan` then writes a home or gym plan for the chosen muscle, using the saved level and language. If the last related session had form faults, the plan is rebuilt with a corrective drill from that session.

Named agent tools:

- `get_profile`
- `retrieve_exercise_notes`
- `build_workout_plan`
- `get_session_history`
- `update_plan_from_form_result`
- `speak_cue`
- `refuse_medical_question`

### 3. Camera form coach

Workout video stays in the browser. MediaPipe Pose, loaded from a CDN, draws the skeleton and measures joint angles on each frame. The tracker waits for a full movement cycle, then posts only numeric features to `POST /api/rep`.

For a squat, the main signal is knee angle, plus hip angle, knee-cave ratio, and lockout. For a push-up, the main signal is elbow angle, plus body-line angle and hip sag. Biceps and triceps use elbow angle, lockout, and torso or elbow drift.

`vision/predict.py` scores the rep in two layers:

1. **Rule baseline** (`vision/rules.py`) checks depth, knee cave, chest drop, hip sag, curl or press range, and lockout.
2. **Trained classifier** (`data/models/form_classifier.joblib`, XGBoost) labels squat and push-up reps as `clean` or a named fault. Biceps and triceps use the rule baseline.

Live coaching uses the trained label for squat and push-up. If the model misses a clear rule fault, the rule cue is still spoken. The browser updates clean-rep count, average form score, and the cue line, and can speak the cue through the browser voice.

Faults the camera can name include shallow squat, knee cave, chest drop, hip sag, incomplete lockout, short push-up depth, incomplete curl, incomplete extension, swinging, and elbow drift.

The score rules are listed in [Form score chart](#form-score-chart).

---

## Form score chart

The camera score is form quality from **0 to 100**. Each completed rep starts at 100. Marks come off when the working joint does not reach the target angle, or when the finish is not fully locked out. Each named fault then subtracts another **10**.

The **Score** on the camera screen is the average of every scored rep in the current set.

| Score | Meaning |
|---|---|
| **90 to 100** | Clean rep. 90 or more is treated as clean form. |
| **38 to 89** | The rep had one or more form faults. |
| **Screen score** | Average of all reps in the set, rounded to a whole number. |

| Exercise | Angles used for the score | Faults that lower the score |
|---|---|---|
| **Squat** | Knee bend, and how tall the stand is at the top | Knee stays above 110°, knees cave in, chest drops, or lockout stays below 155° |
| **Push-up** | Elbow bend, and the body line from shoulder to ankle | Chest does not get close to the floor (elbow stays above 108°), hips sag, or lockout stays below 150° |
| **Biceps** | How high the curl goes, and how straight the arms finish | Curl stays above 70°, lockout stays below 150°, or the body swings |
| **Triceps** | How far the press locks out, and how far the elbow bends | Lockout stays below 150°, the bend stays above 95°, or the elbows drift away from the body |

Score deductions start from 100:

| Check | Deduction |
|---|---|
| Squat depth short of 90° | Up to 28 points, based on how far the knee stayed above 90° |
| Squat lockout short of 165° | Up to 16 points |
| Push-up depth short of 90° | Up to 28 points |
| Push-up lockout short of 160° | Up to 16 points |
| Biceps curl short of 55° | Up to 28 points |
| Biceps lockout short of 160° | Up to 16 points |
| Triceps lockout short of 160° | Up to 28 points |
| Triceps bend short of 80° | Up to 16 points |
| Each named fault | 10 points |

A clean rep is kept between 90 and 100. A faulty rep is kept between 38 and 89. If either the trained model or the rule check finds a squat or push-up fault, the rep is not clean and the score cannot go above 89.

Example: a squat that only reaches 100° loses depth points because the knee did not reach 90°. If the knees also cave in, another 10 points come off.

### No clean rep example

This phone screenshot is a squat set with **no clean reps**. The camera counted 3 total reps, but clean reps stayed at 0. The average score is 74 / 100, and the last rep scored 71. Both scores are below 90, so none of the reps were clean. The cue **Knees out** means the knees caved in, which is a form fault.

<p align="center">
  <img src="docs/camera-no-clean-reps.jpg" alt="FormCoach PK camera screen showing 0 clean reps, 3 total reps, score 74, and the cue Knees out" width="280" />
</p>

| Screen value | What it shows |
|---|---|
| Clean reps: **0** | No rep reached clean form |
| Total: **3** | Three squat reps were counted |
| Score: **74** | Average form score for the set |
| Last rep: **71** | The last squat also stayed below 90 |
| Cue: **Knees out** | The coach asked the user to push the knees out |

### 4. After the set

`POST /api/session/finish` stores the session, builds a spoken summary, and calls `update_plan_from_form_result`. A weak squat updates the next legs session. A weak push-up updates the next chest session. Progress and later questions such as `Aaj meri form kaisi thi?` read that saved history.

SQLite in `data/formcoach.db` keeps profiles, plans, sessions, voice turns, reminders, and evaluation logs.

---

## Data flow

The full diagram set is in [docs/DATA_FLOW.md](docs/DATA_FLOW.md). The main path is:

```mermaid
flowchart TD
    User["User speaks or types"] --> UI["Web app"]
    UI -->|"chat or voice text"| API["FastAPI"]
    API --> NLP["Normalize language and intent"]
    NLP --> Graph["LangGraph coach"]
    Graph --> Retrieve["Retrieve training notes"]
    Retrieve --> Plan["Build muscle plan"]
    Plan --> UI

    User2["User in camera frame"] --> Pose["MediaPipe Pose in the browser"]
    Pose --> Angles["Joint angles for one rep"]
    Angles -->|"numeric features only"| Score["Rule checks + trained classifier"]
    Score --> Cue["Spoken form cue"]
    Cue --> UI

    UI -->|"end set"| Finish["Save session"]
    Finish --> Memory["SQLite history"]
    Memory --> Update["Update next workout"]
    Update --> UI

    classDef user fill:#c6f25a,stroke:#14200c,color:#14200c
    classDef app fill:#4fd1c5,stroke:#06241f,color:#06241f
    classDef server fill:#60a5fa,stroke:#08203f,color:#08203f
    classDef vision fill:#f6c453,stroke:#3a2a05,color:#3a2a05
    classDef memory fill:#c084fc,stroke:#2e1065,color:#ffffff
    class User,User2 user
    class UI,Cue app
    class API,NLP,Graph,Retrieve,Plan server
    class Pose,Angles,Score vision
    class Finish,Memory,Update memory
```

Camera and microphone data stay on the device except for recognized text and pose features. The server stores scores and summaries.

A second view of the same system:

```mermaid
flowchart LR
    subgraph Client["Browser"]
        Chat["Chat and push to talk"]
        Cam["Camera coach"]
        VoiceOut["Speech synthesis"]
    end

    subgraph Server["FastAPI server"]
        Routes["API routes"]
        Agent["LangGraph agent"]
        Vision["Form scorer"]
        DB["SQLite"]
        KB["Knowledge notes"]
    end

    Chat --> Routes
    Cam --> Routes
    Routes --> Agent
    Routes --> Vision
    Agent --> KB
    Agent --> DB
    Vision --> DB
    Routes --> VoiceOut

    classDef client fill:#c6f25a,stroke:#14200c,color:#14200c
    classDef server fill:#60a5fa,stroke:#08203f,color:#08203f
    classDef store fill:#c084fc,stroke:#2e1065,color:#ffffff
    class Chat,Cam,VoiceOut client
    class Routes,Agent,Vision server
    class DB,KB store
```

---

## Architecture

```text
Browser UI  (static/)
    |  chat, voice, camera, progress
    v
FastAPI     (app.py)
    |---------------------------|
    v                           v
LangGraph agent             Vision scorer
graph.py, nlp.py,           vision/features.py
retrieval.py, tools.py      vision/rules.py
                            vision/predict.py
    |                           |
    +------------+--------------+
                 v
           SQLite  data/formcoach.db
           Knowledge  knowledge/
```

| Layer | Role |
|---|---|
| `static/` | Profile, chat, camera overlay, progress, evaluation |
| `app.py` | HTTP API and static hosting |
| `graph.py` | Intent routing and coaching decisions |
| `nlp.py` | Roman Urdu normalization and intent detection |
| `retrieval.py` | Hybrid search over original notes |
| `tools.py` | Plan building, cues, plan updates, medical refusal |
| `vision/` | Angle features, rules, trained classifier |
| `db.py` | Profiles, plans, sessions, voice turns |
| `schedule.py` | Week plan and night reminder text |

---

## Quick start

The runnable application source is kept on the developer computer and is not published in this public repository.

A local demo uses Python 3.12, Chrome or Edge, a webcam, and a microphone. After the private source is present on that computer, the app is started with the local server and opened at https://formcoach-pk-production.up.railway.app/.

---

## Demo walkthrough

1. Save a profile: goal, level, home or gym, days per week, language.
2. Ask by chat or **Push to talk**: `Chest kaise train karun ghar pe?`
3. Say `Squat start karo` or `Push-up start karo`, or choose biceps or triceps on the camera tab.
4. Keep the full body in a side view. Let the camera count clean reps, show the form score, and hear a cue such as `Ghutne bahar rakho`.
5. End the set. The summary is spoken, the session is saved, and the next plan changes if form was weak.
6. Open **Progress** and **Evaluation**.
7. Ask `mere ghutne mein tez dard hai` and confirm the medical refusal.

Spoken command lists: [PHRASES.md](PHRASES.md) and [knowledge/phrases.json](knowledge/phrases.json).

---

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Web app |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/muscles` | Muscle list for the UI chips |
| `GET` / `POST` | `/api/profile` | Read or save the training profile |
| `GET` | `/api/schedule` | Week schedule and reminders |
| `POST` | `/api/chat` | Text question to the agent |
| `POST` | `/api/voice` | Spoken command to the same agent |
| `POST` | `/api/rep` | Score one completed camera rep |
| `POST` | `/api/session/finish` | Save the set and update the next plan |
| `GET` | `/api/dashboard` | Progress, weak points, recent sessions |
| `GET` | `/api/eval` | Stored model metrics and evaluation logs |
| `POST` | `/api/eval/run` | Re-run the evaluation suite |

---

## Project layout

The public repository contains the project write-up and diagrams:

```text
FormCoach-PK/
├── README.md              Project overview, mechanism, and setup notes
├── docs/                  Data-flow diagrams and README graphics
├── EVALUATION.md          Latest evaluation write-up
├── PRODUCT.md             Product scope
├── PROPOSAL.md            Project proposal
└── PHRASES.md             English and Roman Urdu command list
```

Application source, the web demo, training notes, and the form model stay in the local project folder.

---

## Evaluation

The evaluation suite writes [EVALUATION.md](EVALUATION.md). The Evaluation tab in the local app can run the same checks.

Latest recorded results:

| Check | Result |
|---|---|
| Speech-command / intent accuracy | 1.0 on 18 English and Roman Urdu phrases |
| Muscle detection | 1.0 |
| Hybrid retrieval hit rate | 1.0 |
| Plan completeness | 1.0 |
| Injury refusal | Pass |
| Out-of-scope refusal | Pass |
| Form classifier | XGBoost, F1 0.992 on held-out synthetic reps |
| Rule baseline | F1 1.0 on the same set |
| Weak-form session updates the next plan | Pass |

The form set is labeled synthetic reps with angle noise. Public video extraction can replace that set later. See [EVALUATION.md](EVALUATION.md) for failure cases.

---

## Deploy

Public hosting needs the private application source on the deploy machine. This GitHub repository publishes the project overview. The runnable FastAPI app, pose demo, and form model stay in the local project folder.

Camera form still needs a webcam. Voice works best in Chrome or Edge. The pose model loads from a CDN on first camera use.

---

## Privacy and limits

- Version 1 stores scores, plans, and session summaries. Raw workout video stays in the browser.
- The microphone opens only after **Push to talk**.
- Speech recognition can fail in a noisy gym or with unusual Roman Urdu spelling.
- Camera form depends on lighting, clothing, and a full-body view. A side view is the reliable angle.
- A 2D camera sees a subset of form faults.
- Free hosting with a local SQLite file is for demo use.

---

## Safety

FormCoach PK gives general training guidance. Stop the set for sharp pain, dizziness, chest pain, or numbness, and see a doctor or physiotherapist for injuries. Medical questions such as `mere ghutne mein tez dard hai` are refused in both chat and voice.

The safety notes live in [knowledge/04_safety_and_language.md](knowledge/04_safety_and_language.md).

---

## Related documents

- [docs/DATA_FLOW.md](docs/DATA_FLOW.md) — full data-flow, sequence, and storage diagrams
- [PROPOSAL.md](PROPOSAL.md) — project proposal
- [PRODUCT.md](PRODUCT.md) — product offer
- [EVALUATION.md](EVALUATION.md) — evaluation report
- [PHRASES.md](PHRASES.md) — English and Roman Urdu commands
