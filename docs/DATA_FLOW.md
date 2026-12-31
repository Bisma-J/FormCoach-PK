# FormCoach PK data flow

This document shows how information moves through the app: from the browser, through the FastAPI server and LangGraph coach, into SQLite, and back to the user as a plan, a spoken cue, or an updated workout.

The diagrams use [Mermaid](https://mermaid.js.org/). GitHub renders them in this file and in the [README](../README.md).

## 1. System context

The browser is the only place that sees the camera and the microphone. The server receives text, pose features, and session results. Workout video stays on the device.

```mermaid
flowchart LR
    User["User<br/>English or Roman Urdu"]
    Browser["Web app<br/>chat, voice, camera"]
    API["FastAPI<br/>app.py"]
    Agent["LangGraph coach<br/>graph.py"]
    Vision["Form scorer<br/>vision/"]
    Store["SQLite<br/>data/formcoach.db"]
    Notes["Training notes<br/>knowledge/"]

    User -->|"speak or type"| Browser
    User -->|"stand in frame"| Browser
    Browser -->|"text, profile, rep features"| API
    API --> Agent
    API --> Vision
    Agent --> Notes
    Agent --> Store
    Vision --> Store
    API -->|"plan, cue, summary"| Browser
    Browser -->|"spoken reply"| User
```

## 2. End-to-end coaching loop

```mermaid
flowchart TD
    A["Open the app"] --> B["Save training profile"]
    B --> C{"How does the user talk?"}
    C -->|"Type"| D["POST /api/chat"]
    C -->|"Push to talk"| E["Browser speech-to-text"]
    E --> F["POST /api/voice"]
    D --> G["LangGraph agent"]
    F --> G
    G --> H{"Intent"}
    H -->|"plan"| I["Retrieve notes and build muscle plan"]
    H -->|"start squat or push-up"| J["Open camera coach"]
    H -->|"medical question"| K["Refuse and refer to a clinician"]
    I --> L["Show plan and speak first line"]
    J --> M["MediaPipe Pose in the browser"]
    M --> N["Joint angles for each rep"]
    N --> O["POST /api/rep"]
    O --> P["Rules + trained classifier"]
    P --> Q["Live spoken cue if form breaks"]
    Q --> R["End set"]
    R --> S["POST /api/session/finish"]
    S --> T["Save session and update next plan"]
    T --> U["Progress and history"]
```

## 3. Agent data flow

Chat and voice use the same graph. Voice turns are also written to the voice log.

```mermaid
flowchart TD
    In["Incoming message"] --> N["normalize<br/>language, spelling, intent"]
    N --> P["collect_profile<br/>goal, level, place, language"]
    P --> R{"route by intent"}

    R -->|"refuse_medical"| Refuse["refuse_medical_question"]
    R -->|"greeting"| Greet["greeting"]
    R -->|"plan or unknown"| Ret["retrieve training notes"]
    R -->|"weekly_split"| Split["weekly split"]
    R -->|"start_squat / start_pushup"| Cam["camera action"]
    R -->|"ask_reps / ask_form"| Last["latest saved session"]
    R -->|"stop_set"| Stop["stop the set"]

    Ret --> Gate{"retrieval score high enough?"}
    Gate -->|"yes"| Plan["build_workout_plan"]
    Gate -->|"no, and off-topic"| Unknown["out-of-scope reply"]
    Plan --> Out["reply, speak text, citations, camera hint"]
    Refuse --> Out
    Greet --> Out
    Split --> Out
    Cam --> Out
    Last --> Out
    Stop --> Out
    Unknown --> Out
    Out --> UI["Chat UI and optional speech synthesis"]
```

## 4. Retrieval data flow

```mermaid
flowchart LR
    Q["User question"] --> Norm["Normalize Roman Urdu"]
    Norm --> TFIDF["TF-IDF cosine similarity"]
    Norm --> KW["Keyword overlap"]
    Norm --> Muscle["Muscle name boost"]
    Notes["knowledge/*.md"] --> Chunks["Section chunks"]
    Muscles["knowledge/muscles.json"] --> Chunks
    Chunks --> TFIDF
    Chunks --> KW
    TFIDF --> Mix["0.65 TF-IDF + 0.35 keyword + muscle boost"]
    KW --> Mix
    Muscle --> Mix
    Mix --> Top["Top 3 chunks with source and score"]
    Top --> Plan["Plan text cites the notes"]
```

## 5. Camera and form scoring

```mermaid
sequenceDiagram
    actor User
    participant Cam as Browser camera
    participant Pose as MediaPipe Pose
    participant Track as Rep tracker
    participant API as FastAPI /api/rep
    participant Score as vision.predict
    participant Rules as vision.rules
    participant Model as Trained classifier
    participant TTS as Speech synthesis

    User->>Cam: Start set, full body in frame
    Cam->>Pose: Video frames stay in the browser
    Pose->>Track: Landmarks and joint angles
    Track->>Track: Count a rep when the movement cycle completes
    Track->>API: Angle features only
    API->>Score: score_rep
    Score->>Rules: Baseline label and score
    Score->>Model: Squat and push-up label
    Score-->>API: clean flag, faults, cue, score
    API-->>Track: JSON result
    Track->>TTS: Speak a short cue when form breaks
    User->>Cam: End set
    Cam->>API: POST /api/session/finish
```

### Features sent for one rep

| Field | Meaning |
|---|---|
| `exercise` | `squat` or `pushup` |
| `min_primary` / `max_primary` | Smallest and largest main joint angle in the rep |
| `min_secondary` / `mean_secondary` | Supporting joint angles, such as hip or body line |
| `knee_cave_ratio` | How far the knees stay out during a squat |
| `lockout_angle` | Finish angle at the top of the rep |
| `duration_ms` | How long the rep took |
| `hip_high` | Hip-sag signal used on push-ups |

The browser keeps the video file. The API receives the angle features.

## 6. Session close and plan update

```mermaid
flowchart TD
    End["End set"] --> Pack["Totals: clean reps, form score, faults, cues"]
    Pack --> Save["Save session row in SQLite"]
    Save --> Weak{"Faults or low score?"}
    Weak -->|"yes"| Fix["Map the main fault to a next-session drill"]
    Weak -->|"no"| Keep["Keep the current muscle plan"]
    Fix --> Next["Write a new current plan"]
    Keep --> Summary["Spoken set summary"]
    Next --> Summary
    Summary --> Dash["Progress, history, and later plan questions"]
```

## 7. Stored data

```mermaid
erDiagram
    PROFILES ||--o{ PLANS : owns
    PROFILES ||--o{ SESSIONS : owns
    PROFILES ||--o{ VOICE_TURNS : owns
    PROFILES ||--o{ REMINDERS : owns
    PROFILES {
        string session_id
        string name
        string goal
        string level
        string place
        int days_per_week
        string language
    }
    PLANS {
        int id
        string muscle
        string plan_text
        int is_current
    }
    SESSIONS {
        int id
        string exercise
        int total_reps
        int clean_reps
        float form_score
        string summary
    }
    VOICE_TURNS {
        int id
        string user_text
        string reply
        string intent
    }
    REMINDERS {
        int id
        string weekday
        string fire_at
        string title
    }
```

SQLite lives at `data/formcoach.db`. That file is created on first run and is excluded from git.

## 8. Request map

| Browser action | Request | Server work | Response |
|---|---|---|---|
| Save profile | `POST /api/profile` | Store profile, build starter week plan | Profile, plan, schedule, reminders |
| Type a question | `POST /api/chat` | Run the LangGraph agent | Reply, spoken text, citations, camera action |
| Push to talk | `POST /api/voice` | Same agent, plus voice log | Same payload as chat |
| Finish one rep | `POST /api/rep` | Score pose features | Label, faults, cue, score |
| End a set | `POST /api/session/finish` | Save session, update next plan | Summary and next plan |
| Open progress | `GET /api/dashboard` | Aggregate sessions and weak points | Scores, history, current plan |
| Run evaluation | `POST /api/eval/run` | Score NLP, retrieval, vision, and the loop | Metrics report |
