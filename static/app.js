const sessionId = localStorage.getItem("formcoach-session") || crypto.randomUUID();
localStorage.setItem("formcoach-session", sessionId);

const messages = document.getElementById("messages");
const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");
const voiceBtn = document.getElementById("voice-btn");
const speakReplies = document.getElementById("speak-replies");

let profile = { language: "ur", place: "home", level: "beginner" };

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => showTab(tab.dataset.tab));
});

function showTab(name) {
  document.querySelectorAll(".tab").forEach((item) => item.classList.toggle("active", item.dataset.tab === name));
  document.querySelectorAll(".panel").forEach((item) => item.classList.toggle("active", item.id === name));
  if (name === "progress") loadDashboard();
}

function addBubble(text, who, citations) {
  const article = document.createElement("article");
  article.className = `bubble ${who}`;
  const p = document.createElement("p");
  p.textContent = text;
  article.appendChild(p);
  if (citations && citations.length) {
    const cite = document.createElement("span");
    cite.className = "cite";
    cite.textContent = "Sources: " + citations.map((item) => item.source).join(", ");
    article.appendChild(cite);
  }
  if (who === "bot" && text) {
    const hear = document.createElement("button");
    hear.type = "button";
    hear.className = "hear-btn";
    hear.textContent = "Hear";
    hear.addEventListener("click", () => speakText(text, true));
    article.appendChild(hear);
  }
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
}

function speakText(text, force = false) {
  if (!text) return;
  if (!force && !speakReplies.checked) return;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = profile.language === "ur" ? "ur-PK" : "en-US";
  utterance.rate = 1;
  speechSynthesis.cancel();
  speechSynthesis.speak(utterance);
}

function stopVoice() {
  speechSynthesis.cancel();
}

async function sendMessage(text, source = "chat") {
  addBubble(text, "user");
  const endpoint = source === "voice" ? "/api/voice" : "/api/chat";
  let data;
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        session_id: sessionId,
        language: profile.language || null,
        source,
      }),
    });
    if (!response.ok) throw new Error("Coach request failed");
    data = await response.json();
  } catch (error) {
    addBubble("Coach is not reachable. Start the server and open http://127.0.0.1:8000.", "bot");
    return { reply: "", action: null };
  }
  addBubble(data.reply, "bot", data.citations);
  speakText(data.speak || data.reply);
  if (data.action === "start_squat" || data.camera === "squat" && data.action) {
    window.FormCoachCamera?.selectMove("squat");
    showTab("camera");
    window.FormCoachCamera?.start();
  }
  if (data.action === "start_pushup") {
    window.FormCoachCamera?.selectMove("pushup");
    showTab("camera");
    window.FormCoachCamera?.start();
  }
  if (data.action === "stop_set") {
    window.FormCoachCamera?.stop(true);
  }
  return data;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  await sendMessage(text, "chat");
});

function setupVoice() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    voiceBtn.disabled = true;
    voiceBtn.textContent = "Voice not supported";
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  voiceBtn.addEventListener("click", () => {
    recognition.lang = profile.language === "en" ? "en-US" : "en-US";
    voiceBtn.textContent = "Listening...";
    recognition.start();
  });
  recognition.onresult = async (event) => {
    const transcript = event.results[0][0].transcript;
    voiceBtn.textContent = "Push to talk";
    await sendMessage(transcript, "voice");
  };
  recognition.onerror = () => {
    voiceBtn.textContent = "Push to talk";
  };
  recognition.onend = () => {
    voiceBtn.textContent = "Push to talk";
  };
}

async function loadMuscles() {
  const response = await fetch("/api/muscles");
  const data = await response.json();
  const wrap = document.getElementById("muscle-chips");
  data.muscles.forEach((muscle) => {
    const button = document.createElement("button");
    button.className = "chip";
    button.type = "button";
    button.textContent = muscle.title_en;
    button.addEventListener("click", () => sendMessage(`How do I train ${muscle.id}?`, "chat"));
    wrap.appendChild(button);
  });
}

async function loadProfile() {
  const response = await fetch(`/api/profile?session_id=${encodeURIComponent(sessionId)}`);
  const data = await response.json();
  profile = data.profile;
  document.getElementById("profile-name").value = profile.name || "";
  document.getElementById("profile-goal").value = profile.goal || "general fitness";
  document.getElementById("profile-level").value = profile.level || "beginner";
  document.getElementById("profile-place").value = profile.place || "home";
  document.getElementById("profile-days").value = String(profile.days_per_week || 3);
  document.getElementById("profile-language").value = profile.language || "ur";
  document.getElementById("profile-reminder").value = profile.reminder_time || "20:00";
  if (data.schedule && data.schedule.runtime_text) {
    document.getElementById("profile-plan").textContent = data.schedule.runtime_text;
  } else if (data.plan && data.plan.plan_text) {
    document.getElementById("profile-plan").textContent = data.plan.plan_text;
  }
  window.FormCoachReminders?.persistSchedule(data.schedule, data.reminders);
}

