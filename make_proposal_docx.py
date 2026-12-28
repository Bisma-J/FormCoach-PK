from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

doc = Document()

for section in doc.sections:
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.95)
    section.right_margin = Inches(0.95)
    section.header_distance = Cm(0.6)
    section.footer_distance = Cm(0.6)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)
style._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

GREEN = RGBColor(0x1B, 0x3A, 0x12)
ACCENT = "1B3A12"
LIGHT = "EAF3DC"
GOLD = "F4F1E4"


def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def set_run_font(run, size=11, bold=False, color=None, italic=False):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_heading_styled(text, level=1):
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = GREEN
        run.font.name = "Calibri"
    return heading


def add_para(text, *, bold=False, italic=False, size=11, space_after=8, center=False):
    paragraph = doc.add_paragraph()
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.space_before = Pt(0)
    return paragraph


def add_bullets(items):
    for item in items:
        paragraph = doc.add_paragraph(item, style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)


def add_numbers(items):
    for item in items:
        paragraph = doc.add_paragraph(item, style="List Number")
        paragraph.paragraph_format.space_after = Pt(3)


def add_table(headers, rows, header_fill=ACCENT):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                set_run_font(run, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(cell, header_fill)
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            table.rows[r].cells[c].text = value
            if r % 2 == 0:
                shade(table.rows[r].cells[c], "F7FAF2")
    doc.add_paragraph()
    return table


def add_callout(title, body):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.rows[0].cells[0]
    shade(cell, LIGHT)
    cell.text = ""
    p1 = cell.paragraphs[0]
    r1 = p1.add_run(title)
    set_run_font(r1, size=12, bold=True, color=GREEN)
    p2 = cell.add_paragraph()
    r2 = p2.add_run(body)
    set_run_font(r2, size=11)
    doc.add_paragraph()


# Header / footer
header = doc.sections[0].header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = header.add_run("FormCoach PK  |  Project Proposal  |  CV + NLP")
set_run_font(hr, size=9, color=RGBColor(0x5B, 0x6B, 0x52))

footer = doc.sections[0].footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = footer.add_run("Confidential academic proposal  ·  Replace student and reviewer names before submission")
set_run_font(fr, size=9, color=RGBColor(0x5B, 0x6B, 0x52))

# Cover
add_para("PROJECT PROPOSAL", bold=True, size=14, center=True, space_after=4)
add_para("FormCoach PK", bold=True, size=26, center=True, space_after=2)
add_para(
    "Voice, Vision, and Agent Coaching for Muscle Training",
    size=14,
    center=True,
    space_after=10,
)
add_para(
    "A hands-free coach that listens, plans, watches, and speaks the correction.",
    italic=True,
    size=12,
    center=True,
    space_after=14,
)

meta = [
    ("Project name", "FormCoach PK — Voice, Vision, and Agent Coaching for Muscle Training"),
    ("Track", "CV + NLP"),
    ("Student name", "[Your Name]"),
    ("Reviewer", "[Faculty name]"),
    ("Status", "Proposal for approval"),
]
table = doc.add_table(rows=len(meta), cols=2)
table.style = "Table Grid"
for i, (key, value) in enumerate(meta):
    table.rows[i].cells[0].text = key
    table.rows[i].cells[1].text = value
    for paragraph in table.rows[i].cells[0].paragraphs:
        for run in paragraph.runs:
            run.bold = True
    shade(table.rows[i].cells[0], LIGHT)
doc.add_paragraph()

add_heading_styled("Executive summary")
add_callout(
    "THE MAIN IDEA",
    "FormCoach PK is a hands-free training coach. The user speaks in English or Roman Urdu, the agent builds a muscle plan, the camera checks squat and push-up form, and the voice agent coaches during the set. After the session, the same agent uses the form result to change the next workout.",
)
add_para("Product loop:  Speak  →  Plan  →  Watch  →  Coach by voice  →  Update the next session", bold=True)
add_para(
    "The project is submitted as a CV + NLP system with a voice agent. It is not a chatbot alone, and it is not a camera demo alone."
)

add_heading_styled("1. Why this project is different")
add_para(
    "Most fitness tools stop at one step. FormCoach PK connects the full coaching cycle."
)
add_table(
    ["Typical system", "FormCoach PK"],
    [
        [
            "Chat app that writes a workout plan",
            "Voice agent that talks with the user, builds the plan, and continues after training",
        ],
        [
            "Camera app that counts reps",
            "Camera plus a trained form model, with spoken correction during the rep",
        ],
        ["English-only feedback", "English and Roman Urdu speech, chat, and cues"],
        ["One-time answer", "Session memory that changes the next workout"],
        [
            "Demo with no numbers",
            "Evaluation of speech, agent decisions, retrieval, rep counting, and form classification",
        ],
    ],
)
add_callout(
    "THE DIFFERENCE IN ONE LINE",
    "Other systems tell the user what to do, or watch one exercise. FormCoach PK listens, plans, watches, speaks the correction, and learns from the session.",
)
add_para(
    "This matters in a real gym or home workout. The user cannot type while squatting. A voice agent can hear “ab squat start karo”, count the set, say “Ghutne bahar rakho”, and later explain what to fix next time."
)

add_heading_styled("2. Project description")
add_para("FormCoach PK is a web application for people who train alone. It combines three parts:")
add_bullets(
    [
        "Voice and NLP agent — understands spoken or typed English and Roman Urdu, collects the user profile, retrieves exercise notes, and builds a training plan.",
        "Computer vision coach — tracks body pose during squat and push-up, counts clean reps, and scores form.",
        "Voice feedback agent — speaks short cues during the set and a clear summary after the set.",
    ]
)
add_para("Example journey", bold=True)
add_bullets(
    [
        "User says: “Chest kaise train karun ghar pe?”",
        "Agent replies by voice and text with a home chest plan.",
        "User says: “Push-up start karo.”",
        "Camera watches the set. Voice coach says: “Seena floor ke qareeb lao” or “Kamar seedhi rakho”.",
        "After the set, the agent says how many clean reps were done and what to improve.",
        "The next session plan is updated from that result.",
    ]
)
add_para(
    "The system is a training assistant. It does not diagnose injury. Pain, dizziness, or medical questions are refused, and the user is advised to see a doctor or physiotherapist."
)

add_heading_styled("3. Problem")
add_para(
    "Many people in Pakistan train without a personal trainer. A trainer does three things at once: explains the plan, watches the movement, and speaks a correction at the right moment. Current apps usually cover only one of those jobs, and often only in English."
)
add_para(
    "A written plan is not enough if the squat is too shallow. A silent rep counter is not enough if the user does not know what to fix. A screen cue is hard to follow in the middle of a set. FormCoach PK is built around that missing coaching loop."
)

add_heading_styled("4. Target users")
add_bullets(
    [
        "Beginners training at home",
        "Gym members who train alone",
        "Users who prefer Roman Urdu",
        "Freelance trainers who want a spoken form report for clients",
    ]
)
add_para("Version 1 is for the individual trainee. Trainer dashboards come later.")

add_heading_styled("5. Voice agent")
add_para("The voice agent is a core part of the proposal, not an extra button.")
add_heading_styled("What the user can say", 2)
add_bullets(
    [
        "Chest kaise train karun?",
        "Ghar pe legs ka plan do",
        "Squat start karo",
        "Kitni reps hui?",
        "Aaj meri form kaisi thi?",
        "Stop",
    ]
)
add_heading_styled("What the voice agent does", 2)
add_bullets(
    [
        "Converts speech to text",
        "Sends the request to the same LangGraph agent used by chat",
        "Speaks the plan, the live form cue, and the session summary",
        "Accepts short workout commands without typing",
        "Works in English and Roman Urdu",
    ]
)
add_heading_styled("Why voice belongs in this project", 2)
add_para(
    "During squat or push-up, the user’s hands and eyes are busy. Voice is the natural coaching channel. It also makes the product usable on a phone placed on the floor, which is the normal camera setup."
)
add_heading_styled("Voice safety", 2)
add_bullets(
    [
        "The microphone is used only when the user starts voice mode",
        "Workout video is not uploaded by default",
        "Medical questions are still refused, even if spoken",
    ]
)

add_heading_styled("6. System workflow")
add_numbers(
    [
        "User starts the app and creates a profile: goal, level, home or gym, days per week, language.",
        "User speaks or types how to train a muscle.",
        "The agent normalizes Roman Urdu, detects intent, and asks for any missing detail.",
        "Tools run: profile, retrieval, plan builder, session history, safety refusal.",
        "The voice agent speaks the plan.",
        "User starts squat or push-up by voice or button.",
        "Computer vision tracks pose, counts reps, and classifies form.",
        "The voice agent speaks a short cue only when form breaks.",
        "After the set, the agent saves the result and updates the next plan.",
        "The dashboard shows clean reps, form score, weak points, and progress.",
    ]
)

add_heading_styled("7. Technical architecture")
add_heading_styled("Voice layer", 2)
add_bullets(
    [
        "Speech-to-text for English and Roman Urdu commands",
        "Text-to-speech for plans, cues, and summaries",
        "Wake or push-to-talk mode so the mic is not always open",
        "Shared conversation state with the chat agent",
    ]
)
add_heading_styled("NLP agent", 2)
add_bullets(
    [
        "LangGraph workflow: route → collect profile → retrieve → plan → coach session → update or refuse",
        "Roman Urdu normalization for common gym phrases",
        "Hybrid retrieval over original training notes, with citations",
        "Tools: get_profile, retrieve_exercise_notes, build_workout_plan, get_session_history, update_plan_from_form_result, speak_cue, refuse_medical_question",
    ]
)
add_heading_styled("Computer vision", 2)
add_bullets(
    [
        "Pose estimation provides body landmarks from webcam or phone camera",
        "Joint angles and tempo features for squat and push-up",
        "Trained classifier, such as XGBoost or a small LSTM, labels each rep as clean or faulty",
        "Fault labels: shallow squat, knee cave, chest drop, hip sag, incomplete lockout",
        "Rule-based angle checks remain as the baseline",
        "First version stores scores and session summaries, not raw workout video",
    ]
)
add_heading_styled("Application", 2)
add_bullets(
    [
        "FastAPI backend",
        "Web interface for voice, chat, camera, and progress",
        "SQLite for profiles, plans, sessions, voice turns, and evaluation logs",
    ]
)

add_heading_styled("8. Dataset and training plan")
add_bullets(
    [
        "Use a public squat and push-up video set with correct and incorrect form",
        "Extract pose landmarks and angle sequences",
        "Label reps for completion and main fault",
        "Split into train, validation, and unseen test videos",
        "Train the form classifier",
        "Keep a held-out set with different people, angles, and lighting",
        "Build a small spoken test set of English and Roman Urdu gym commands",
    ]
)
add_para(
    "If public labels are incomplete, a consented self-recorded set will be added for training and evaluation only."
)

add_heading_styled("9. Evaluation")
add_para("The project will be judged with numbers, not only a live demo.")
add_heading_styled("Voice and NLP", 2)
add_bullets(
    [
        "Speech-command accuracy on English and Roman Urdu test phrases",
        "Intent and muscle detection accuracy",
        "Retrieval hit rate",
        "Plan completeness",
        "Correct refusal on injury and out-of-scope questions",
        "Comparison: typed chat vs voice agent on the same questions",
        "Comparison: keyword baseline vs agent with retrieval and tools",
    ]
)
add_heading_styled("Computer vision", 2)
add_bullets(
    [
        "Rep-count accuracy and off-by-one accuracy",
        "Form classification precision, recall, F1, and confusion matrix",
        "Comparison: rule-based angles vs trained classifier",
        "Error analysis for side view, front view, low light, and partial body in frame",
    ]
)
add_heading_styled("Coaching loop", 2)
add_bullets(
    [
        "Cue timing: the spoken correction should arrive during the faulty rep, not after the set only",
        "A weak form session must change the next plan",
        "Full journey completion: speak, plan, train, hear summary, next session",
    ]
)

add_heading_styled("10. Product and earning path")
add_para(
    "The academic system is also the first product. Voice makes it usable as a real coach, not only a student demo."
)
add_table(
    ["Offer", "User", "What they get"],
    [
        ["Free", "Anyone", "One muscle plan, squat or push-up camera check, limited voice cues"],
        ["Pro", "Home and gym trainees", "All muscles, full voice agent, history, weekly plan updates"],
        ["Trainer pack", "Freelance trainers", "Client sessions, spoken summaries, and form reports"],
    ],
)
add_para(
    "A realistic first target is a small paid group of home trainees and freelance trainers. The product sells training feedback, not medical diagnosis."
)

add_heading_styled("11. Scope")
add_heading_styled("In scope for version 1", 2)
add_bullets(
    [
        "English and Roman Urdu chat and voice",
        "Muscle plans for chest, back, shoulders, biceps, triceps, legs, and core",
        "Camera coaching for squat and push-up",
        "Live spoken form cues",
        "Trained form model plus rule baseline",
        "Session history and plan update",
        "Safety refusal",
        "Evaluation report and working demo",
    ]
)
add_heading_styled("Out of scope for version 1", 2)
add_bullets(
    [
        "Full gym management",
        "Medical diagnosis or rehab prescription",
        "All gym machines and barbell lifts",
        "Native app-store launch",
        "Always-on listening in the background",
    ]
)

add_heading_styled("12. Deliverables")
add_bullets(
    [
        "Working web demo with voice, chat, and camera",
        "Source code and setup guide",
        "Training notes and Roman Urdu phrase list",
        "Spoken command test set",
        "Trained form model and baseline comparison",
        "Evaluation report with metrics and failure cases",
        "Short product note: free vs Pro features",
    ]
)

add_heading_styled("13. Risks and limits")
add_bullets(
    [
        "Speech recognition can fail on noisy gyms and varied Roman Urdu spelling",
        "Camera form depends on lighting, clothing, and a full-body view",
        "A 2D camera cannot see every fault",
        "Voice cues must stay short, or they will interrupt the set",
        "The system is a coach aid. A human trainer remains necessary for pain, injury, and advanced lifting",
    ]
)

add_heading_styled("14. Success criteria")
add_para("The project is successful if:")
add_bullets(
    [
        "A user can speak in Roman Urdu and receive a usable muscle plan",
        "The camera can count squat and push-up reps and flag the main form faults",
        "The voice agent can start a set, speak a correction, and give a session summary",
        "The trained model is compared with the rule baseline on unseen videos",
        "The agent updates the next plan from session results",
        "Unsafe medical questions are refused",
        "The demo, metrics, and limitations are shown clearly",
    ]
)

add_heading_styled("15. Approval-sheet paragraph")
add_para(
    "FormCoach PK is a CV + NLP training assistant with a voice agent for people who train alone. The user speaks or types in English or Roman Urdu and asks how to train a muscle. A LangGraph agent collects the profile, retrieves exercise notes, and builds a plan. The camera tracks squat or push-up pose, counts clean reps, and scores form with a trained classifier compared against a rule-based baseline. During the set, the voice agent speaks short Roman Urdu or English corrections. Session results are saved and used to adjust the next workout. The system refuses medical diagnosis and is evaluated on speech commands, chat quality, retrieval, rep counting, form classification, and the full coaching loop. The same product can later be offered as low-cost voice coaching for home trainees and freelance trainers."
)

out = r"D:\AI Bootcamp 19\Muscle_Coach_Agent\FormCoach_PK_Proposal.docx"
doc.save(out)
print(out)
