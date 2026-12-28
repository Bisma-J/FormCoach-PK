# Project Proposal

**Project name:** FormCoach PK — Voice, Vision, and Agent Coaching for Muscle Training  
**Track:** CV + NLP  
**Student name:** [Your Name]  
**Reviewer:** [Faculty name]  
**Status:** Proposal for approval

---

## Executive summary

**The main idea:** FormCoach PK is a hands-free training coach. The user speaks in English or Roman Urdu, the agent builds a muscle plan, the camera checks squat and push-up form, and the voice agent coaches during the set. After the session, the same agent uses the form result to change the next workout.

This is the product loop:

**Speak → Plan → Watch → Coach by voice → Update the next session**

The project is submitted as a CV + NLP system with a voice agent, not as a chatbot and not as a camera demo alone.

---

## 1. Why this project is different

Most fitness tools stop at one step. FormCoach PK connects the full coaching cycle.

| Typical system | FormCoach PK |
|---|---|
| Chat app that writes a workout plan | Voice agent that talks with the user, builds the plan, and continues after training |
| Camera app that counts reps | Camera plus a trained form model, with spoken correction during the rep |
| English-only feedback | English and Roman Urdu speech, chat, and cues |
| One-time answer | Session memory that changes the next workout |
| Demo with no numbers | Evaluation of speech, agent decisions, retrieval, rep counting, and form classification |

**The difference in one line:** other systems tell the user what to do, or watch one exercise. FormCoach PK listens, plans, watches, speaks the correction, and learns from the session.

This matters in a real gym or home workout. The user cannot type while squatting. A voice agent can hear `ab squat start karo`, count the set, say `Ghutne bahar rakho`, and later explain what to fix next time.

---

## 2. Project description

FormCoach PK is a web application for people who train alone. It combines three parts:

1. **Voice and NLP agent** — understands spoken or typed English and Roman Urdu, collects the user profile, retrieves exercise notes, and builds a training plan.
2. **Computer vision coach** — tracks body pose during squat and push-up, counts clean reps, and scores form.
3. **Voice feedback agent** — speaks short cues during the set and a clear summary after the set.

Example:

- User says: `Chest kaise train karun ghar pe?`
- Agent replies by voice and text with a home chest plan.
- User says: `Push-up start karo.`
- Camera watches the set. Voice coach says: `Seena floor ke qareeb lao` or `Kamar seedhi rakho`.
- After the set, the agent says how many clean reps were done and what to improve.
- The next session plan is updated from that result.

The system is a training assistant. It does not diagnose injury. Pain, dizziness, or medical questions are refused, and the user is advised to see a doctor or physiotherapist.

---

## 3. Problem

Many people in Pakistan train without a personal trainer. A trainer does three things at once: explains the plan, watches the movement, and speaks a correction at the right moment. Current apps usually cover only one of those jobs, and often only in English.

A written plan is not enough if the squat is too shallow. A silent rep counter is not enough if the user does not know what to fix. A screen cue is hard to follow in the middle of a set. FormCoach PK is built around that missing coaching loop.

---

## 4. Target users

- Beginners training at home
- Gym members who train alone
- Users who prefer Roman Urdu
- Freelance trainers who want a spoken form report for clients

Version 1 is for the individual trainee. Trainer dashboards come later.

---

## 5. Voice agent

The voice agent is a core part of the proposal, not an extra button.

### What the user can say
- `Chest kaise train karun?`
- `Ghar pe legs ka plan do`
- `Squat start karo`
- `Kitni reps hui?`
- `Aaj meri form kaisi thi?`
- `Stop`

### What the voice agent does
- Converts speech to text
- Sends the request to the same LangGraph agent used by chat
- Speaks the plan, the live form cue, and the session summary
- Accepts short workout commands without typing
- Works in English and Roman Urdu

### Why voice belongs in this project
During squat or push-up, the user’s hands and eyes are busy. Voice is the natural coaching channel. It also makes the product usable on a phone placed on the floor, which is the normal camera setup.

### Voice safety
- The microphone is used only when the user starts voice mode
- Workout video is not uploaded by default
- Medical questions are still refused, even if spoken

---

## 6. System workflow

1. User starts the app and creates a profile: goal, level, home or gym, days per week, language.
2. User speaks or types how to train a muscle.
3. The agent normalizes Roman Urdu, detects intent, and asks for any missing detail.
4. Tools run: profile, retrieval, plan builder, session history, safety refusal.
5. The voice agent speaks the plan.
6. User starts squat or push-up by voice or button.
7. Computer vision tracks pose, counts reps, and classifies form.
8. The voice agent speaks a short cue only when form breaks.
9. After the set, the agent saves the result and updates the next plan.
10. The dashboard shows clean reps, form score, weak points, and progress.

---

## 7. Technical architecture

### Voice layer
- Speech-to-text for English and Roman Urdu commands
- Text-to-speech for plans, cues, and summaries
- Wake or push-to-talk mode so the mic is not always open
- Shared conversation state with the chat agent

