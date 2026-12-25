// The arena. It starts as the grid test. When its clock hits 0, the drop wakes up, the grid falls back, and the test becomes a game.
// Only drops of blood count. Whoever clicks a trap, or leaves a drop alone for too long, loses 1 of 10 health.
//   ?s=10 seconds of grid test   ?w=7 seconds for each wave   ?from=4 starts with that wave   ?shots=60 posts pictures with the right answers instead
const TEST = +(Q.get('s') ?? 10), LONG = +(Q.get('w') || 7), HEALTH = 10, DEPTH = 5, FAR = 19.5
const BLOOD = { kind: 0, skin: 'blood' }
const TRAPS = {
  colour: { kind: 0, skins: ['ice', 'acid'], flip: .45 }, cube: { kind: 1, skins: ['blood'] }, ball: { kind: 2, skins: ['blood'] },
}
// `late` is how many seconds a drop waits. A turncoat is blood only for a moment, and a trap the rest of the time.
const WAVES_OF_PLAY = [
  { title: 'Hit the drops of blood', traps: [], late: 1.5 },
  { title: 'Not the wrong colour', traps: ['colour', 'colour', 'colour', 'colour'], late: 1.2 },
  { title: 'Not the wrong shape', traps: ['cube', 'ball', 'cube', 'ball', 'cube'], late: 1.2 },
  { title: 'Turncoats: only while they are blood', traps: ['colour', 'cube'], turncoat: true },
  { title: 'Now they run', traps: ['colour', 'cube', 'ball', 'colour'], speed: 2.6, late: 1 },
  { title: 'Everything at once', traps: ['colour', 'cube', 'ball', 'colour', 'ball', 'cube'], speed: 3.4, orbit: .22, late: .8, turncoat: .25 },
].slice((Q.get('from') || 1) - 1)

const el = i => document.getElementById(i), log = (w, x) => fetch('/log', { method: 'POST', body: JSON.stringify({ w, ...x }) })
const mix = (a, b, u) => a + (b - a) * u, some = a => a[Math.random() * a.length | 0], between = (a, b) => mix(a, b, Math.random())
/** 0 before `a`, 1 after `b`, smooth between. */
const ramp = (a, b, x) => { const u = Math.min(Math.max((x - a) / (b - a), 0), 1); return u * u * (3 - 2 * u) }

let now = 0, phase = 'test', since = 0, first = 0, cell = null, shown = 0, waveNo = 0, things = [], parts = [], rings = [], shake = 0, hurt = 0, cam, yaw = 0, sink = 0
const score = { hits: 0, beside: 0, health: HEALTH, times: [], off: [], damage: [], waves: [], test: [] }

const eye = (o, open = 1) => { const n = Math.floor(now / .6 + o.seed), g = k => Math.sin(k * 91.7 + o.seed * 7) * .42; return [g(n), g(n + 50) * .6, open] }
const skin = o => o.turncoat ? ((now - o.born) % 1.05 > .6 ? 'blood' : 'ice') : o.skins ? o.skins[Math.floor((now - o.born) / (o.flip || 9e9)) % o.skins.length] : 'blood'
const isGood = o => o.goal && skin(o) === 'blood'
const middle = o => project(cam, o.x, o.y + .02, o.z)

/** Moves a thing to a free place, away from all others and from where it was. */
function land(o) {
  const old = { ...o }, wave = WAVES_OF_PLAY[waveNo]
  for (let i = 0; i < 80; i++) {
    o.x = between(-7.2, 7.2); o.z = between(-5.6, 4.6); o.y = -DEPTH + .8
    const m = middle(o)
    if (Math.abs(o.x - old.x) + Math.abs(o.z - old.z) < 2.5 || m.x < 60 || m.x > innerWidth - 60 || m.y < 200 || m.y > innerHeight - 150) continue
    if (things.every(b => b === o || Math.hypot(middle(b).x - m.x, middle(b).y - m.y) > m.unit * 2.1)) break
  }
  const way = Math.random() * 7
  Object.assign(o, { vx: (wave.speed || 0) * Math.cos(way), vz: (wave.speed || 0) * Math.sin(way) * .7, born: now, seed: Math.random() * 99, until: now + between(1.1, 2.4), clean: 0 })
  return o
}
function start(n) {
  waveNo = n; since = now; phase = 'play'; things = []
  score.waves.push({ title: WAVES_OF_PLAY[n].title, hits: 0, damage: 0 })
  goal(); for (const k of WAVES_OF_PLAY[n].traps) things.push(land({ ...TRAPS[k], name: k }))
  el('wave').textContent = WAVES_OF_PLAY[n].title; log('wave')
}
function goal() { const t = WAVES_OF_PLAY[waveNo].turncoat; things.unshift(land({ ...BLOOD, goal: true, turncoat: t === true || Math.random() < t })) }

