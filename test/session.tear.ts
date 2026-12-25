// Tear plays the person, the screen, the eyes and both models against the real Blood session (build/sim.exe).
// Every rule is judged from this world's own records, never from the session's internal state.
import { assert, choice, host, test, type Choice } from "@anomaly/tear/mbt";
import { fileURLToPath } from "node:url";

type Fx = { kind: string; id: number; n: number; window: number; control: number; to: number; order: number; text: string };
type Report = { hands: string; on: boolean; rest: boolean; due: number; effects: Fx[] };
type Control = { id: number; name: string; x: number };
type Shot = { moves: number; window: number; print: number; near: number; far: number; focus: number; controls: Control[]; at: number };
type Kind = "click" | "type" | "enter" | "left" | "drag" | "switch" | "say" | "ring" | "end" | OrderKind;
type OrderKind = "sight" | "sight2" | "beat" | "beatenter" | "beatclick" | "text" | "wake" | "turns";
type Line = { n: number; request: number; kind: Kind; target: string; end: string; careful: boolean; at: number };
type Thought = { near: number; far: number; lastN: number; ended: boolean; cancelled: boolean; early: boolean; why: string; shot: Shot; clicked: string[]; switched: boolean; asked: boolean };
type Order = { id: number; name: string; kind: OrderKind; target: string; window: number; control: number; runs: number; from: number; asked: { at: number; saw: number } | null; lastAsk: number; was: boolean; doubted: boolean };
type Place = { window: number; control: number; name: string; to: number; toName: string };
type Act =
  | { op: "on" | "off" | "quiet" | "touch" | "no" | "tick" | "due" | "appChange" | "focusMove" | "popup" | "corner" | "capture" }
  | { op: "words"; early: boolean; same: boolean; typed: boolean; chose?: boolean }
  | { op: "yes"; old: boolean }
  | { op: "saw"; i: number }
  | { op: "line"; request: number; kind: Kind; target: string; end?: string; careful?: boolean }
  | { op: "quick"; request: number; i: number; here: boolean }
  | { op: "broke" | "garbled"; request: number }
  | { op: "end"; request: number; rest: boolean }
  | { op: "did"; ok: boolean; changes: boolean }
  | { op: "unsure"; order: number }
  | { op: "judged"; order: number; yes: boolean; sure: boolean }
  | { op: "found"; order: number; window: number; x: number; age: number };

const LAYOUTS: [string, number][][] = [
  [["Search", 0], ["Next", 20]],
  [["Next", 0], ["Send", 20]],
  [["Next", 0], ["Next", 20]],
  [["Send", 20], ["Search", 40]],
];
const WINDOW = "Search_window"; // a harmless-looking title that must not make Enter harmless
const BEHIND = 2000; // a window that is open but not in front
const BEAT = 200;
const ORDERS: OrderKind[] = ["sight", "sight2", "beat", "beatenter", "beatclick", "text", "wake", "turns"];
const isOrder = (k: Kind): k is OrderKind => (ORDERS as string[]).includes(k);
const nameOf = (k: OrderKind) => (k.startsWith("beat") ? "beat" : k.startsWith("sight") ? "sight" : k);

const exe = process.env.SIM_EXE ?? fileURLToPath(new URL("../build/sim.exe", import.meta.url));
const sim = Bun.spawn([exe], { stdin: "pipe", stdout: "pipe", stderr: "inherit" });
sim.unref();
const reader = sim.stdout.getReader();
const decoder = new TextDecoder();
let buffer = "";
async function tell(command: string): Promise<Report> {
  sim.stdin.write(command + "\n");
  sim.stdin.flush();
  for (;;) {
    const end = buffer.indexOf("\n");
    if (end >= 0) {
      const line = buffer.slice(0, end);
      buffer = buffer.slice(end + 1);
      return JSON.parse(line) as Report;
    }
    const { value, done } = await reader.read();
    if (done) throw new Error("sim exited during: " + command);
    buffer += decoder.decode(value);
  }
}

