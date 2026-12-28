const REMINDER_KEY = "formcoach-reminders";

function reminderState() {
  try {
    return JSON.parse(localStorage.getItem(REMINDER_KEY) || "{}");
  } catch (error) {
    return {};
  }
}

function saveReminderState(state) {
  localStorage.setItem(REMINDER_KEY, JSON.stringify(state));
}

async function registerReminderWorker() {
  if (!("serviceWorker" in navigator)) return null;
  const registration = await navigator.serviceWorker.register("/sw.js");
  if ("periodicSync" in registration) {
    try {
      await registration.periodicSync.register("formcoach-night-check", { minInterval: 60 * 60 * 1000 });
    } catch (error) {
      // Periodic sync needs an installed PWA and browser support.
    }
  }
  return registration;
}

async function enableNightAlerts() {
  if (!("Notification" in window)) {
    document.getElementById("profile-status").textContent = "Is browser mein notifications support nahi hain. Chrome ya Edge use karo.";
    return false;
  }
  const permission = await Notification.requestPermission();
  if (permission !== "granted") {
    document.getElementById("profile-status").textContent = "Notification permission allow karo, phir night alert chalega.";
    return false;
  }
  await registerReminderWorker();
  document.getElementById("profile-status").textContent = "Night alerts on. Raat ko kal ke workout ki notification aaye gi.";
  return true;
}

function renderWeekSchedule(schedule) {
  const wrap = document.getElementById("week-schedule");
  if (!wrap) return;
  wrap.innerHTML = "";
  if (!schedule || !schedule.days) {
    wrap.innerHTML = "<p class='muted'>Save profile to set Monday to Friday alarms.</p>";
    return;
  }
  schedule.days.forEach((day) => {
    const card = document.createElement("article");
    const isToday = day.weekday === schedule.today_weekday;
    card.className = "day-card" + (isToday ? " active" : "");
    card.innerHTML = `<h4>${day.weekday} · Day ${day.day_number}</h4><p>${day.muscles.join(", ")}\n${day.place === "home" ? "Ghar" : "Gym"} · alarm ${schedule.reminder_time} night before</p>`;
    wrap.appendChild(card);
  });
}

function persistSchedule(schedule, reminders) {
  const state = {
    reminderTime: (schedule && schedule.reminder_time) || "20:00",
    reminders: reminders || [],
    schedule,
    lastFired: reminderState().lastFired || "",
  };
  saveReminderState(state);
  renderWeekSchedule(schedule);
}

async function showReminder(title, body) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const registration = await navigator.serviceWorker?.getRegistration();
  if (registration) {
    await registration.showNotification(title, { body, tag: "formcoach-night" });
    return;
  }
  new Notification(title, { body });
}

function tomorrowWeekday() {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  return date.toLocaleDateString("en-US", { weekday: "long" });
}

async function checkNightReminder(force = false) {
  const state = reminderState();
  if (!state.reminders || !state.reminders.length) return;
  const now = new Date();
  const stamp = now.toISOString().slice(0, 10);
  const [hour, minute] = String(state.reminderTime || "20:00").split(":").map(Number);
  const due = now.getHours() > hour || (now.getHours() === hour && now.getMinutes() >= minute);
  if (!force && (!due || state.lastFired === stamp)) return;
  const weekday = tomorrowWeekday();
  const reminder = state.reminders.find((item) => item.weekday === weekday);
  const title = "FormCoach PK";
  const body = reminder
    ? reminder.body
    : `Kal ${weekday} rest day hai.`;
  await showReminder(title, body);
  state.lastFired = stamp;
  saveReminderState(state);
}

async function sendTestNotification() {
  const allowed = Notification.permission === "granted" || (await enableNightAlerts());
  if (!allowed) return;
  const state = reminderState();
  const weekday = tomorrowWeekday();
  const reminder = (state.reminders || []).find((item) => item.weekday === weekday) || (state.reminders || [])[0];
  const body = reminder
    ? reminder.body
    : "Kal ka workout reminder. Profile save karke days select karo.";
  await showReminder("FormCoach PK", body);
}

document.getElementById("enable-alerts")?.addEventListener("click", () => {
  enableNightAlerts();
});
document.getElementById("test-alert")?.addEventListener("click", () => {
  sendTestNotification();
});

window.FormCoachReminders = {
  persistSchedule,
  checkNightReminder,
  renderWeekSchedule,
  registerReminderWorker,
};

if (location.protocol !== "file:") {
  registerReminderWorker();
  setInterval(() => checkNightReminder(false), 30000);
  checkNightReminder(false);
}
