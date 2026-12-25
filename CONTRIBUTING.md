# Contribute

Thank you for helping. You do not need to write code: a report from another PC, another model or another app is worth a lot.

## Report something

[Open an issue](https://github.com/leviathofnoesia/blood-rain/issues/new/choose) and choose what fits. Look at your text and pictures first: they can show private things. Never paste a key.

For a security problem, read [SECURITY.md](SECURITY.md).

## Build it

You need Windows, [Blood](https://github.com/anomalyco/blood/releases) 0.0.23 or newer, and for the tests [Node](https://nodejs.org) and [Bun](https://bun.com).

```powershell
npm ci
blood check
npm run build:app
```

The program is then `build\blood-rain.exe`.

## Test it

```powershell
npm run build:sim
npm run test:tear
```

This plays 300 random worlds around the session and takes about a minute. It needs no model, no key and no screen. Pull requests run the same on GitHub.

| Also there | What it does |
| --- | --- |
| `npm run test:hands` | Moves the real mouse in a window of its own for 25 seconds. Do not touch the PC |
| `bench/exam.py`, `bench/grid.py`, `bench/arena.py` | Real models and real input. **They cost money** if the model is on the internet, and nobody may use the PC. Build with `bench/guard.py` first, so that the model sees only the test pages. You need Python and Edge |

You do not have to run these for a pull request. Say which ones you did not run.

## Send a change

1. For something big, open an issue first, so that no work is wasted.
2. One change for each pull request. Say what was wrong, and then what you did.
3. Say what you tested, and on what.
4. The owner, @leviathofnoesia, reviews every change and is the only one who merges. The checks must pass first. Changes to `.github`, to `src/win/act` and to `src/line/risk.blood` are read most carefully, because they decide what the program may do on a PC.

[AGENTS.md](AGENTS.md) tells how the parts fit together, and which rules are not obvious from the code. Read it before you change `src/session`, `src/win/act` or a prompt.

A few things we hold on to:

- **The person stays in charge.** Nothing may weaken the stop when the mouse moves, or the question before something is sent, bought or deleted.
- **No new libraries.** The program needs only Blood and Windows. A pull request with a binary file, or with code that nobody can read, is closed.
- **Honest numbers.** Never put a sentence from `bench/` into a prompt, and never make a test easier so that it passes.
- **Simple English** in texts and comments: short sentences and common words.

By sending a change you agree that it is under the [MIT license](LICENSE).