document.getElementById("profile-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    session_id: sessionId,
    name: document.getElementById("profile-name").value,
    goal: document.getElementById("profile-goal").value,
    level: document.getElementById("profile-level").value,
    place: document.getElementById("profile-place").value,
    days_per_week: Number(document.getElementById("profile-days").value),
    language: document.getElementById("profile-language").value,
    reminder_time: document.getElementById("profile-reminder").value || "20:00",
  };
  try {
    const response = await fetch("/api/profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error("Profile save failed");
    const data = await response.json();
    profile = data.profile;
    document.getElementById("profile-status").textContent = "Profile saved. Aaj / Day 1 ka plan neeche hai. Baaki din night alarms par set hain. Voice off hai.";
    document.getElementById("profile-plan").textContent = data.plan || "Plan could not be built. Try saving again.";
    window.FormCoachReminders?.persistSchedule(data.schedule, data.reminders);
    if (data.plan) addBubble(data.plan, "bot");
  } catch (error) {
    document.getElementById("profile-status").textContent = "Could not save profile. Start the server and open http://127.0.0.1:8000.";
  }
});

document.getElementById("hear-plan").addEventListener("click", () => {
  speakText(document.getElementById("profile-plan").textContent, true);
});
document.getElementById("stop-voice").addEventListener("click", stopVoice);
document.getElementById("hear-progress-plan").addEventListener("click", () => {
  speakText(document.getElementById("next-plan").textContent, true);
});
document.getElementById("stop-progress-voice").addEventListener("click", stopVoice);

async function loadDashboard() {
  const response = await fetch(`/api/dashboard?session_id=${encodeURIComponent(sessionId)}`);
  const data = await response.json();
  const stats = document.getElementById("progress-stats");
  const latest = data.latest;
  stats.innerHTML = `
    <div><span>Average form</span><strong>${data.average_form_score ?? "--"}</strong></div>
    <div><span>Last clean reps</span><strong>${latest ? latest.clean_reps : "--"}</strong></div>
    <div><span>Last score</span><strong>${latest ? Math.round(latest.form_score) : "--"}</strong></div>
  `;
  const weak = Object.entries(data.weak_points || {});
  document.getElementById("weak-points").textContent = weak.length
    ? "Weak points: " + weak.map(([name, count]) => `${name.replaceAll("_", " ")} (${count})`).join(", ")
    : "No weak points saved yet.";
  document.getElementById("next-plan").textContent = data.current_plan ? data.current_plan.plan_text : "No plan saved yet.";
  const list = document.getElementById("session-list");
  list.innerHTML = "";
  (data.sessions || []).forEach((item) => {
    const row = document.createElement("div");
    row.className = "session-item";
    row.textContent = `${item.exercise}: ${item.clean_reps}/${item.total_reps} clean, score ${Math.round(item.form_score)}. ${item.summary}`;
    list.appendChild(row);
  });
}

document.getElementById("run-eval").addEventListener("click", async () => {
  const output = document.getElementById("eval-output");
  output.textContent = "Running evaluation...";
  const response = await fetch("/api/eval/run", { method: "POST" });
  const data = await response.json();
  output.textContent = JSON.stringify(
    {
      speech_command_accuracy: data.commands.speech_command_accuracy,
      muscle_accuracy: data.commands.muscle_accuracy,
      retrieval_hybrid: data.retrieval.hybrid_hit_rate,
      retrieval_keyword: data.retrieval.keyword_hit_rate,
      plan_completeness: data.agent.plan_completeness,
      refusal_ok: data.agent.refusal_ok,
      classifier_f1: data.vision.classifier_f1,
      rule_f1: data.vision.rule_f1,
      plan_updated_after_weak_session: data.coaching_loop.weak_session_updated_plan,
      limitations: data.limitations,
    },
    null,
    2
  );
});

window.FormCoachApp = { sessionId, getProfile: () => profile, speakText, showTab, loadDashboard };

if (location.protocol === "file:") {
  document.getElementById("profile-status").textContent = "This page must be opened from http://127.0.0.1:8000 after the server starts. Double-click start.bat or run: python -m uvicorn app:app --reload";
} else {
  loadProfile();
  loadMuscles();
  setupVoice();
  const phoneUrl = document.getElementById("phone-url");
  if (phoneUrl) {
    phoneUrl.textContent = "Phone ke liye isi Wi-Fi par yeh address kholo: http://" + location.hostname + ":8000";
  }
}