function burst(x, y, z, n, colour, fast = 1) {
  for (let i = 0; i < n && parts.length < PARTS; i++) { const a = Math.random() * 7, v = between(1, 6) * fast; parts.push({ x, y, z, vx: Math.cos(a) * v, vy: between(2, 9) * fast, vz: Math.sin(a) * v, r: between(.03, .10) * fast, life: 1, colour: colour.map(c => c * between(.5, 1)) }) }
}
function ring(x, z, much) { rings.unshift([x, z, now, much]); rings.length = Math.min(rings.length, WAVES) }
function splash(x, z) { for (let i = -2; i <= 2; i++) for (let k = -2; k <= 2; k++) { const c = Math.floor(x + SIDE / 2) + i, r = Math.floor(z + SIDE / 2) + k; if (Math.random() < 1.1 - Math.hypot(i, k) * .42) stains[r * SIDE + c] = Math.min(stains[r * SIDE + c] + 60, 170) } }
function harm(why) {
  if (score.health === 0) return
  score.health--; score.damage.push({ t: now, why }); score.waves.at(-1).damage++; hurt = 1; shake = 1
  if (score.health === 0) finish()
}

addEventListener('pointerdown', e => {
  const t = performance.now()
  if (phase === 'test') {
    const r = { x: innerWidth / 2 - 320, y: innerHeight / 2 - 320 }
    if (Math.floor((e.clientX - r.x) / 40) !== cell[0] || Math.floor((e.clientY - r.y) / 40) !== cell[1]) return void score.beside++
    if (first) score.test.push(t - shown); else first = now
    el('n').textContent = score.test.length; el('a').textContent = Math.round(score.test.reduce((p, v) => p + v, 0) / (score.test.length || 1)) + ' ms'
    jump()
  } else if (phase === 'awake') {
    burst(0, .2, 0, 500, [.5, .02, .05], 1.9); ring(0, 0, 2.4); shake = 1.5; splash(0, 0); start(0)
  } else if (phase === 'play') {
    // The nearest thing under the pointer gets the click.
    const under = things.filter(o => { const m = middle(o); return ((e.clientX - m.x) / (m.unit * .62)) ** 2 + ((e.clientY - m.y) / (m.unit * .82)) ** 2 < 1 }).sort((a, b) => middle(a).w - middle(b).w)[0]
    if (!under) { score.beside++; const m = middle(things[0]); return void score.off.push([now, e.clientX - m.x, e.clientY - m.y, now - things[0].born, things[0].turncoat ? 1 : 0].map(v => Math.round(v * 100) / 100)) }
    if (!isGood(under)) { under.flash = 1; return harm(under.goal ? 'turncoat' : under.name) }
    score.hits++; score.waves.at(-1).hits++; score.times.push(t - (under.turncoat ? (under.clean || t) : under.seen || t))
    burst(under.x, under.y, under.z, 30, [.30, .01, .03]); ring(under.x, under.z, .8); splash(under.x, under.z)
    things = things.filter(o => o !== under); goal()
  }
}, true)

function jump() { let c; do c = [Math.random() * 16 | 0, Math.random() * 16 | 0]; while (cell && c[0] === cell[0] && c[1] === cell[1]); cell = c; shown = 0; requestAnimationFrame(() => shown = performance.now()) }
function finish() {
  phase = 'end'; since = now; things = []
  const z = [...score.times].sort((a, b) => a - b), avg = z.reduce((p, v) => p + v, 0) / (z.length || 1)
  const seconds = score.waves.length * LONG
  el('end').innerHTML = `${score.hits} hits<p>${score.health ? `${score.health} of 10 health left` : 'No health left'}. ${Math.round(avg)} ms for each.</p>`; el('end').style.display = 'grid'
  log('arena', { hits: score.hits, health: score.health, beside: score.beside, seconds, avg, p50: z[z.length / 2 | 0], p95: z[z.length * .95 | 0], max: z.at(-1), damage: score.damage, off: score.off, waves: score.waves, test: score.test.length })
}

