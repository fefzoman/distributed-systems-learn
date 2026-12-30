"use strict";

const $ = id => document.getElementById(id);
const lessons = [...document.querySelectorAll(".lesson")];
const ids = lessons.map(lesson => lesson.id);
const key = "distributed-systems-fieldnotes-v1";
const paths = {
  full: ids,
  intensive: lessons.filter(lesson => lesson.dataset.week !== "+")
    .sort((a, b) => Number(a.dataset.week) - Number(b.dataset.week)).map(lesson => lesson.id)
};
const statuses = ["none", "model", "blocked", "live"];
const liveEligible = new Set([...$("record").options].filter(o => o.dataset.live === "true").map(o => o.value));
const empty = () => ({done: false, lab: "none", notes: ""});
let state = {version: 1, path: "full", theme: "light", entries: {}};
let storageWarning = "";

function validate(data) {
  if (data?.version !== 1 || !Object.hasOwn(paths, data.path) ||
      !["light", "dark"].includes(data.theme) || !data.entries ||
      typeof data.entries !== "object" || Array.isArray(data.entries)) throw Error("Invalid backup");
  const entries = {};
  for (const [id, item] of Object.entries(data.entries)) {
    if (!ids.includes(id) || typeof item?.done !== "boolean" || !statuses.includes(item.lab) ||
        (item.lab === "live" && !liveEligible.has(id)) ||
        typeof item.notes !== "string" || item.notes.length > 4000) throw Error("Invalid chapter record");
    entries[id] = {done: item.done, lab: item.lab, notes: item.notes};
  }
  return {version: 1, path: data.path, theme: data.theme, entries};
}

function message(text = "") {
  $("message").textContent = [text, storageWarning].filter(Boolean).join(" ");
}

function save(text) {
  try {
    localStorage.setItem(key, JSON.stringify(state));
    storageWarning = "";
  }
  catch { storageWarning = "Browser storage unavailable. Export before closing."; }
  message(text);
}

function record() {
  const entry = state.entries[$("record").value] ?? empty();
  $("lab-status").querySelector('[value="live"]').disabled = !liveEligible.has($("record").value);
  $("done").checked = entry.done;
  $("notes").value = entry.notes;
  $("lab-status").value = entry.lab;
}

function render() {
  const order = paths[state.path];
  const next = order.find(id => !state.entries[id]?.done);
  $("resume").href = next ? "#" + next + "-lab" : "#tracker";
  $("resume").textContent = next ? "Resume: " + next + " experiment" : "Path complete · review evidence";
  document.documentElement.dataset.theme = state.theme;
  $("theme").setAttribute("aria-pressed", String(state.theme === "dark"));
  $("path").value = state.path;
  for (const nav of document.querySelectorAll("[data-route]")) nav.hidden = nav.dataset.route !== state.path;
  for (const lesson of lessons) {
    const index = order.indexOf(lesson.id);
    // Keep optional bookmarks usable without adding them to the intensive sequence.
    const after = index < 0 ? ids.slice(ids.indexOf(lesson.id) + 1).find(id => order.includes(id)) : order[index + 1];
    const before = order[(index < 0 ? order.indexOf(after) : index) - 1];
    for (const link of lesson.querySelectorAll("[data-step]")) {
      const prev = link.dataset.step === "prev";
      const neighbor = prev ? before : after;
      link.href = "#" + (neighbor ?? (prev ? "home" : "tracker"));
      if (neighbor) link.rel = link.dataset.step;
      else link.removeAttribute("rel");
      link.textContent = prev ? (neighbor ? "← Previous: " + neighbor : "← Overview")
                              : (neighbor ? "Next: " + neighbor + " →" : "Record your evidence →");
    }
  }
}

try {
  const stored = localStorage.getItem(key);
  if (stored) state = validate(JSON.parse(stored));
} catch {
  storageWarning = "Saved progress could not be read. Import a backup if available.";
}
$("records").hidden = false;
$("route-choice").hidden = false;
$("theme").hidden = false;
if (matchMedia("(max-width:760px)").matches) {
  $("contents").open = false;
  $("contents").onclick = event => {
    if (event.target.closest("nav a")) $("contents").open = false;
  };
}
$("theme").onclick = () => {
  state.theme = state.theme === "light" ? "dark" : "light";
  render();
  save();
};
$("path").onchange = () => {
  state.path = $("path").value;
  render();
  save();
};
$("record").onchange = record;
for (const field of ["done", "notes", "lab-status"]) {
  $(field).oninput = () => {
    state.entries[$("record").value] = {done: $("done").checked, notes: $("notes").value, lab: $("lab-status").value};
    render();
    save();
  };
}
for (const link of document.querySelectorAll("[data-record]")) {
  link.onclick = () => { $("record").value = link.dataset.record; record(); };
}
$("export").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(state, null, 2)], {type: "application/json"}));
  link.download = "distributed-systems-progress.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
};
$("replace").onclick = async () => {
  const file = $("import").files[0];
  if (!file) { message("Choose a backup first."); return; }
  try {
    if (file.size > 750000) throw Error("Backup too large");
    state = validate(JSON.parse(await file.text()));
    record();
    render();
    save("Backup restored.");
    $("import").value = "";
  } catch { message("Invalid backup. Current progress kept."); }
};

function route(event) {
  const target = $(location.hash.slice(1));
  if (target === $("main")) return;
  const panel = target?.closest("article, #tracker") ?? $("home");
  for (const item of [$("home"), ...lessons, $("tracker")]) item.hidden = item !== panel;
  for (const link of document.querySelectorAll("aside nav a")) {
    if (link.hash === "#" + panel.id) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
  if (event && target) {
    if (!target.hasAttribute("tabindex")) target.tabIndex = -1;
    target.focus({preventScroll: true});
  }
  if (target && target !== panel) target.scrollIntoView();
  else window.scrollTo(0, 0);
}

window.addEventListener("hashchange", route);
route();
record();
render();
message();