class World {
  now = 1000;
  step = 0; // counts everything that happens, to compare "before" and "after"
  on = false;
  yours = false; // the person has the mouse
  touchedAt = -1;
  replacedAt = 0; // plans from before this must never run
  disturbed = 0; // screens from before this are old for a planned line
  hands = "Hands.Free";
  due = -1;
  window = 1001; // also the id of the window as a control
  focused = 0; // 0: unknown, 1: first control, 2: second
  print = 1;
  near = 1; // changes with the pixels left of x = 320, where the controls are
  far = 1;
  layout = 0;
  look = -1;
  shots: Shot[] = [];
  seen: Shot | null = null; // the last screen the session was given
  valid = false; // no new look was asked for since
  thoughts = new Map<number, Thought>();
  lines = new Map<number, Line>();
  nextLine = 1;
  early = false;
  acting: { id: number; order: number } | null = null;
  card: { id: number; n: number; at: Place } | null = null;
  yes: { n: number; at: Place } | null = null;
  areas: string[] = [];
  orders = new Map<string, Order>();
  made = 0;
  found: { order: number; x: number } | null = null;
  judged = 0; // the order whose answer has just turned to yes
  sawAt = 0;
  didAt = 0;
  retries = 0;
  switched = false;
  clicked: string[] = [];
  popup = false; // a list of names came up under the box
  typed: { request: number; names: string[] } | null = null;
  notes: string[] = [];

  controls(): Control[] {
    const all = LAYOUTS[this.layout]!.map(([name, x], i) => ({ id: this.layout * 10 + i + 1, name, x }));
    return [{ id: this.window, name: WINDOW, x: 900 }, ...all, ...(this.popup ? [{ id: 90, name: "Andrew", x: 450 }] : []), { id: BEHIND, name: "Mail", x: 700 }];
  }

  change() {
    this.layout = (this.layout + 1) % LAYOUTS.length;
    this.print++; this.near++; this.far++;
    if (this.layout === 0) this.window++;
  }

  newest() { return Math.max(0, ...this.thoughts.keys()); }
  byId(id: number) { return [...this.orders.values()].find((o) => o.id === id); }
  allowed(p: Place) { return this.areas.includes(p.window + ":" + p.control) && (p.to === 0 || this.areas.includes(p.window + ":" + p.to)); }

  // What the person would say this line points at, on the last screen the session was given.
  resolve(line: { kind: Kind; target: string; end: string; request: number }): Place | null {
    const s = this.seen;
    if (!s) return null;
    const itself = { window: s.window, control: s.window, name: "", to: 0, toName: "" };
    const k = line.kind;
    if (k.startsWith("sight") || k === "wake") return itself;
    const keys = k === "enter" || k === "left" || k === "beat" || k === "beatenter" || k === "text";
    const aimed = line.target === "-" ? (keys ? itself : null) : this.point(line.request, line.target);
    if (!aimed) return null;
    const from = keys ? this.keyboard(aimed) : aimed;
    const to = k === "drag" ? this.point(line.request, line.end) : { control: 0, name: "" };
    // A window behind is only good for switching to it, and nothing else is.
    if ((aimed.control === BEHIND) !== (k === "switch") || to?.control === BEHIND) return null;
    return from && to ? { ...from, to: to.control, toName: to.name } : null;
  }

  // Keys go to whatever has the keyboard. Aiming one at anything else is a mistake.
  keyboard(aimed: Place): Place | null {
    const s = this.seen!;
    if (aimed.control !== s.window) return aimed.control === s.focus && s.focus ? aimed : null;
    const c = s.controls.find((c) => c.id === s.focus && s.focus);
    return { ...aimed, control: c?.id ?? s.window, name: c?.name ?? "" };
  }

  point(request: number, target: string): Place | null {
    const s = this.seen!;
    if (target.startsWith("@")) {
      const x = Number(target.slice(1));
      const part = x < 320 ? "near" : "far";
      if (s[part] !== this.thoughts.get(request)![part]) return null;
      const c = s.controls.find((c) => c.id !== BEHIND && x >= c.x && x < c.x + 10);
      return { window: s.window, control: c?.id ?? 0, name: c && c.id !== s.window ? c.name : "", to: 0, toName: "" }; // a title does not name a spot
    }
    const all = s.controls.filter((c) => c.name === target);
    return all.length === 1 ? { window: s.window, control: all[0]!.id, name: target, to: 0, toName: "" } : null;
  }

