const video = document.getElementById("video");
const canvas = document.getElementById("overlay");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("cam-status");
const cueEl = document.getElementById("cue");
const repEl = document.getElementById("rep-count");
const totalEl = document.getElementById("total-count");
const scoreEl = document.getElementById("form-score");
const phaseEl = document.getElementById("phase-line");
const voiceOn = document.getElementById("voice-on");
const summaryEl = document.getElementById("set-summary");

let pose = null;
let camera = null;
let move = "squat";
let cleanReps = 0;
let totalReps = 0;
let phase = "ready";
let lastCueAt = 0;
let lastSpoken = "";
let scores = [];
let faults = [];
let cues = [];
let lastModelLabel = "";
let lastRuleLabel = "";
let repTrack = emptyTrack();
let setActive = false;

const CUES = {
  squat: {
    depth: { ur: "Aur neeche baitho", en: "Sit lower" },
    chest: { ur: "Seena upar rakho", en: "Chest up" },
    knees: { ur: "Ghutne bahar rakho", en: "Knees out" },
    lock: { ur: "Seedha khare ho jao", en: "Stand tall" },
  },
  pushup: {
    down: { ur: "Seena floor ke qareeb lao", en: "Chest closer to the floor" },
    sag: { ur: "Kamar seedhi rakho", en: "Keep the hips level" },
    lock: { ur: "Upar arms seedhi karo", en: "Finish with straight arms" },
  },
};

function emptyTrack() {
  return {
    minPrimary: 180,
    maxPrimary: 0,
    minSecondary: 180,
    secondarySum: 0,
    secondaryCount: 0,
    minCave: 1,
    startedAt: Date.now(),
    hipHigh: 0,
  };
}

function language() {
  return window.FormCoachApp?.getProfile()?.language || "ur";
}

function selectMove(nextMove) {
  document.querySelectorAll(".move").forEach((item) => item.classList.toggle("active", item.dataset.move === nextMove));
  move = nextMove;
  resetReps();
  setCue(move === "squat" ? "Squat selected. Side view is best." : "Push-up selected. Place the camera at floor level, side view.");
}

document.querySelectorAll(".move").forEach((button) => {
  button.addEventListener("click", () => selectMove(button.dataset.move));
});

function resetReps() {
  cleanReps = 0;
  totalReps = 0;
  phase = "ready";
  scores = [];
  faults = [];
  cues = [];
  lastModelLabel = "";
  lastRuleLabel = "";
  repTrack = emptyTrack();
  repEl.textContent = "0";
  totalEl.textContent = "0";
  scoreEl.textContent = "--";
  phaseEl.textContent = "Phase: ready";
  summaryEl.textContent = "";
}

function setCue(text) {
  cueEl.textContent = "Cue: " + text;
}

function speakCue(text) {
  if (!voiceOn.checked || !text) return;
  const now = Date.now();
  if (text === lastSpoken && now - lastCueAt < 2500) return;
  lastSpoken = text;
  lastCueAt = now;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = language() === "ur" ? "ur-PK" : "en-US";
  utterance.rate = 1.05;
  speechSynthesis.cancel();
  speechSynthesis.speak(utterance);
}

function cueFault(kind) {
  const pack = CUES[move][kind];
  if (!pack) return;
  const text = pack[language()] || pack.ur;
  setCue(text);
  speakCue(text);
  if (!cues.includes(text)) cues.push(text);
}

function angle(a, b, c) {
  const ab = { x: a.x - b.x, y: a.y - b.y };
  const cb = { x: c.x - b.x, y: c.y - b.y };
  const dot = ab.x * cb.x + ab.y * cb.y;
  const mag = Math.hypot(ab.x, ab.y) * Math.hypot(cb.x, cb.y);
  if (!mag) return 180;
  return (Math.acos(Math.min(1, Math.max(-1, dot / mag))) * 180) / Math.PI;
}

function vis(point) {
  return point && (point.visibility ?? 1) > 0.45;
}