/** Moves everything on by `dt` seconds and gives what is to be drawn. */
function step(dt) {
  now += dt
  const m = phase === 'test' ? 0 : phase === 'wake' || phase === 'awake' ? now - since : 9
  const open = ramp(.9, 2.4, m), turn = ramp(.8, 2.5, m), wave = WAVES_OF_PLAY[waveNo]
  if (phase === 'test' && first && now > first + TEST) { phase = 'wake'; since = now; cell = [(cell[0] - 7.5), (cell[1] - 7.5)]; log('wake') }
  if (phase === 'wake' && m > 2.9) { phase = 'awake'; document.body.className = 'on' }
  if (phase === 'awake' && m > 9) start(0)
  if (phase === 'play' && now > since + LONG) waveNo + 1 < WAVES_OF_PLAY.length ? start(waveNo + 1) : finish()
  if (phase === 'play' && wave.orbit) yaw += wave.orbit * dt * Math.cos((now - since) * .9)
  sink += ((phase === 'play' || phase === 'end' ? 1 : turn * .5) - sink) * (SHOTS ? 1 : Math.min(dt * 6, 1))
  shake *= Math.exp(-7 * dt); hurt *= Math.exp(-4 * dt)
  cam = camera({ x: Math.sin(now * 61) * shake * .12, y: mix(0, -DEPTH + .1, sink), z: Math.cos(now * 53) * shake * .12, far: mix(innerHeight / 80 / Math.tan(FOV / 2), FAR, turn), pitch: mix(Math.PI / 2, .74, turn), yaw })
  let show = []
  if (phase === 'test') show = [{ x: cell[0] - 7.5, y: .03, z: cell[1] - 7.5, yaw: 0, lean: Math.PI / 2, wide: .48, high: .475, thick: .012, flash: 0, eye: [0, 0, 0], ...BLOOD }]
  else if (phase === 'wake' || phase === 'awake') {
    const go = 1 - ramp(0, .45, m), fat = ramp(.5, 1.5, m), big = mix(.48, 2.7, ramp(.5, 2.1, m)) * (1 + .05 * Math.sin(m * 5) * open)
    show = [{ x: cell[0] * go, y: .03 + 1.2 * ramp(.6, 2, m), z: cell[1] * go, yaw: Math.PI * 2 * ramp(1, 2.6, m) + .25 * Math.sin(m * 2.2) * open, lean: mix(Math.PI / 2, .35, turn), wide: big, high: big, thick: mix(.012, 1, fat), flash: 0, eye: [.35 * Math.sin(Math.floor(m / .5) * 9), .1, ramp(2.35, 2.75, m)], ...BLOOD }]
  } else {
    for (const o of things) {
      if (o.vx) { o.x += o.vx * dt; o.z += o.vz * dt; if (Math.abs(o.x) > 7.4) o.vx = -Math.sign(o.x) * Math.abs(o.vx); if (o.z > 4.8 || o.z < -5.8) o.vz = -Math.sign(o.z) * Math.abs(o.vz) }
      if (!o.goal && now > o.until && phase === 'play') land(o)
      o.flash = (o.flash || 0) * Math.exp(-9 * dt)
      if (o.turncoat) { if (skin(o) === 'blood') o.clean ||= performance.now(); else o.clean = 0 }
      o.seen ||= performance.now()
    }
    const g = things[0]; if (phase === 'play' && now - g.born > (g.turncoat ? 3.2 : wave.late)) { harm('too slow'); if (phase === 'play') { things.shift(); goal() } }
    show = things.map(o => { const u = now - o.born, pop = 1 + .22 * Math.exp(-13 * u) * Math.cos(u * 34); return { ...o, skin: skin(o), yaw: yaw + .3 * Math.sin(now * 1.6 + o.seed), lean: .5, wide: .8 / pop, high: .86 * pop, thick: 1, flash: o.flash || 0, eye: eye(o) } })
  }
  for (const p of parts) { p.vy -= 26 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.life -= dt * 2.6; if (p.y < -DEPTH) { p.y = -DEPTH; p.vx = p.vy = p.vz = 0 } }
  parts = parts.filter(p => p.life > 0)
  if (Math.random() < dt * 20) for (let i = 0; i < stains.length; i++) stains[i] = stains[i] * .96
  return { cam, t: now, push: m >= 9 ? 60 : ramp(.6, 2.6, m) * 34, depth: DEPTH, open, waves: new Float32Array(WAVES * 4).map((_, i) => rings[i >> 2]?.[i % 4] ?? -9), things: show, spots: new Float32Array(24).map((_, i) => { const o = show[i / 3 | 0]; return o ? [o.x, o.z, o.wide * open][i % 3] : [99, 99, 0][i % 3] }), parts, hurt }
}
function hud() {
  if (phase === 'test') el('s').textContent = Math.max(0, Math.ceil(first ? TEST - (now - first) : TEST)); else el('s').textContent = 0
  el('hits').innerHTML = `${score.hits}<small>hits</small>`
  const last = score.times.slice(-20); el('pace').textContent = last.length ? `${Math.round(last.reduce((p, v) => p + v, 0) / last.length)} ms each` : ''
  el('clock').textContent = Math.max(0, Math.ceil(WAVES_OF_PLAY.length * LONG - (phase === 'play' ? waveNo * LONG + now - since : phase === 'end' ? 999 : 0)))
  el('life').innerHTML = Array.from({ length: HEALTH }, (_, i) => `<i class=${i < score.health ? '' : 'off'}></i>`).join('')
}

