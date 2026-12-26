<div align="center">

<img src="docs/hero.png" alt="Blood Rain: a drop of blood with an eye" width="820">

**Our own open-source take on OpenAI's Skydive: an app for Windows that uses your computer for you.**<br>
Say or type what you want, and keep talking. It sees your screen, and it clicks, types and draws on it.

[What it is](#what-it-is) · [Install](#install) · [What it needs](#what-it-needs) · [Use](#use) · [Privacy](#what-leaves-the-pc) · [Settings](#settings) · [Contribute](#contribute)

</div>

![Circle the export button, then thicker, then make it green](docs/talk.webp)

## What it is

**An app, not a library.** You install it, choose who thinks for it, and press Ctrl+Shift+Space. There is nothing to program. It does what Skydive does, but you choose the model.

The download has two programs, and they are easy to mix up:

| | Blood Rain | Saccade |
| --- | --- | --- |
| What is it? | The app that you talk to | An engine that runs one small AI model on your graphics card |
| What does it do? | Listens, plans, clicks, types, draws, and asks before anything risky | Gets one picture and one question, such as "where is the red button?", and answers in about 33 ms |
| Does it click? | Yes | No. It only answers |
| Do you need it? | Yes | No. It is for people with an NVIDIA card. Others can use a fast model on the internet, or none |

In short: **Blood Rain is the one that works, and Saccade is a pair of fast eyes for it.** You never talk to Saccade. Blood Rain starts it and closes it again.

[![Saccade: 33 ms for a look at the whole screen, where llama.cpp needs 105 ms](docs/saccade-race.webp)](docs/saccade.md)

[**Meet Saccade**](docs/saccade.md): how it looks at a screen in 33 ms, and how to use it in a program of your own.

- **One session that never ends.** "Thicker", "in red" or "much faster" change what it just did.
- **Any model.** It works with every service that has OpenAI-style tool calls, on the internet or on your PC.
- **It can wait and repeat.** "When the light turns green, click start" becomes an order. Your computer then runs it on each new picture of the screen.
- **You stay in charge.** Move the mouse and it stops within 6 ms. It asks each time before it sends, buys, deletes or publishes.
- **Small.** Both programs together are 8 MB, need only Windows, and are written in [Blood](https://blood-lang.org).

It answers with text and drawings on the screen. It never speaks.

[Watch the film](https://github.com/leviathofnoesia/blood-rain/releases/latest/download/blood-rain.mp4) (2:38). Every recording in it has its real speed.

## Install

1. Download [`Blood-Rain-Setup.exe`](https://github.com/leviathofnoesia/blood-rain/releases/latest/download/Blood-Rain-Setup.exe) and start it. It is only for you, so it asks for no administrator.
2. Choose who thinks for you:
   - **Use Claude Code.** Needs [Claude Code](https://claude.com/product/claude-code) on this PC. Your subscription pays, and no key is needed.
   - **Continue with ChatGPT.** Your browser opens, and you sign in at OpenAI. Your ChatGPT plan pays, and nothing else has to be installed.
   - **I have an API key**, from OpenAI or any service with OpenAI-style tool calls.
3. Open the window you want to work in, press **Ctrl+Shift+Space**, and say or type what you want.

If you are not signed in yet, your browser opens for that. If your NVIDIA card can run the fast model, Blood Rain downloads it at the first start, about 4 GB. You can start without it.

A short tour then shows what you can ask for. You find it again in the settings, or with a right click on the drop next to the clock.

A session uses up your plan, and the rules of your plan count here too. For Claude, Blood Rain only starts the Claude Code that you installed and never reads its login. For ChatGPT, OpenAI gives Blood Rain a key of its own. It lies locked on your PC, and you can take it back in the settings of ChatGPT.

The programs are not signed yet. If Windows says "Windows protected your PC", choose **More info** and then **Run anyway**. The SHA-256 of each file stands in the release.

Blood Rain lives next to the clock: click the drop there for the settings, or right-click it to quit. If another app has Ctrl+Shift+Space, it takes the next free keys and tells you which.

To update, press **Check for updates** in the settings, or start a newer setup file. Your settings stay. To remove it, use the list of apps in Windows, which can also delete your settings and the 4 GB model.

If you do not want to install anything, `blood-rain.zip` has the same programs. Unpack it and start `blood-rain.exe`.

## What it needs

The models do the heavy work, on the internet. A normal PC is enough.

| | |
| --- | --- |
| Windows | 10 version 2004 or newer, or 11 |
| Processor | Intel or AMD with AVX2, from about 2013 |
| Memory | about 155 MB while it waits, and about as much again for Claude Code |
| Graphics card | any with Direct3D 11 |
| Disk | 8 MB |
| Internet | always, except for models on your own PC |

It works with two models:

- **The thinker** understands you and plans. You always need one: Claude, ChatGPT, or any server with OpenAI-style tool calls. That server can also run on your PC. We did not test that, and such a model needs a lot of memory of its own.
- **The fast model** finds things and clicks them. Normally that is d1-2B in Saccade. Without a fast model Blood Rain is slower, and it cannot wait for things that need a description, such as a light that turns green.

### On your own card, with Saccade

This happens by itself if your card can do it. The first start downloads the model [d1-2B](https://huggingface.co/LiquidAI/d1-2B) of LiquidAI, about 4 GB. That model has a [licence of its own](https://huggingface.co/LiquidAI/d1-2B/blob/main/LICENSE). After that each start takes 10 to 20 seconds, until the model is in the graphics card. A switch in the settings turns it off.

You need an NVIDIA RTX 30 card or newer with 3 GB of free graphics memory, up to 650 MB more memory, and 4 GB on the disk. We only tested an RTX 3070 with 8 GB.

No picture for a click or an order then leaves the PC. Only the thinker still gets pictures.

### On the internet, with Jev

[Jev](https://typesafe.ai) works on any PC, instead of Saccade. It is slower and costs a little.

```powershell
setx BLOOD_RAIN_QUICK_URL "https://api.typesafe.ai/v1"
setx BLOOD_RAIN_QUICK_MODEL "jev-1.16.0"
setx BLOOD_RAIN_QUICK_KEY "your key"
```

## Use

| Press | What happens |
| --- | --- |
| Ctrl+Shift+Space, or the keys you chose | Starts a session. With a speech server it listens at once, and a second press opens the box. Without one the box opens. Type and press Enter |
| Ctrl+T in the box | Opens or mutes the microphone. Without a speech server it opens Windows voice typing, which sends your voice to Microsoft |
| Move the mouse, or press a key | You take over at once. It goes on after a second of quiet |
| Tab, or Esc, while it asks | Yes, or no |
| Esc twice, or say "stop" | Stops everything. Drawings go away too |
| Ctrl+Q in the box | Quits |

Things to say:

- "Circle the export button", then "thicker", then "make it green"
- "Whenever the export fails, press retry"
- "When the light turns green, click start"
- "Play this game by itself", then "much faster"
- "Set a timer for five minutes", or "make a checklist: milk, eggs, bread"
- "Write to Andrew that the report is ready". If there are two, it shows a button for each

`blood-rain.exe "what to do"` runs one request in the next window you click, and then ends.

## How fast

This is OpenAI's grid test: a thing jumps to another of 256 cells each time it is clicked, for one minute. A model looks at a new picture for every click.

| | Clicks a minute | Time for each |
| --- | --- | --- |
| **Blood Rain with Saccade** | **1,286** | **45 ms** |
| **Blood Rain with Jev** | **339** | **174 ms** |
| Skydive, Fastest | 322 | 178 ms |
| Skydive, Default | 210 | 277 ms |

Ours come from our own page and PC. The numbers for Skydive are the ones OpenAI published, on its page and hardware.

That test became too easy. So when its clock hits 0, the page turns into a game with traps. Nobody says anything new to Blood Rain, and it only sees the picture:

![The grid test turns into a 3D game, and Blood Rain plays it](docs/arena.webp)

[All numbers](docs/measured.md), with how they were measured and where it does badly.

## What leaves the PC

While a session is on, each request to the model has a picture of the window in front, its text, the names of your other open windows, and sometimes a small picture of all your screens. **When the session is off, nothing is looked at or sent.**

The microphone is open only while the dot in the panel is red. Only sound with a voice in it goes to the speech server that you choose. That can run on your own PC.

While an order looks for something that can only be described, it sends pictures of its window to the fast model: at most two a second when it waits for a state, and up to about eight on the internet when it looks for a thing.

The panel and drawings are left out of the pictures. They are also missing from your own screenshots.

A model can make mistakes, and a page can try to trick it. Do not leave it alone with things that matter.

## Settings

Click the drop next to the clock. There you can change the thinker and its model, the keys, the fast clicks, the voice, and whether it starts with Windows.

Your choices are in `%LOCALAPPDATA%\Blood Rain\settings.txt`. Keys in it are locked with your Windows login, so another person or PC cannot read them. "Check for updates" asks GitHub for the newest version, and only when you press it.

You do not need the environment variables below. They win over the settings. Start Blood Rain again after you change one. Each start asks the thinker one small question, to check that it can use tools.

| Setting | Meaning |
| --- | --- |
| `BLOOD_RAIN_URL` | `claude`, `chatgpt`, or the address of any service with OpenAI-style chat completions, without `/chat/completions` |
| `BLOOD_RAIN_MODEL` | Model name. For `claude` it is `sonnet` if you leave it out, and for `chatgpt` `gpt-6-luna` |
| `BLOOD_RAIN_KEY` | Key, if the service needs one |
| `BLOOD_RAIN_EFFORT` | Reasoning effort, if the model has it |
| `BLOOD_RAIN_TIER` | Service tier, if the service has one. With OpenAI, `priority` answers faster and costs more |
| `BLOOD_RAIN_HEADER` | One extra header, if the service needs one. `{session}` becomes an id for the run |
| `BLOOD_RAIN_PICTURES` | `0` for a model that cannot see pictures |
| `BLOOD_RAIN_QUICK_URL` | Optional. Address of a fast decision model that picks clicks and looks at pictures for orders, without `/systemone`. `saccade` is the one in the download, which is also used if nothing is set and the card can run it. `none` turns it off |
| `BLOOD_RAIN_QUICK_MODEL` | Its model name, such as `jev-1.16.0` |
| `BLOOD_RAIN_QUICK_KEY` | Its key, if it needs one |
| `SACCADE_HOME` | Optional. Another folder for the model of Saccade. Normally it is `%LOCALAPPDATA%\saccade` |
| `BLOOD_RAIN_EARS_URL` | Optional. Address of a speech server. `https://` or `http://` for one with `/audio/transcriptions`, such as a local whisper.cpp. `wss://` for one that listens along, such as `wss://api.openai.com/v1/realtime?intent=transcription` |
| `BLOOD_RAIN_EARS_MODEL` | Its model name, such as `gpt-realtime-whisper` |
| `BLOOD_RAIN_EARS_KEY` | Its key, if it needs one |

## Known limits

- ChatGPT as the thinker is new. The sign-in and single questions were tested with a real plan, but not yet a whole session.
- It cannot work in windows that run as administrator.
- Speech was tested with sound files, not yet with a real microphone.
- Text in Hindi and other scripts of India is drawn wrong.
- Rules about words, such as "when", "stop" and "how many", know English only.
- For something that is still to come, say "when" and not "if". "If the upload fails, press Try again" may be done at once.
- An order that waits for a message can wait for the wrong word if you do not say what the message says.

## Contribute

- [It does not work, it did the wrong thing, or you have an idea](https://github.com/leviathofnoesia/blood-rain/issues/new/choose)
- [Ask a question](https://github.com/leviathofnoesia/blood-rain/discussions)
- [Report a security problem in private](SECURITY.md)

Reports from other PCs, other models and other apps help most. [CONTRIBUTING.md](CONTRIBUTING.md) says how to build it, test it and send a change, and [AGENTS.md](AGENTS.md) how it works inside. Every change is reviewed and merged by the owner.

Blood Rain is open source under the [MIT license](LICENSE). Saccade is a program of its own that comes with the download; its source is not public. The font of the film is Geist, under the [Open Font License](film/fonts/OFL.txt). It is not made by OpenAI and has no connection to it. Created in [T3 Code](https://t3.codes).