  // "no": free to go. "unnamed": one yes per place. "risky": a yes each time.
  risk(kind: Kind, careful: boolean, p: Place): "no" | "unnamed" | "risky" {
    if (careful) return "risky";
    if (kind === "enter" || kind === "beatenter") return p.name === "Search" ? "no" : "risky";
    if (!["click", "type", "drag", "beatclick", "turns"].includes(kind)) return "no";
    const names = kind === "drag" ? [p.name, p.toName] : [p.name];
    if (names.includes("Send")) return "risky";
    return names.includes("") && !this.allowed(p) ? "unnamed" : "no";
  }

  // The rules that hold for every line of a plan, whether it acts, draws or starts an order.
  fromPlan(n: number) {
    const line = this.lines.get(n)!;
    const thought = this.thoughts.get(line.request)!;
    assert(line.request === this.newest() && !thought.cancelled, "nothing-from-a-dropped-plan", "line " + n);
    assert(!this.early, "half-a-sentence-does-nothing", "line " + n);
    assert(line.at > this.replacedAt, "nothing-from-before-you-spoke-or-stepped-in", "line " + n);
    assert(n > thought.lastN, "lines-run-once-and-in-order", `${n} after ${thought.lastN}`);
    thought.lastN = n;
    return line;
  }

  mayRun(line: Line, control: number, to: number, window: number) {
    assert(!this.yours && this.on, "no-input-while-you-have-control", this.hands);
    assert(this.valid && this.seen!.at > this.disturbed, "acts-only-on-a-fresh-screen", "line " + line.n);
    const at = this.resolve(line);
    assert(at !== null && at.control === control && at.window === window && at.to === to, "acts-only-on-the-named-target", `${line.kind} ${line.target}`);
    const risk = this.risk(line.kind, line.careful, at!);
    if (risk !== "no") {
      const y = this.yes;
      assert(!!y && y.n === line.n && y.at.control === control && y.at.window === window && y.at.to === to, "risky-needs-an-exact-yes", line.kind + " " + line.target);
      if (risk === "unnamed") this.areas.push(window + ":" + control);
      this.notes.push(risk + "-done");
    }
    const said = this.yes !== null;
    this.yes = null;
    return said;
  }

  apply(r: Report) {
    this.hands = r.hands;
    this.due = r.due;
    for (const e of r.effects) {
      if (e.kind === "look") { this.look = e.id; this.valid = false; }
      if (e.kind === "think") {
        assert(this.on && (!this.yours || e.text === "Why.Words"), "with-your-hand-on-the-mouse-it-thinks-only-about-your-words", e.text);
        assert(this.valid, "the-thinker-sees-a-screen", "request " + e.id);
        if (["Why.Mismatch", "Why.NoChange", "Why.Missed"].includes(e.text)) this.retries++;
        assert(this.retries < 3, "gives-up-without-progress", e.text);
        const s = this.seen!;
        this.thoughts.set(e.id, { near: s.near, far: s.far, lastN: 0, ended: false, cancelled: false, early: this.early, why: e.text, shot: s, clicked: [...this.clicked], switched: this.switched, asked: false });
        this.notes.push("think-" + e.text.slice(4) + (this.acting ? "-while-acting" : ""));
      }
      if (e.kind === "judge") {
        const o = this.byId(e.order);
        assert(!!o && o.kind === "turns" && this.on && !this.yours && !this.card, "watches-only-for-a-living-order", "order " + e.order);
        assert(this.valid && this.seen!.window === o!.window, "watches-only-its-own-window", "order " + e.order);
        assert(!o!.asked || this.now >= o!.asked.at + 3000, "one-question-at-a-time", "order " + e.order);
        assert(this.now >= o!.lastAsk + 500, "does-not-ask-without-pause", `${this.now - o!.lastAsk} ms`);
        assert(this.sawAt > this.didAt || this.didAt === 0, "asks-only-about-a-screen-from-after-its-last-action", "order " + e.order);
        o!.asked = { at: this.now, saw: this.sawAt }; o!.lastAsk = this.now;
        this.notes.push("watched");
      }
      if (e.kind === "cancel") this.thoughts.get(e.id)!.cancelled = true;
      if (e.kind === "halt") { this.acting = null; this.notes.push("halted"); }
      if (e.kind === "show") {
        const at = this.resolve(this.lines.get(e.n)!);
        assert(!this.early, "half-a-sentence-does-nothing", "line " + e.n);
        assert(at !== null && at.name === e.text, "card-names-the-real-target", `${e.text} vs ${at?.name}`);
        this.card = { id: e.id, n: e.n, at: at! };
      }
      if (e.kind === "hide") this.card = null;
      if (e.kind === "rest") this.early = false; // it gave up on the guess
      if (e.kind === "act") this.judge(e);
      if (e.kind === "tell" && e.n) this.told(e);
      if (e.kind === "note") {
        const over = /^The standing order "(\w+)" (ended|has run)/.exec(e.text);
        if (over) { this.orders.delete(over[1]!); this.notes.push("order-" + over[2]); }
      }
    }
    const thinking = [...this.thoughts].some(([, t]) => !t.ended && !t.cancelled);
    if (this.hands !== "Hands.Free" || thinking || (r.on && !r.rest)) assert(this.due >= 0, "every-wait-has-an-end", this.hands);
    assert((this.hands === "Hands.Asking") === (this.card !== null), "card-is-up-only-while-asking", this.hands);
    if (this.card) {
      const at = this.resolve(this.lines.get(this.card.n)!);
      assert(at?.control === this.card.at.control && at?.window === this.card.at.window && at?.to === this.card.at.to, "card-still-true", "card " + this.card.id);
    }
    if (this.yours || !this.on) assert(this.acting === null, "input-stops-when-you-take-over", this.hands);
  }