### NLP agent
- LangGraph workflow: route → collect profile → retrieve → plan → coach session → update or refuse
- Roman Urdu normalization for common gym phrases
- Hybrid retrieval over original training notes, with citations
- Tools:
  - `get_profile`
  - `retrieve_exercise_notes`
  - `build_workout_plan`
  - `get_session_history`
  - `update_plan_from_form_result`
  - `speak_cue`
  - `refuse_medical_question`

### Computer vision
- Pose estimation provides body landmarks from webcam or phone camera
- Joint angles and tempo features for squat and push-up
- Trained classifier, such as XGBoost or a small LSTM, labels each rep as clean or faulty
- Fault labels: shallow squat, knee cave, chest drop, hip sag, incomplete lockout
- Rule-based angle checks remain as the baseline
- First version stores scores and session summaries, not raw workout video

### Application
- FastAPI backend
- Web interface for voice, chat, camera, and progress
- SQLite for profiles, plans, sessions, voice turns, and evaluation logs

---

## 8. Dataset and training plan

- Use a public squat and push-up video set with correct and incorrect form
- Extract pose landmarks and angle sequences
- Label reps for completion and main fault
- Split into train, validation, and unseen test videos
- Train the form classifier
- Keep a held-out set with different people, angles, and lighting
- Build a small spoken test set of English and Roman Urdu gym commands

If public labels are incomplete, a consented self-recorded set will be added for training and evaluation only.

---

## 9. Evaluation

The project will be judged with numbers, not only a live demo.

### Voice and NLP
- Speech-command accuracy on English and Roman Urdu test phrases
- Intent and muscle detection accuracy
- Retrieval hit rate
- Plan completeness
- Correct refusal on injury and out-of-scope questions
- Comparison: typed chat vs voice agent on the same questions
- Comparison: keyword baseline vs agent with retrieval and tools

### Computer vision
- Rep-count accuracy and off-by-one accuracy
- Form classification precision, recall, F1, and confusion matrix
- Comparison: rule-based angles vs trained classifier
- Error analysis for side view, front view, low light, and partial body in frame

### Coaching loop
- Cue timing: the spoken correction should arrive during the faulty rep, not after the set only
- A weak form session must change the next plan
- Full journey completion: speak, plan, train, hear summary, next session

---

## 10. Product and earning path

The academic system is also the first product. Voice makes it usable as a real coach, not only a student demo.

| Offer | User | What they get |
|---|---|---|
| Free | Anyone | One muscle plan, squat or push-up camera check, limited voice cues |
| Pro | Home and gym trainees | All muscles, full voice agent, history, weekly plan updates |
| Trainer pack | Freelance trainers | Client sessions, spoken summaries, and form reports |

A realistic first target is a small paid group of home trainees and freelance trainers. The product sells training feedback, not medical diagnosis.

---

## 11. Scope

### In scope for version 1
- English and Roman Urdu chat and voice
- Muscle plans for chest, back, shoulders, biceps, triceps, legs, and core
- Camera coaching for squat and push-up
- Live spoken form cues
- Trained form model plus rule baseline
- Session history and plan update
- Safety refusal
- Evaluation report and working demo

### Out of scope for version 1
- Full gym management
- Medical diagnosis or rehab prescription
- All gym machines and barbell lifts
- Native app-store launch
- Always-on listening in the background

---

## 12. Deliverables

- Working web demo with voice, chat, and camera
- Source code and setup guide
- Training notes and Roman Urdu phrase list
- Spoken command test set
- Trained form model and baseline comparison
- Evaluation report with metrics and failure cases
- Short product note: free vs Pro features

---

## 13. Risks and limits

- Speech recognition can fail on noisy gyms and varied Roman Urdu spelling
- Camera form depends on lighting, clothing, and a full-body view
- A 2D camera cannot see every fault
- Voice cues must stay short, or they will interrupt the set
- The system is a coach aid. A human trainer remains necessary for pain, injury, and advanced lifting

---

## 14. Success criteria

The project is successful if:

- A user can speak in Roman Urdu and receive a usable muscle plan
- The camera can count squat and push-up reps and flag the main form faults
- The voice agent can start a set, speak a correction, and give a session summary
- The trained model is compared with the rule baseline on unseen videos
- The agent updates the next plan from session results
- Unsafe medical questions are refused
- The demo, metrics, and limitations are shown clearly

---

## 15. Approval-sheet paragraph

FormCoach PK is a CV + NLP training assistant with a voice agent for people who train alone. The user speaks or types in English or Roman Urdu and asks how to train a muscle. A LangGraph agent collects the profile, retrieves exercise notes, and builds a plan. The camera tracks squat or push-up pose, counts clean reps, and scores form with a trained classifier compared against a rule-based baseline. During the set, the voice agent speaks short Roman Urdu or English corrections. Session results are saved and used to adjust the next workout. The system refuses medical diagnosis and is evaluated on speech commands, chat quality, retrieval, rep counting, form classification, and the full coaching loop. The same product can later be offered as low-cost voice coaching for home trainees and freelance trainers.
