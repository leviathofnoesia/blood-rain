<div align="center">

<img src="docs/hero.png" alt="Blood Rain: a drop of blood with an eye" width="820">

**Our own open-source take on OpenAI's Skydive: an app for Windows that uses your computer for you.**<br>
Say or type what you want, and keep talking. It sees your screen, and it clicks, types and draws on it.

[What it is](#what-it-is) · [Install](#install) · [What it needs](#what-it-needs) · [Use](#use) · [Privacy](#what-leaves-the-pc) · [Settings](#settings) · [Contribute](#contribute)

</div>

![Circle the export button, then thicker, then make it green](docs/talk.webp)

## What it is

**An app, not a library.** You download it, start it and press Ctrl+Shift+Space. There is nothing to program. It does what Skydive does, but you choose the model.

The download has two programs, and they are easy to mix up:

| | Blood Rain | Saccade |
| --- | --- | --- |
| What is it? | The app that you talk to | [An engine](https://github.com/leviathofnoesia/saccade) that runs one small AI model on your graphics card |
| What does it do? | Listens, plans, clicks, types, draws, and asks before anything risky | Gets one picture and one question, such as "where is the red button?", and answers in about 33 ms |
| Does it click? | Yes | No. It only answers |
| Do you need it? | Yes | No. It is for people with an NVIDIA card. Others can use a fast model on the internet, or none |

In short: **Blood Rain is the one that works, and Saccade is a pair of fast eyes for it.** You never talk to Saccade. Blood Rain starts it and closes it again.

- **One session that never ends.** "Thicker", "in red" or "much faster" change what it just did.
- **Any model.** It works with every service that has OpenAI-style tool calls, on the internet or on your PC.
- **It can wait and repeat.** "When the light turns green, click start" becomes an order. Your computer then runs it on each new picture of the screen.
- **You stay in charge.** Move the mouse and it stops within 6 ms. It asks each time before it sends, buys, deletes or publishes.
- **Small.** Both programs together are 6 MB, need only Windows, and are written in [Blood](https://blood-lang.org).

It answers with text and drawings on the screen. It never speaks.

[Watch the film](https://github.com/leviathofnoesia/blood-rain/releases/latest/download/blood-rain.mp4) (2:38). Every recording in it has its real speed.

## Install

1. Download `blood-rain.zip` from the [latest release](https://github.com/leviathofnoesia/blood-rain/releases/latest) and unpack it.
2. Choose a model that supports tool calls and pictures. In PowerShell, with OpenAI as the example:

   ```powershell
   setx BLOOD_RAIN_URL "https://api.openai.com/v1"
   setx BLOOD_RAIN_MODEL "gpt-6-luna"
   setx BLOOD_RAIN_KEY "your key"
   ```

   This needs a key for the API. A subscription, such as Claude Pro or ChatGPT Plus, does not work here. Windows keeps these settings as plain text in your account.
3. Start `blood-rain.exe`. It waits in the background.
4. Press **Ctrl+Shift+Space** and type what you want.

With an NVIDIA RTX 30 card or newer, also turn on [the fast model on your own card](#on-your-own-card-with-saccade).

The programs are not signed, so Windows may ask before it runs the first time. If Windows says that `VCRUNTIME140.dll` is missing, install Microsoft's [Visual C++ runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe).

## What it needs

The models do the heavy work, on the internet. A normal PC is enough.

| | |
| --- | --- |
| Windows | 10 version 2004 or newer, or 11 |
| Processor | Intel or AMD with AVX2, from about 2013 |
| Memory | about 155 MB while it waits |
| Graphics card | any with Direct3D 11 |
| Disk | 6 MB |
| Internet | always, except for models on your own PC |

It works with two models:

- **The thinker** understands you and plans. You always need one. It can also run on your PC, in any server with OpenAI-style tool calls. We did not test that, and such a model needs a lot of memory of its own.
- **The fast model** finds things and clicks them. It is optional. Without it Blood Rain is slower, and it cannot wait for things that need a description, such as a light that turns green. You choose one of two ways:

### On your own card, with Saccade

```powershell
setx BLOOD_RAIN_QUICK_URL "saccade"
```

Start Blood Rain again. The first time, a window shows how it downloads the model [d1-2B](https://huggingface.co/LiquidAI/d1-2B) of LiquidAI, about 4 GB. That model has a [licence of its own](https://huggingface.co/LiquidAI/d1-2B/blob/main/LICENSE). After that each start takes 10 to 20 seconds, until the model is in the graphics card. The window closes when it is ready.

You need an NVIDIA RTX 30 card or newer with 3 GB of free graphics memory, up to 650 MB more memory, and 4 GB on the disk. We only tested an RTX 3070 with 8 GB.

No picture for a click or an order then leaves the PC. Only the thinker still gets pictures.

### On the internet, with Jev

[Jev](https://typesafe.ai) works on any PC. It is slower and costs a little.

```powershell
setx BLOOD_RAIN_QUICK_URL "https://api.typesafe.ai/v1"
setx BLOOD_RAIN_QUICK_MODEL "jev-1.16.0"
setx BLOOD_RAIN_QUICK_KEY "your key"
```

## Use

| Press | What happens |
| --- | --- |
| Ctrl+Shift+Space | Starts a session. With a speech server it listens at once, and a second press opens the box. Without one the box opens. Type and press Enter |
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

All settings are environment variables. Start Blood Rain again after you change one. At each start it makes one small paid call, to check that the model can use tools.

| Setting | Meaning |
| --- | --- |
| `BLOOD_RAIN_URL` | Address of any service with OpenAI-style chat completions, without `/chat/completions` |
| `BLOOD_RAIN_MODEL` | Model name |
| `BLOOD_RAIN_KEY` | Key, if the service needs one |
| `BLOOD_RAIN_EFFORT` | Reasoning effort, if the model has it |
| `BLOOD_RAIN_TIER` | Service tier, if the service has one. With OpenAI, `priority` answers faster and costs more |
| `BLOOD_RAIN_HEADER` | One extra header, if the service needs one. `{session}` becomes an id for the run |
| `BLOOD_RAIN_PICTURES` | `0` for a model that cannot see pictures |
| `BLOOD_RAIN_QUICK_URL` | Optional. Address of a fast decision model that picks clicks and looks at pictures for orders, without `/systemone`. `saccade` starts the one in the download, and then the next two are not needed |
| `BLOOD_RAIN_QUICK_MODEL` | Its model name, such as `jev-1.16.0` |
| `BLOOD_RAIN_QUICK_KEY` | Its key, if it needs one |
| `SACCADE_HOME` | Optional. Another folder for the model of Saccade. Normally it is `%LOCALAPPDATA%\saccade` |
| `BLOOD_RAIN_EARS_URL` | Optional. Address of a speech server. `https://` or `http://` for one with `/audio/transcriptions`, such as a local whisper.cpp. `wss://` for one that listens along, such as `wss://api.openai.com/v1/realtime?intent=transcription` |
| `BLOOD_RAIN_EARS_MODEL` | Its model name, such as `gpt-realtime-whisper` |
| `BLOOD_RAIN_EARS_KEY` | Its key, if it needs one |

## Known limits

- It cannot work in windows that run as administrator.
- Speech was tested with sound files, not yet with a real microphone.
- Text in Hindi and other scripts of India is drawn wrong.
- Rules about words, such as "when", "stop" and "how many", know English only.
- An order that waits for a message can wait for the wrong word if you do not say what the message says.

## Contribute

- [It does not work, it did the wrong thing, or you have an idea](https://github.com/leviathofnoesia/blood-rain/issues/new/choose)
- [Ask a question](https://github.com/leviathofnoesia/blood-rain/discussions)
- [Report a security problem in private](SECURITY.md)

Reports from other PCs, other models and other apps help most. [CONTRIBUTING.md](CONTRIBUTING.md) says how to build it, test it and send a change, and [AGENTS.md](AGENTS.md) how it works inside. Every change is reviewed and merged by the owner.

Blood Rain and [Saccade](https://github.com/leviathofnoesia/saccade) are open source under the [MIT license](LICENSE). The font of the film is Geist, under the [Open Font License](film/fonts/OFL.txt). It is not made by OpenAI and has no connection to it. Created in [T3 Code](https://t3.codes).