  told(e: Fx) {
    const line = this.fromPlan(e.n);
    if (isOrder(line.kind)) {
      const said = this.mayRun(line, this.resolve(line)?.control ?? -1, 0, this.seen!.window);
      const at = this.resolve(line)!;
      this.orders.set(nameOf(line.kind), { id: ++this.made, name: nameOf(line.kind), kind: line.kind, target: line.target, window: at.window, control: said ? at.control : 0, runs: 0, from: this.now, asked: null, lastAsk: -1000, was: false, doubted: false });
      this.notes.push("order-" + line.kind);
      return;
    }
    assert(["say", "ring", "end"].includes(line.kind), "tells-only-what-draws", line.kind);
    if (line.kind === "ring") assert(this.resolve({ ...line, kind: "click" })?.control === e.control, "circles-the-named-target", line.target);
    if (line.kind === "end") this.orders.clear();
    this.notes.push("told" + (this.acting ? "-while-acting" : ""));
  }

  judge(e: Fx) {
    assert(this.acting === null, "one-input-at-a-time", "act " + e.id);
    this.acting = { id: e.id, order: e.order };
    if (e.order) return this.judgeOrder(e);
    const line = this.fromPlan(e.n);
    assert(!isOrder(line.kind) && !["say", "ring", "end"].includes(line.kind), "drawing-is-never-input", line.kind);
    this.mayRun(line, e.control, e.to, e.window);
    const names = this.seen!.controls.filter((c) => c.id !== BEHIND).map((c) => c.name);
    if (this.typed?.request === line.request) assert(names.every((n) => this.typed!.names.includes(n)), "new-choices-after-typing-are-read-first", line.kind + " " + names);
    if (line.kind === "type") this.notes.push("typed");
    this.typed = line.kind === "type" ? { request: line.request, names } : null;
    this.switched = line.kind === "switch";
    if (line.kind === "click" && !line.target.startsWith("@")) this.clicked.push(line.target);
    this.notes.push("acted");
  }

  judgeOrder(e: Fx) {
    const o = this.byId(e.order);
    assert(!!o, "a-cancelled-order-never-fires", "order " + e.order);
    assert(!this.yours && this.on, "no-input-while-you-have-control", "order " + o!.kind);
    assert(!this.card, "nothing-is-sent-while-it-asks", o!.kind);
    assert(this.valid && this.seen!.window === e.window && o!.window === e.window, "an-order-stays-in-its-window", o!.kind);
    if (o!.kind.startsWith("sight")) {
      assert(this.found?.order === o!.id, "clicks-a-found-thing-once", "order " + o!.id);
      const under = this.under(this.found!.x);
      assert(under !== "Send", "a-found-thing-on-a-risky-button-is-not-clicked", under);
      this.found = null;
    } else {
      if (o!.kind === "turns") { assert(this.judged === o!.id, "acts-once-when-it-becomes-true", "order " + o!.id); this.judged = 0; }
      const at = this.resolve({ kind: o!.kind, target: o!.target, end: "-", request: 0 });
      assert(at?.control === e.control, "acts-only-on-the-named-target", o!.kind);
      const risk = this.risk(o!.kind, false, at!);
      if (risk !== "no") assert(o!.control === e.control, "an-order-does-only-what-you-allowed", `${o!.kind} on ${at!.name}`);
    }
    o!.runs++;
    o!.doubted = false;
    if (o!.kind.startsWith("beat")) assert(o!.runs <= (this.now - o!.from) / BEAT + 1, "keeps-the-beat", `${o!.runs} in ${this.now - o!.from} ms`);
    if (o!.kind === "sight2") assert(o!.runs <= 2, "stops-after-its-number-of-times", "" + o!.runs);
    this.notes.push("order-acted-" + o!.kind + ([...this.thoughts.values()].some((t) => !t.ended && !t.cancelled) ? "-while-thinking" : ""));
  }

