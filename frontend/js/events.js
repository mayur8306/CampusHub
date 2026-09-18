const sampleEvents = [
  { title: "Campus orientation", date: "2026-09-20" },
  { title: "Student technology meetup", date: "2026-09-25" },
];

function renderEvents(target, events = sampleEvents) {
  if (!target) return;
  target.innerHTML = events.map((event) => `<article><h2>${event.title}</h2><p>${event.date}</p></article>`).join("");
}

renderEvents(document.querySelector("#events-list"));