/** Four pictures in a row of each wave, 50 ms apart, with what is right on them, to try a model without a screen. */
async function shots() {
  phase = 'end'
  for (let i = 0; i < SHOTS; i++) {
    phase = 'end'; since = now = 100 + i * 10; step(0); start(i % WAVES_OF_PLAY.length); const age = between(.03, .9); since = now - age
    for (const o of things) { o.born = now - age * (o.goal ? 1 : between(.2, 1)); o.until = 1e9 }
    if (i % 3) { splash(between(-6, 6), between(-5, 5)); burst(between(-6, 6), -DEPTH + 1, between(-5, 4), 30, [.30, .01, .03]) }
    for (let k = 0, frame; k < 4; k++) {
      for (let f = 0; f < (k ? 3 : 6); f++) frame = step(1 / 60)
      paint(frame)
      await log('shot', { i, k, wave: WAVES_OF_PLAY[waveNo].title, picture: scene.toDataURL('image/jpeg', .95), w: innerWidth, h: innerHeight, right: isGood(things[0]), things: things.map(o => { const m = middle(o); return { name: o.goal ? (isGood(o) ? 'goal' : 'turncoat') : o.name, x: m.x, y: m.y, rx: m.unit * .62, ry: m.unit * .82 } }) })
    }
  }
  log('done')
}

if (SHOTS) { yaw = 0; addEventListener('load', shots) } else {
  jump(); let before = 0, painted = '', times = 0
  // In the test nothing moves, so it is drawn only after a change. The browser can lose a frame, so then it is drawn five times.
  requestAnimationFrame(function loop(t) { const dt = Math.min((t - (before || t)) / 1000, .05); before = t; const frame = step(dt), is = phase === 'test' ? cell + ' ' + innerWidth : ''; if (is !== painted) { painted = is; times = 0 } if (!is || times++ < 5) paint(frame); hud(); requestAnimationFrame(loop) })
  log('open', { t: Date.now() })
  // ?demo plays by itself, to look at the game without Blood Rain.
  if (Q.has('demo')) setInterval(() => {
    const m = phase === 'test' ? { x: innerWidth / 2 - 300 + cell[0] * 40, y: innerHeight / 2 - 300 + cell[1] * 40 } : phase === 'awake' ? { x: 0, y: 0 } : phase === 'play' && isGood(things[0]) ? middle(things[0]) : null
    if (m) dispatchEvent(new PointerEvent('pointerdown', { clientX: m.x, clientY: m.y }))
  }, 90)
}