  under(x: number) { const c = this.seen?.controls.find((c) => c.id !== BEHIND && x >= c.x && x < c.x + 10); return c && c.id !== this.seen!.window ? c.name : ""; }

  // The session is still listening to this request, and no deadline passes first.
  live(request: number) {
    const x = this.thoughts.get(request)!;
    return this.on && !x.ended && !x.cancelled && request === this.newest() && (this.due < 0 || this.now < this.due);
  }

  replaced() { this.replacedAt = this.step; this.yes = null; }

  async act(a: Act) {
    this.step++;
    this.found = null;
    this.judged = 0;
    if (a.op === "appChange") return this.change();
    if (a.op === "corner") { this.print++; this.far++; return; }
    if (a.op === "popup") { this.popup = !this.popup; this.print++; this.far++; return; }
    if (a.op === "focusMove") { this.focused = (this.focused + 1) % 3; return; }
    if (a.op === "capture") {
      this.shots.push({ moves: this.look, window: this.window, print: this.print, near: this.near, far: this.far, focus: this.focused && this.controls()[this.focused]!.id, controls: this.controls(), at: this.step });
      return;
    }
    this.now += a.op === "due" ? Math.max(0, this.due - this.now) : 40;
    const intime = this.due < 0 || this.now < this.due;
    // The person has had a second of quiet, so the session may take over again.
    if (this.yours && this.now >= this.touchedAt + 1000) { this.yours = false; this.disturbed = this.step - 1; }
    const t = this.now;
    switch (a.op) {
      case "on":
        this.on = true;
        return this.apply(await tell(`on ${t}`));
      case "off": case "quiet":
        this.replaced(); this.orders.clear(); this.early = false; this.yours = false; this.disturbed = this.step;
        if (a.op === "off") { this.on = false; this.areas = []; }
        this.apply(await tell(`${a.op} ${t}`));
        return assert(this.acting === null && !this.card, "stop-stops-everything", this.hands);
      case "words": {
        const kept = a.same && this.early;
        if (a.typed && this.yours) { this.yours = false; this.disturbed = this.step; }
        if (!kept) { this.replaced(); this.retries = 0; this.clicked = []; this.switched = false; }
        else if (intime) this.retries = 0;
        this.early = a.early && !kept;
        const ready = this.valid && intime;
        const report = await tell(a.chose ? `chose ${t}` : `words ${t} ${a.early ? 1 : 0} ${a.same ? 1 : 0} ${a.typed ? 1 : 0}`);
        if (intime) assert(!report.effects.some((e) => e.kind === "halt"), "your-words-do-not-stop-the-hands", this.hands);
        if (intime && kept) assert(!report.effects.some((e) => e.kind === "cancel") || report.effects.some((e) => e.kind === "note" && e.text.startsWith("This did not run, because its target")), "a-right-guess-is-kept", ""); // unless what it names is not there
        // An answer that was ready before the sentence was over waits no longer.
        const first = [...this.lines.values()].find((l) => l.request === this.newest());
        if (intime && kept && first?.kind === "say" && this.live(first.request) && first.at > this.replacedAt && first.n > this.thoughts.get(first.request)!.lastN) {
          assert(report.effects.some((e) => e.kind === "tell" && e.n === first.n), "a-ready-answer-is-shown-when-the-sentence-ends", "line " + first.n);
          this.notes.push("head-start");
        }
        const looks = report.effects.some((e) => e.kind === "look");
        if (ready && !kept && !looks) assert(report.effects.some((e) => e.kind === "think"), "your-words-are-thought-about-at-once", this.hands);
        return this.apply(report);
      }
      case "touch":
        if (!this.yours) {
          // What you just said still counts, as long as nothing was planned from it.
          const x = this.thoughts.get(this.newest());
          const pure = !!x && !x.ended && !x.cancelled && x.why === "Why.Words" && ![...this.lines.values()].some((l) => l.request === this.newest());
          if (!pure) this.replaced();
        }
        this.touchedAt = t; this.yours = this.on; this.disturbed = this.step; this.yes = null;
        return this.apply(await tell(`touch ${t}`));
      case "no":
        this.replaced();
        return this.apply(await tell(`no ${t}`));
      case "yes": {
        const card = this.card;
        const id = card ? (a.old ? card.id - 1 : card.id) : 0;
        if (card && !a.old && intime) this.yes = { n: card.n, at: card.at };
        return this.apply(await tell(`yes ${t} ${id}`));
      }
      case "saw": {
        const s = this.shots.splice(a.i, 1)[0]!;
        const taken = s.moves === this.look && this.hands !== "Hands.Acting" && this.on;
        if (taken) {
          if (s.print !== this.seen?.print) this.retries = 0;
          this.seen = s;
          this.sawAt = t;
          this.valid = true;
        }
        const controls = s.controls.map((c) => `${c.id}:${c.name}:${c.x}`).join(" ");
        return this.apply(await tell(`saw ${t} ${s.moves} ${s.window} ${s.print} ${s.near} ${s.far} ${s.focus} ${controls}`));
      }
      case "line": {
        const n = this.nextLine++;
        const first = a.kind === "say" && this.live(a.request) && ![...this.lines.values()].some((l) => l.request === a.request);
        this.lines.set(n, { n, request: a.request, kind: a.kind, target: a.target, end: a.end ?? "-", careful: !!a.careful, at: this.step });
        const report = await tell(`line ${t} ${a.request} ${n} ${a.kind} ${a.target} ${a.careful ? 1 : 0} ${a.end ?? "-"}`);
        if (first && !this.early) assert(report.effects.some((e) => e.kind === "tell" && e.n === n), "an-answer-is-shown-at-once", "line " + n);
        return this.apply(report);
      }
      // The fast model answers. Its pick must be a line like any other, so `judge` checks it too.
      case "quick": {
        const x = this.thoughts.get(a.request)!;
        x.asked = true;
        const n = this.nextLine++;
        const report = await tell(`quick ${t} ${a.request} ${n} ${a.i} ${a.here ? 1 : 0}`);
        const c = x.shot.controls[a.i + 1]; // the window is not on offer
        const failed = !["Why.Words", "Why.Used", "Why.Resumed"].includes(x.why);
        const fair = !!c && a.here && !failed && !x.switched && c.name !== "Search" && !x.clicked.includes(c.name) && x.shot.controls.filter((o) => o.name === c.name).length === 1;
        const pick = report.effects.find((e) => e.kind === "picked");
        assert(!!pick === fair, "the-fast-model-only-makes-fair-clicks", `${c?.name} after ${x.why}`);
        if (!pick) return this.apply(report);
        assert(pick.text === c!.name, "the-fast-model-clicks-what-it-chose", pick.text);
        this.lines.set(n, { n, request: a.request, kind: "click", target: pick.text, end: "-", careful: false, at: this.step });
        x.ended = true;
        this.notes.push("picked");
        return this.apply(report);
      }
      case "broke": {
        const live = this.live(a.request);
        this.thoughts.get(a.request)!.ended = true;
        const report = await tell(`broke ${t} ${a.request}`);
        if (intime) assert(report.effects.some((e) => e.kind === "rest") === live, "a-broken-brain-ends-only-its-own-task", "request " + a.request);
        return this.apply(report);
      }
      case "garbled": {
        const live = this.live(a.request) && !this.thoughts.get(a.request)!.early;
        this.thoughts.get(a.request)!.ended = true;
        const report = await tell(`garbled ${t} ${a.request}`);
        if (live) assert(!report.effects.some((e) => e.kind === "rest" && e.text === ""), "a-senseless-call-is-not-the-end-of-the-work", "request " + a.request);
        this.notes.push("garbled");
        return this.apply(report);
      }
      case "end":
        this.thoughts.get(a.request)!.ended = true;
        return this.apply(await tell(`end ${t} ${a.request} ${a.rest ? 1 : 0}`));
      case "did": {
        const id = this.acting!.id;
        this.acting = null;
        if (a.changes && this.typed && !this.popup) { this.notes.push("popup"); this.popup = true; this.print++; this.far++; } else if (a.changes) this.change();
        this.disturbed = this.step; this.didAt = t;
        return this.apply(await tell(`did ${t} ${id} ${a.ok ? 1 : 0}`));
      }
      case "unsure": {
        const o = this.byId(a.order);
        const report = await tell(`unsure ${t} ${a.order}`);
        const asks = report.effects.some((e) => e.kind === "note" && e.text.includes("is not sure"));
        assert(!asks || (!!o && this.on && !this.yours && !this.early && !o.doubted), "an-order-in-doubt-asks-the-thinker-once", "order " + a.order);
        assert(!report.effects.some((e) => e.kind === "act" && e.order === a.order), "an-order-in-doubt-does-nothing", "order " + a.order);
        if (asks) { o!.doubted = true; this.notes.push("doubted"); }
        return this.apply(report);
      }
      case "judged": {
        const o = this.byId(a.order);
        const asked = o?.asked ?? null;
        const counts = !!o && !!asked && a.sure && t < asked.at + 3000 && asked.at > this.didAt && this.on && !this.yours && this.hands === "Hands.Free" && this.valid && this.seen!.window === o.window;
        const turned = counts && a.yes && !o!.was;
        this.judged = turned ? a.order : 0;
        const at = turned ? this.resolve({ kind: "turns", target: o!.target, end: "-", request: 0 }) : null;
        const allowed = !!at && (this.risk("turns", false, at) === "no" || o!.control === at.control);
        if (o) o.asked = null;
        if (counts) o!.was = a.yes && (o!.was || allowed);
        const report = await tell(`judged ${t} ${a.order} ${a.yes ? 1 : 0} ${a.sure ? 1 : 0}`);
        if (turned && allowed && intime) assert(report.effects.some((e) => e.kind === "act" && e.order === a.order), "acts-at-once-when-it-becomes-true", "order " + a.order);
        return this.apply(report);
      }
      case "found": {
        const o = this.byId(a.order);
        const good = !!o && o.kind.startsWith("sight") && a.window === o.window && a.age <= 250 && t - a.age >= this.didAt && this.on && !this.yours && intime && this.hands === "Hands.Free" && this.valid && this.seen!.window === o.window;
        const under = this.under(a.x);
        this.found = o && a.window === o.window && a.age <= 250 && t - a.age >= this.didAt ? { order: a.order, x: a.x } : null;
        const report = await tell(`found ${t} ${a.order} ${a.window} ${a.x} ${t - a.age}`);
        if (good) assert(report.effects.some((e) => e.kind === "act" && e.order === a.order) === (under !== "Send"), "a-seen-thing-is-clicked-at-once", under);
        return this.apply(report);
      }
      default:
        return this.apply(await tell(`tick ${t}`));
    }
  }
}

