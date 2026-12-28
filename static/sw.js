const CACHE = "formcoach-v5";

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((clients) => {
      if (clients[0]) return clients[0].focus();
      return self.clients.openWindow("/");
    })
  );
});

self.addEventListener("message", (event) => {
  const data = event.data || {};
  if (data.type === "SHOW_REMINDER") {
    event.waitUntil(
      self.registration.showNotification(data.title || "FormCoach PK", {
        body: data.body || "",
        tag: data.tag || "formcoach-night",
        renotify: true,
      })
    );
  }
});

self.addEventListener("periodicsync", (event) => {
  if (event.tag === "formcoach-night-check") {
    event.waitUntil(checkStoredReminder());
  }
});

async function checkStoredReminder() {
  const cache = await caches.open(CACHE);
  const stored = await cache.match("/reminder-state");
  if (!stored) return;
  const state = await stored.json();
  const now = new Date();
  const stamp = now.toISOString().slice(0, 10);
  if (state.lastFired === stamp) return;
  const [hour, minute] = String(state.reminderTime || "20:00").split(":").map(Number);
  if (now.getHours() !== hour || now.getMinutes() !== minute) return;
  const tomorrow = new Date(now.getTime() + 24 * 60 * 60 * 1000);
  const weekday = tomorrow.toLocaleDateString("en-US", { weekday: "long" });
  const reminder = (state.reminders || []).find((item) => item.weekday === weekday);
  if (!reminder) return;
  await self.registration.showNotification(reminder.title || "FormCoach PK", {
    body: reminder.body,
    tag: "formcoach-night",
  });
  state.lastFired = stamp;
  await cache.put("/reminder-state", new Response(JSON.stringify(state)));
}