function pickSide(landmarks) {
  const left = [landmarks[11], landmarks[23], landmarks[25], landmarks[27], landmarks[13], landmarks[15]];
  const right = [landmarks[12], landmarks[24], landmarks[26], landmarks[28], landmarks[14], landmarks[16]];
  const leftScore = left.reduce((sum, point) => sum + (point.visibility ?? 0), 0);
  const rightScore = right.reduce((sum, point) => sum + (point.visibility ?? 0), 0);
  return leftScore >= rightScore
    ? { shoulder: landmarks[11], elbow: landmarks[13], wrist: landmarks[15], hip: landmarks[23], knee: landmarks[25], ankle: landmarks[27], otherKnee: landmarks[26], otherAnkle: landmarks[28] }
    : { shoulder: landmarks[12], elbow: landmarks[14], wrist: landmarks[16], hip: landmarks[24], knee: landmarks[26], ankle: landmarks[28], otherKnee: landmarks[25], otherAnkle: landmarks[27] };
}

function liveSquatFaults(side, knee, hip) {
  if (hip < 42) cueFault("chest");
  if (vis(side.otherKnee) && vis(side.otherAnkle)) {
    const kneeGap = Math.abs(side.knee.x - side.otherKnee.x);
    const ankleGap = Math.abs(side.ankle.x - side.otherAnkle.x);
    const ratio = ankleGap > 0.04 ? kneeGap / ankleGap : 1;
    repTrack.minCave = Math.min(repTrack.minCave, ratio);
    if (ratio < 0.72) cueFault("knees");
  }
  if ((phase === "down" || phase === "bottom") && knee > 110) cueFault("depth");
}

function livePushupFaults(side, elbow, body) {
  if (body < 155) cueFault("sag");
  if ((phase === "down" || phase === "bottom") && elbow > 108) cueFault("down");
  const hipHigh = side.hip.y < (side.shoulder.y + side.ankle.y) / 2 - 0.03;
  if (hipHigh) repTrack.hipHigh = 1;
}

function trackAngles(primary, secondary) {
  repTrack.minPrimary = Math.min(repTrack.minPrimary, primary);
  repTrack.maxPrimary = Math.max(repTrack.maxPrimary, primary);
  repTrack.minSecondary = Math.min(repTrack.minSecondary, secondary);
  repTrack.secondarySum += secondary;
  repTrack.secondaryCount += 1;
}

