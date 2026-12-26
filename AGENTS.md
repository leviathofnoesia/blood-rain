# Blood Rain

A model-agnostic screen agent for Windows, written in Blood with no dependencies outside Blood itself (`std`, Blood's own `ui` packages and Windows system libraries). Tear is a dev-only test tool.

## Commands

- `blood check`, then `npm run build:sim`, then `npm run test:tear`. The Tear model runs `build/sim.exe`, so rebuild it after every change in `src/` or `test/sim.blood`.
- `npm run test:hands` reads and sends real input to a small window of its own for about 25 seconds. Nobody may touch the mouse or keyboard. Exit 2 means the PC was in use and nothing was sent.
- `test/ears.blood` plays a WAV file to the ears at real speed, so speech can be tested without opening the microphone. It reads the `BLOOD_RAIN_EARS_*` settings.
- `npm run test:tear` always plays the same 300 worlds. For new ones, run `npx tear test test/session.tear.ts --runs 400 --seed <N>` with other numbers; four at once take two minutes.
- `SIM_EXE=<path>` points the Tear model at another build, such as one with a planted bug.
- `bench/guard.py` patches exact lines, so that a benchmark can see only windows titled "BR test". It stops if those lines changed. Never benchmark with the normal build: it would send the whole desktop to the model.
- Then `bench/exam.py [case ...]` (what the Skydive demos show) and `bench/grid.py [seconds]` (OpenAI's grid test). Only one bench runs at a time, and no build beside it: `guard.py` cannot replace an exe that runs, and the old one is then tested.
- Never put a sentence or a thing from `bench/` into a prompt, a tool or an example. It happened once, and then the test measures memory. `bench/ask.py --fresh` and `bench/grid.py shapes` ask in words that no prompt knows. Do not tune on them.
- Only `bench/guard.py eyes` with `bench/grid.py eyes` may stand next to Skydive's numbers: there a model looks at every square. The normal build finds the square by colour after one model call, which is a different thing.
- After a change of the tools, the story or a rule for the thinker, start with `bench/ask.py` (15 s, no screen): it asks for the first step of each case many times at once. It reads requests that `bench/exam.py --keep` saved, so keep them again when the tools or the story changed. One case takes 8 s on the screen, so run only the cases that the change touches, and the whole exam once at the end.
- Blood Rain once crashed while starting (`0xc0000005 pc=0x0`, Blood 0.0.20, 1 in about 700 starts, not seen again in 500 more). The exam counts a crash as a failure and prints it.
- The bench browser must stay InPrivate. With a plain new profile Edge signs in with the Windows account by itself and shows its email address on the test page, which then goes to the model.
- The film: `bench/guard.py show` (`show eyes` for grid and arena), `film/record.py`, then `film/render.py` (12 minutes; with frame numbers it makes only stills). Times of the recordings stand in `film/src/plan.blood`. The video starts 0.2 to 0.45 s after the log says, so find the frame in which the box closes for each new recording. Look at the whole recording for notes of other programs before you use it.
- `film/hype.py` makes the second film from sources in `build/hype`. Its cuts are in `film/src/hype.blood`, its score in `beat.blood`. All of it is drawn in Blood.
- `bench/arena.py` is the hard test after the grid. If it goes badly, make Blood Rain better, never the game easier. Do not take pictures of the screen while the local model thinks: that slows it. A page must draw each change in several frames, or the browser loses one.

## Repos and releases

- This repo is public. Saccade (`leviathofnoesia/saccade`) is private and goes out only as `saccade.exe`, so do not link it. Everything that is pushed can be read by everybody for ever, so look at the diff for keys, names and paths first. Commit as `130219913+leviathofnoesia@users.noreply.github.com`; the plain name `leviath` belongs to somebody else on GitHub.
- The history from before 2026-12-25 is in the private `blood-rain-source`. The hype edit has clips with rights that are not ours: never publish it.
- `master` takes changes only by pull request with green checks. Only the owner has write access, so nobody else can merge; give it to nobody without a rule for approval. And `v*` tags cannot be moved. Actions are pinned to a commit; keep it so.
- A `v*` tag cannot be taken back. So publish as a pre-release, try the published setup on a GitHub runner (install, update from the last version, remove), and only then make it the latest.
- For a release: build from fresh clones (`saccade.exe` with `--release`), then `build/pack.exe <blood-rain.exe> <saccade.exe> release <out>` makes the setup program and the `blood-rain.exe` with icon and no terminal. The zip has that one, `saccade.exe`, the two texts and `licenses/`. Copy `release/licenses/` again from the installed Blood after an update of it. Then look for paths and keys in the exe, then `gh release create`. The README links to `blood-rain.mp4` in the latest release, so attach the film each time.

## How it fits together

One session never ends. Three parts run at the same time: the reflex (`standing.blood` and the `watch` thread) runs standing orders on every frame, the fast model (`quick.blood`) picks a next click, and the thinker (any model with tool calls) does the rest. `session.blood` is the only place that decides, and Tear plays the world around it.

- `src/session` decides, `src/line` is what the thinker can ask for, `src/asking` is what models are asked, `src/picture` is work on dots, `src/letters` draws text and `src/reading` reads it. None of them knows Windows.
- `src/win` is Windows: `see`, `act`, `show` and `models`. `src/app` ties all of it together: `desk.blood` is the main loop, `wires.blood` has the threads.
- `bench/guard.py` names files and exact lines in `src/`, so move them together. It stops with the name of the file if it finds a line gone.

## Rules that are not obvious from the code

- Without a setting we start the `saccade.exe` next to us (`saccade.blood`) if `saccade check` says that the card can run it, hidden and in a job, so it ends with us.
- The version stands in `src/version.blood`, `package.blood` and `release/READ ME.txt`. Change them together.
- The setup program is `blood-rain.exe` with the other files behind it (`parcel.blood`), so there is one code base. `pack` also writes into the finished exe what Blood cannot set: no terminal, the icon, and that Windows takes its libraries only from System32.
- The picture of the setup (`storm_shader.blood`) is one pixel shader over the desktop. It is off if Windows' animations are off. `release/storm.wav` was made with ElevenLabs, and its drop falls at 1.55 s, like `HIT` in the shader.
- Settings and setup are windows of a second process, or of this one before a session. A second start finds the first by the hidden window of the tray (`tray.blood`) and shows the settings. `Again` must take that window away before it starts the new copy.
- Windows gives the front to another program when our window in front closes. So `dress` brings each new window of ours forward, and whoever opens the next program calls `let_come_forward` before its own window is gone.
- Our windows are black in every photo and recording because of `screen_share_private`. The edges of triangles in `ui` are soft, so draw solid things twice, cut in other places (`brand.blood`), or lines shine through.
- A person who installs this knows nothing of terminals: unpack, start, choose a thinker, use. The window for that (`welcome.blood`) runs on the first thread, and `setup.blood` on the other one tells it what to show.
- Claude Code is only a thinker (`guest.blood`), never the fast model. We start the person's own program and never read its login. A key for an API is taken out of its settings, or the person would pay twice.
- "Continue with ChatGPT" never touches Codex: `chatgpt.blood` signs in at OpenAI itself (their "Sign in with ChatGPT" for open-source apps, whose devkit has a licence that we cannot use, so no code from there). `plan.blood` then talks to `/v1/responses`, which refuses tools outside a namespace, `temperature` and answers that are not streamed.
- Each renewal of the ChatGPT key makes the old one useless. So it has a file of its own (`chatgpt.txt`), which only `chatgpt.blood` writes, under a lock that all our programs share.
- To test a sign-in without a person: point the three addresses in `chatgpt.blood` of a scratch copy at a small server, and let a script be the browser. The real page can be asked with `curl`: 302 to `/log-in` means that OpenAI takes our address, and 400 that it does not.
- Without a graphics card one picture of a moving window takes so long that clicks no longer come through and the whole PC crawls. So `Beat.step` measures its own pace and stops everything when it is late.
- A copy that still asks for a thinker has no drop next to the clock, so `is_running` does not know it. The setup closes the windows of the installed exe too (`close_windows`), or an update ends with "still in use".
- The panel's drop beats at most every 66 ms and never while orders run. Each frame of ours is one for the eyes too, and `CALM_MS` needs 40 ms without any.
- A guest stays open, because it needs a second to start. Each question starts from an empty conversation. An old question is dropped in about 35 ms, so one thread is enough.
- `std.sys.Env` cannot be used in a forked thread, but `std.sys.Env.Snapshot` can. `blood check` does not find such worker errors, only `blood build` does.
- To see the window without the person noticing, start the program on a desktop of its own (`CreateDesktopW`) and read it with `PrintWindow`. Take `screen_share_private` out of a scratch copy first, or the picture is black.
- Saccade listens before its model is loaded, so an open port is no sign that it is ready; ask it something. We keep five connections to it open at the same time.
- `Session.handle` and its effects must run on the one thread that owns the input hook. With two threads, an old action can fire after a takeover.
- A new line of a plan needs a screen from after the last action. An order's click makes that screen old too (`dirty`).
- What an order found is good for `FRESH_MS`. An order never acts where the person has not allowed it: a found thing needs no name, but on a control with a risky name it ends the order.
- After typing, new names on the screen stop the rest of the plan (`has_new_choices`). Without it the model types a name, ignores the list of people that comes up, and sends.
- A tool call that makes no sense is `Garbled`: it goes into the story with the reason, and the thinker is asked again. It must never end the work without a word.
- The story and the tools give places in pixels of the picture, never of the screen, or the model copies a wrong point back.
- Mouse events go one per `SendInput` call, each press carries its own position, and they are sent by a thread of their own (`hand.blood`). When the thread that owns the hooks sends them itself, about 1 release in 1,500 stands still for 300 ms (the hook limit), and what the eyes find meanwhile is too old to use. The pointer goes back with `SetCursorPos`.
- Our hooks do not pass our own input on to the hooks of other programs, so a slow one cannot hold us up.
- Injected input tags (`dwExtraInfo`) must fit in 32 bits here. Larger values arrive cut off in the low-level hook.
- The hooks see our own events inside `SendInput`. `Shell.send` relies on this: if a send is not seen, the hooks are dead and the shell stops for good (`blind`).
- Windows that run as administrator are refused. There the hooks would not see the person, so takeover would not work.
- UI Automation calls wait on other apps, so they run only on the `read` thread. On the hook thread they would freeze the mouse, and on the `watch` thread they would hold up the reflex.
- The window is `controls[0]` with the id `Screen.window`. Its title never counts as a name for risk: a key sent to it is judged by the control that has the keyboard.
- `Screen.grid` marks change per 32 px tile, so a spinner does not block a click elsewhere. Mark 0 means always moving, and a planned spot there is never clicked.
- Risk is judged locally in `risk.blood`. The thinker can add risk but never remove it.
- `test/session.tear.ts` judges the session from its own records. Don't make it read session state, or it stops being evidence.
- Replies are text and drawings on the screen, never speech. Voice is input only.
- `check_tools` probes the configured model with the real tool list before hooks are taken.
- A `think` call can wait on the network after it is abandoned. There are three of these threads (`THINKERS`), so a correction does not wait for the old call.
- On the first step after words, the fast model and the thinker are asked at the same time, because the person waits. The thinker's answer is not even read before the fast model has passed: two answers for one screen could click the same thing twice.
- Thinking starts in the first pause of a sentence (`Words { early }`). Until the sentence is over nothing is shown and nothing is done (`c.early` in `session.blood`). If the words stay the same, the ready answer is used at once; that saves about 0.3 s.
- After words the eyes look at once (`Look.acted` is false). Only after our own click do they wait for the screen to change and settle.
- The fast model can be very sure about a click on a screen that does not have the right control, and it does not know what "whenever" means unless it is asked. `quick.blood` asks "is it here?" and "what does the person want?" as separate questions.
- What the person wants (use, rule, show, answer) is one choice question. As a yes-or-no question with "answer no if" the small local model got it backwards every time.
- The person sets one fast model, never two (`Model.is_here` selects the local path). On this PC that is `LiquidAI/d1-2B` in our own engine, Saccade, which has a repo of its own (`leviathofnoesia/saccade`). It answers `/v1/systemone` on `127.0.0.1:8011`.
- d1 scores: boxes are read raw, only yes-or-no and choices are cooled down by the 1.337 of `calibration.json`. With the wrong one the boxes stay right but look unsure (95 instead of 141 of 197 clicked).
- Local pointing (`place.blood`, `pointer.blood`) sends one `box` question on the whole window as a JPEG data URL in `images` with `"state":null` — never cut-outs and never a second model. Raw dots were not faster than JPEG.
- First look uses `FULL_LOOK` (500,000 dots, ~31 ms); once the target is found, repeat looks shrink down to `LEAST_LOOK` (300,000 dots, ~21 ms). At 200,000 d1 is sure and wrong in 1 of 5 pictures, whatever the size of the thing, so do not go lower without checking a few hundred layouts offline. Small looks require `BOX_SURELY`, a look after a click that changed nothing is always full (or the same mistake repeats for ever), and two small misses in a row keep the order at `FULL_LOOK`.
- The model may look at once when the place of the last click changed at all, but the same place (`SHAKY`) is not reported again before `STILL_MS`. Waiting instead cost 0.2 s whenever the next thing lay close to the last.
- Judge a change of the pointing on real screens with other people's words (ScreenSpot, `bevaya/ScreenSpot`), not on pages with shapes. Shapes only show speed and hangs.
- For an order the thinker gives three descriptions, and `hunt.blood` changes over when one finds nothing or is fooled. Short words for colour and outline ("small red teardrop shape") find best. "Not ..." or "excluding ..." halves the hits.
- A click that changes nothing makes its thing a dud for 2 s: it is painted over in the next picture (`Picture.cover`). Judge that only after `SHOWS_MS`, or the right thing is painted over.
- Do not let the thinker check or rewrite the descriptions while an order runs. Its new words drifted to other things.
- When the model on this PC is not sure, `Unsure` wakes the thinker once per order until it runs. Never let it click on a guess.
- After a click that changed nothing, the same spot must score higher (`again`), or a lookalike would be clicked forever.
- The thinker's answers to the same request change from day to day: one set of 130 gave 121, 111 and less for one sentence within hours. Compare two versions back to back.
- Pictures are shrunk and packed as JPEG in Blood (`shrink.blood`, `jpeg.blood`), with SIMD and all cores: 2 ms where GDI+ took over 20. Jev needs the same time for 640 and 980 pixels, and for one question or three, so there is nothing to win there.
- `Win32.ticks()` counts with the fine clock. `GetTickCount64` moves in steps of 16 ms, which made every short wait too long.
- The judge of `becomes_true` asks the local model "Is this true on the screen right now: ..." at `FULL_LOOK` dots (500,000) and Jev an end-state question at `LONG_EDGE`. `as_state` turns "changes from red to green" into "is green", because small local models say no to a change they cannot see, and "the red light is green" into "the light is green".
- `becomes_true` orders ask a model (`judge.blood`, the fast model) if a statement is true in each new picture. The thinker writes a statement, because its yes-or-no questions were now and then the wrong way round. It asks at most one question at a time and two a second. An answer about a picture from before our last action, or older than 3 s, does not count. The first yes fires too: the thing may already be there. The tool offers it only if a fast model is set.
- The Luna of a ChatGPT plan clicks at once for "go to X when Y fails", whatever its effort. So `limited` sends such a click back once (`says_when`). "If" is left out: sent back too, "if there is a Send button, press it" waited for something else.
- Tools of a ChatGPT plan are not strict, so a needed argument can be missing (`read_part`).
- "Where" and "how" questions never cause real input (`asks_the_way`). Models like to do it instead of showing it.
- `sees` orders (`pointer.blood`, `point.blood`) let the fast model find a thing by words. Jev gets a ruler along two edges and is asked for a box too, with "A person wants this: ..." and not "where is ...", because people say what they want and do not describe the thing. On 200 real screens the box was right 165 times and the ruler 112 times; among lookalikes the ruler is better. Small and both agree: click. Else a closer second look, and that one decides (`by_box`).
- Test a model's own question types on real screens before you build a way around them. With shapes alone our ruler looked better than Jev's box.
- The answer about a picture is 0.1 s old when it comes. The `watch` thread passes the place on as `Found` only if the pixels there still look the same, so the session's rules need no exception.
- A `sees` order that names another control as its target becomes `becomes_true` (`followed`), because then the thing is a sign to wait for. Before that it clicked the sign.
- "Much faster" ended the order in 26 of 40 answers until `end_order` said how to change one. One exam run had passed. Replay a saved request 20 times before you trust a second step.
- Jev also beat OpenAI's `/decisions` at judging pictures (2 wrong of 120 at 0.12 s, against 11 at 0.29 s). Pictures need the header `TypeSafe-Danger-Zone-Images: true` and sides of 280 to 1,568 pixels.
- One word in a text order also matches with other endings (`stem`), because the person says "fails" and the page says "failed".
- `along.blood` streams speech to a `wss://` server and closes off a stretch at each 0.2 s pause, so the words are written down before the sentence ends at 0.6 s. Text that is not final only starts the thinking, in a pause of 170 ms or after a full stop. "Stop" works at once.
- `near.blood` talks to models on this PC over a bare socket: 0.06 ms for a small question where WinHTTP takes 0.24, and 0.4 against 0.8 for a picture. An older test of whole looks hid this behind the time of the model. On Windows a refused local connection is tried again for 2 s unless `WSAIoctl` `0x98000011` turns that off, and `setsockopt` needs its value in a `mut`, or it reads nothing and still says yes.
- All that a thought of the thinker leaves behind is in `Session.thought`. A new one starts from `Thought.none()`, so nothing old can stay by mistake.
- Shapes and letters are drawn in Blood (`ink.blood`, `src/letters`). Windows only gives the font files. Arabic is joined and right-to-left text is turned, but Hindi and other scripts of India are not: their signs come out one by one, in the wrong order.
- Texts on the screen are read by a small network of our own (`src/reading`). `weights.blood` is made by `local/reader/make.py`, never by hand. `local/reader/net.py` and `net.blood` must stay the same. The reader cuts its lines with `strokes`, `lines` and `crop`, so teach it again after changing those. Compare on whole pages and real screens, not on single lines: most misses were lines cut wrong, not signs read wrong.
- PyTorch needs most of a second for each new size of input on this card, so `learn.py` fills lines up to a few fixed widths.
- WinHTTP ends a quiet WebSocket after the receive timeout, so that is 0 for sockets.
- `Shell` runs an `Act` and then passes it on. Tear talks to the session directly, so it cannot see a mistake in `Shell`, `src/app` or the overlay; run the exam after changing them.
- Models miscount, so `count` is a tool of its own: it takes a point on one thing and the computer counts what looks the same (`Look.count`).
- Models forget things that `lines.blood` and `brain.blood` put right: a drawing with `{time}` becomes a running label, a fast click at a bare point follows the thing (`followed`), and `say` is refused once after "how many".
- Models also guess who gets a message. `guesses_who` refuses a click in a list of people when more than one fits what was typed and the person's words do not tell them apart.
- The fast model is not asked about words that follow something we said, drew or ordered (`is_reply`). On "bigger" it clicked Maximize.
- The person's pointer is part of the captured picture. A thing under it looks cut in two, so `box_at` measures along several lines.
- `Live` gets frames from desktop duplication. A rotated screen arrives unrotated, so `paste` turns it. Opening the feed takes 0.3 s, so it stays open between requests, but nothing is read then. The whole last frame stays on the card (`Pane.kept`), and only the parts that changed are copied from there: 0.1 ms for small ones, 3 ms for a full screen.
- A window that is not in front is a control with the kind `BEHIND` and no size. Only `Op.Switch` may aim at it, and it may aim at nothing else.
- The thinker sees only the window in front. `switch_window` must carry a `remember` note, or it goes back and forth between two windows forever.
- `ui` works only on the first thread, so `main` draws the parts (`kit.blood`) and `live` runs the session, the hooks and the panel on another one. Its windows are `OverlayHud`, because the other kinds take the keyboard or have square corners.
- `ui` draws a part again only after a press on it. For all else call `invalidate_all`. The exam reads the log, so it did not see that a new item on a list never came up: look at a recording after a change of the parts.
- A press on a part is `Chose`, not `Words`, so it can never be the yes of a card.
- The overlay's windows are left out of screen capture, so you cannot screenshot them. To see them, build a scratch copy with `Ui.unseen(h, 0)`.
- Keys that answer a card or open voice typing are still down when we hear them. Wait until they are up before sending input, or Windows sees a different shortcut.
- While the box is open, `Desk.serve` reports a `Touch` on every pass, so nothing runs while the person writes.
- Browsers list no page until somebody has asked once. `page_missing` waits for it, or both models see only the title bar.
- Models on the internet go through WinHTTP because Blood's own TLS is unaudited. Redirects are not followed, so the key goes only to the address in the settings.

## Blood on Windows

- COM methods are called with `@indirect fn name(fp: u64, this: u64, ...)`, where `fp` is the address from the object's method table. `"@indirect"` must be in `ffi.symbols`.
- `fork` takes a `Channel` view but not a struct that holds one. Bind the fields to locals first.
- Only a root (`main`, a test, a `@c_fn`) can `provide { std.Unsafe }`.
- `rejected emit: I/O errno 2` can mean the build cache path is too long. Move the project or pass a short `--db`.
