const {readFileSync} = require("node:fs");
const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");

function course({failStorage = false, initial = null} = {}) {
  const nodes = Object.fromEntries(["record", "done", "notes", "lab-status", "records",
    "theme", "path", "route-choice", "contents", "resume", "export", "import", "replace", "message",
    "main", "home", "tracker"]
    .map(id => [id, {setAttribute() {}}]));
  const id = (value, live, week = "9") => {
    const steps = ["prev", "next"].map(step => ({dataset: {step}, removeAttribute() {}}));
    return {value, id: value, dataset: {week, live}, steps, querySelectorAll: () => steps};
  };
  const lessons = [id("DS01", "true"), id("DS02", "false"), id("DS06", "true"),
    id("DS07", "false", "+"), id("DS10", "true", "10"), id("DS16", "false")];
  const liveOption = {};
  Object.assign(nodes.record, {value: "DS01", options: lessons});
  nodes["lab-status"].querySelector = () => liveOption;
  let stored = initial, downloaded;
  const document = {
    getElementById: id => nodes[id],
    querySelectorAll: query => query === ".lesson" ? lessons : [],
    documentElement: {dataset: {}},
    createElement: () => ({click() {}})
  };
  vm.runInNewContext(readFileSync("assets/course.js", "utf8"), {
    document,
    location: {hash: ""},
    window: {scrollTo() {}, addEventListener() {}},
    matchMedia: () => ({matches: true}),
    localStorage: {
      getItem: () => stored,
      setItem: (key, value) => {
        assert.equal(key, "distributed-systems-fieldnotes-v1");
        if (failStorage) throw Error();
        stored = value;
      }
    },
    URL: {createObjectURL: blob => { downloaded = blob; }, revokeObjectURL() {}},
    Blob,
    setTimeout: fn => fn()
  });
  const snapshot = async () => {
    nodes.export.onclick();
    return JSON.parse(await downloaded.text());
  };
  const restore = async backup => {
    nodes.import.files = [{size: 500, text: async () => JSON.stringify(backup)}];
    await nodes.replace.onclick();
  };
  return {nodes, lessons, liveOption, snapshot, restore, stored: () => stored};
}

test("notes, completion and theme round-trip; resume points to the next experiment", async () => {
  const app = course();
  app.nodes.notes.value = "SQLSTATE 40001";
  app.nodes.done.checked = true;
  app.nodes.done.oninput();
  app.nodes.theme.onclick();
  assert.equal(app.nodes.resume.href, "#DS02-lab");
  const backup = await app.snapshot();
  assert.deepEqual(backup.entries.DS01, {lab: "none", done: true, notes: "SQLSTATE 40001"});
  assert.equal(course({initial: app.stored()}).nodes.notes.value, "SQLSTATE 40001");
  const other = course();
  await other.restore(backup);
  assert.deepEqual(await other.snapshot(), backup);
});

test("unavailable storage keeps in-memory notes; invalid backup cannot replace them", async () => {
  const app = course({failStorage: true});
  app.nodes.notes.value = "keep";
  app.nodes.notes.oninput();
  assert.match(app.nodes.message.textContent, /storage unavailable/);
  const snapshot = await app.snapshot();
  await app.restore({...snapshot, entries: {DS02: {done: true, notes: "", lab: "live"}}});
  assert.match(app.nodes.message.textContent, /Invalid backup/);
  assert.deepEqual(await app.snapshot(), snapshot);
  app.nodes.record.value = "DS02";
  app.nodes.record.onchange();
  assert.equal(app.liveOption.disabled, true);
});

test("v1 backup resumes and navigates in intensive order after reload, keeping optional records", async () => {
  const app = course();
  const done = {lab: "model", done: true, notes: "retained"};
  const backup = {version: 1, path: "intensive", theme: "dark",
    entries: {DS01: done, DS02: done, DS06: done, DS07: {...done, done: false}}};
  await app.restore(backup);
  const reload = course({initial: app.stored()});
  const steps = name => reload.lessons.find(lesson => lesson.id === name).steps.map(link => link.href);
  assert.deepEqual(await reload.snapshot(), backup);
  assert.equal(reload.nodes.resume.href, "#DS16-lab");
  assert.deepEqual(steps("DS06"), ["#DS02", "#DS16"]);
  assert.deepEqual(steps("DS16"), ["#DS06", "#DS10"]);
  assert.deepEqual(steps("DS07"), ["#DS16", "#DS10"]);
  reload.nodes.path.value = "full";
  reload.nodes.path.onchange();
  assert.equal(reload.nodes.resume.href, "#DS07-lab");
  assert.deepEqual(steps("DS06"), ["#DS02", "#DS07"]);
});