async function finishRep() {
  totalReps += 1;
  totalEl.textContent = String(totalReps);
  const payload = {
    session_id: window.FormCoachApp.sessionId,
    language: language(),
    exercise: move,
    min_primary: repTrack.minPrimary,
    max_primary: repTrack.maxPrimary,
    min_secondary: repTrack.minSecondary,
    mean_secondary: repTrack.secondaryCount ? repTrack.secondarySum / repTrack.secondaryCount : repTrack.minSecondary,
    knee_cave_ratio: repTrack.minCave,
    lockout_angle: repTrack.maxPrimary,
    duration_ms: Date.now() - repTrack.startedAt,
    hip_high: repTrack.hipHigh,
  };
  try {
    const response = await fetch("/api/rep", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    scores.push(data.score);
    lastModelLabel = data.model_label;
    lastRuleLabel = data.rule_label;
    scoreEl.textContent = String(Math.round(data.score));
    if (data.clean) {
      cleanReps += 1;
      repEl.textContent = String(cleanReps);
      setCue(language() === "ur" ? "Clean rep" : "Clean rep");
    } else {
      (data.faults || []).forEach((fault) => {
        if (!faults.includes(fault)) faults.push(fault);
      });
      if (data.cue) {
        setCue(data.cue);
        speakCue(data.cue);
      }
    }
  } catch (error) {
    setCue("Could not score this rep.");
  }
  repTrack = emptyTrack();
}

function updateSquat(side) {
  const knee = angle(side.hip, side.knee, side.ankle);
  const hip = angle(side.shoulder, side.hip, side.knee);
  trackAngles(knee, hip);
  liveSquatFaults(side, knee, hip);
  if (phase === "ready" || phase === "up") {
    if (knee < 140) {
      phase = "down";
      repTrack.startedAt = Date.now();
    }
  } else if (phase === "down" && knee < 100) {
    phase = "bottom";
  } else if ((phase === "down" || phase === "bottom") && knee > 160) {
    if (repTrack.maxPrimary < 155) cueFault("lock");
    finishRep();
    phase = "up";
  }
  phaseEl.textContent = "Phase: " + phase;
}

function updatePushup(side) {
  const elbow = angle(side.shoulder, side.elbow, side.wrist);
  const body = angle(side.shoulder, side.hip, side.ankle);
  trackAngles(elbow, body);
  livePushupFaults(side, elbow, body);
  if (phase === "ready" || phase === "up") {
    if (elbow < 140) {
      phase = "down";
      repTrack.startedAt = Date.now();
    }
  } else if (phase === "down" && elbow < 95) {
    phase = "bottom";
  } else if ((phase === "down" || phase === "bottom") && elbow > 155) {
    if (repTrack.maxPrimary < 150) cueFault("lock");
    finishRep();
    phase = "up";
  }
  phaseEl.textContent = "Phase: " + phase;
}

function onResults(results) {
  canvas.width = video.videoWidth || 640;
  canvas.height = video.videoHeight || 480;
  ctx.save();
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(results.image, 0, 0, canvas.width, canvas.height);
  if (!results.poseLandmarks) {
    statusEl.textContent = "Full body not visible. Step back.";
    ctx.restore();
    return;
  }
  statusEl.textContent = "Tracking. Keep your whole body in frame.";
  drawConnectors(ctx, results.poseLandmarks, POSE_CONNECTIONS, { color: "#c6f25a", lineWidth: 3 });
  drawLandmarks(ctx, results.poseLandmarks, { color: "#ffffff", lineWidth: 1, radius: 3 });
  const side = pickSide(results.poseLandmarks);
  if (move === "squat" && vis(side.hip) && vis(side.knee) && vis(side.ankle)) updateSquat(side);
  if (move === "pushup" && vis(side.shoulder) && vis(side.elbow) && vis(side.wrist) && vis(side.hip) && vis(side.ankle)) updatePushup(side);
  ctx.restore();
}

async function startCamera() {
  if (location.protocol === "file:") {
    statusEl.textContent = "Open http://127.0.0.1:8000 after starting the server. The camera cannot run from a saved HTML file.";
    return;
  }
  if (!window.Pose) {
    statusEl.textContent = "Pose model failed to load. Check internet and refresh.";
    return;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    statusEl.textContent = "This browser cannot open the camera. Use Chrome or Edge on http://127.0.0.1:8000.";
    return;
  }
  if (camera) return;
  try {
    const preview = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    preview.getTracks().forEach((track) => track.stop());
  } catch (error) {
    const denied = /permission|denied|notallowed/i.test((error.name || "") + " " + (error.message || ""));
    statusEl.textContent = denied
      ? "Camera permission denied. Allow Camera for this site, then press Start camera again."
      : "Camera error: " + error.message;
    return;
  }
  setActive = true;
  pose = new Pose({
    locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`,
  });
  pose.setOptions({
    modelComplexity: 1,
    smoothLandmarks: true,
    minDetectionConfidence: 0.5,
    minTrackingConfidence: 0.5,
  });
  pose.onResults(onResults);
  camera = new Camera(video, {
    onFrame: async () => {
      await pose.send({ image: video });
    },
    width: 640,
    height: 480,
  });
  await camera.start();
  statusEl.textContent = "Camera started.";
}

async function stopCamera(saveSet = true) {
  if (camera) camera.stop();
  camera = null;
  const stream = video.srcObject;
  if (stream) stream.getTracks().forEach((track) => track.stop());
  video.srcObject = null;
  statusEl.textContent = "Camera is off.";
  if (saveSet && setActive && totalReps > 0) {
    const avg = scores.length ? scores.reduce((sum, value) => sum + value, 0) / scores.length : 0;
    const response = await fetch("/api/session/finish", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: window.FormCoachApp.sessionId,
        language: language(),
        exercise: move,
        total_reps: totalReps,
        clean_reps: cleanReps,
        form_score: avg,
        faults,
        cues,
        model_label: lastModelLabel,
        rule_label: lastRuleLabel,
      }),
    });
    const data = await response.json();
    summaryEl.textContent = data.summary;
    if (voiceOn.checked) window.FormCoachApp.speakText(data.speak, true);
    window.FormCoachApp.loadDashboard();
  }
  setActive = false;
}

document.getElementById("start-cam").addEventListener("click", () => {
  startCamera().catch((error) => {
    const denied = /permission|denied|notallowed/i.test(error.name + " " + error.message);
    statusEl.textContent = denied
      ? "Camera permission denied. Allow Camera for this site, then press Start camera again."
      : "Camera error: " + error.message;
  });
});
document.getElementById("stop-cam").addEventListener("click", () => stopCamera(true));
document.getElementById("reset-reps").addEventListener("click", resetReps);

window.FormCoachCamera = {
  selectMove,
  start: () => startCamera().catch((error) => {
    statusEl.textContent = "Camera error: " + error.message;
  }),
  stop: stopCamera,
};