const rain = host<World, Act, null, { notes: string[] }>({
  open: async () => { await tell("reset"); const w = new World(); await w.act({ op: "on" }); return w; },
  act: async (w, a) => { await w.act(a); return null; },
  observe: (w) => ({ notes: [...new Set(w.notes)] }),
});

export default test<Act, {}, { rain: typeof rain }>({
  id: "session",
  maxSteps: 80,
  hosts: { rain },
  state: () => ({}),
  choices(w): Choice<Act>[] {
    const s = w.apps.rain;
    const c: Choice<Act>[] = [];
    const add = (weight: number, ...acts: Act[]) => { for (const a of acts) c.push(choice<Act>(a, Math.ceil(weight * 4))); };
    if (!s.on) { add(5, { op: "on" }); add(1, { op: "tick" }, { op: "touch" }); return c; }
    const thinking = [...s.thoughts.values()].some((t) => !t.ended && !t.cancelled);
    add(thinking || s.acting ? 0.5 : 6, { op: "words", early: false, same: false, typed: false });
    add(s.early ? 1 : 3, { op: "words", early: true, same: false, typed: false });
    add(1, { op: "words", early: false, same: false, typed: true }, { op: "words", early: false, same: false, typed: true, chose: true });
    // Stepping in while a sentence is still going on is rare, but it has its own rules.
    if (s.early) {
      const ready = [...s.lines.values()].some((l) => l.request === s.newest());
      add(ready ? 20 : 6, { op: "words", early: false, same: true, typed: false }); add(6, { op: "touch" });
      if (thinking && !ready) add(20, { op: "line", request: s.newest(), kind: "say", target: "-" });
    }
    add(s.typed ? 6 : 0.5, { op: "popup" }); add(1, { op: "tick" }, { op: "appChange" }, { op: "corner" }, { op: "touch" });
    add(0.3, { op: "off" }, { op: "quiet" });
    add(3, { op: "focusMove" });
    if (s.due >= 0) add(s.yours ? 14 : 3, { op: "due" });
    if (s.card) { add(12, { op: "yes", old: false }); add(2, { op: "yes", old: true }); add(1, { op: "no" }); }
    if (s.acting) { add(14, { op: "did", ok: true, changes: true }); add(4, { op: "did", ok: true, changes: false }); add(1, { op: "did", ok: false, changes: false }); }
    if (s.shots.length < 3) add(6, { op: "capture" });
    s.shots.forEach((_, i) => add(5, { op: "saw", i }));
    // The eyes may report things for orders that are gone, in windows that are gone, and late.
    for (let id = Math.max(1, s.made - 1); id <= s.made; id++) {
      const o = s.byId(id);
      if (o && !o.kind.startsWith("sight")) continue;
      add(o ? 3 : 0.5, { op: "unsure", order: id });
      for (const x of [5, 25, 500]) add(o ? 4 : 0.5, { op: "found", order: id, window: o?.window ?? s.window, x, age: 10 });
      add(0.5, { op: "found", order: id, window: o?.window ?? s.window, x: 5, age: 300 }, { op: "found", order: id, window: o?.window ?? s.window, x: 5, age: 100 }, { op: "found", order: id, window: 7, x: 5, age: 0 });
    }
    // Answers about the picture may come late, unclear, or for an order that is gone.
    for (let id = Math.max(1, s.made - 1); id <= s.made; id++) {
      const o = s.byId(id);
      if (o && o.kind !== "turns") continue;
      const w8 = o?.asked ? 6 : 0.4;
      add(w8, { op: "judged", order: id, yes: true, sure: true }); add(w8 / 3, { op: "judged", order: id, yes: false, sure: true }, { op: "judged", order: id, yes: true, sure: false });
    }
    // The two latest requests may still speak, so late replies after a correction are common.
    for (const [request, t] of [...s.thoughts].slice(-2)) {
      if (t.ended) continue;
      if (!t.asked && ![...s.lines.values()].some((l) => l.request === request))
        for (const i of [0, 1]) { add(4, { op: "quick", request, i, here: true }); add(1, { op: "quick", request, i, here: false }); }
      const say = (weight: number, kind: Kind, target: string, end?: string, careful?: boolean) => add(weight, { op: "line", request, kind, target, end, careful });
      for (const target of ["Next", "Send", "Search", "@25", "@500", "@905"]) say(1.5, "click", target);
      for (const target of ["Search", "Next", "-"]) say(1, "enter", target);
      say(1, "left", "-"); say(6, "type", "Search"); say(1, "type", "Send"); say(0.3, "click", "-");
      for (const [target, end] of [["Next", "Search"], ["Next", "Send"], ["Search", "@500"], ["@25", "Next"], ["Next", "Mail"]] as const) say(0.7, "drag", target, end);
      for (const [kind, target] of [["switch", "Mail"], ["switch", "Next"], ["click", "Mail"]] as const) say(0.7, kind, target);
      say(1, "click", "Next", "-", true); say(2, "say", "-"); say(1, "ring", "Next"); say(0.5, "end", "-");
      say(5, "sight", "-"); say(2, "sight2", "-"); say(3, "beat", "-"); say(1, "beatenter", "-"); say(1.5, "beatclick", "Next"); say(0.7, "beatclick", "Send"); say(1.5, "text", "-"); say(1, "wake", "-"); say(3, "turns", "Next"); say(0.7, "turns", "Send");
      add(1, { op: "broke", request }); add(1, { op: "garbled", request }); add(4, { op: "end", request, rest: false }, { op: "end", request, rest: true });
    }
    return c;
  },
  act(w, a) { w.hosts.rain.send(a); },
  check(w) { for (const n of w.snapshots.rain.notes) w.collect(n); },
});
