<div align="center">

<img src="saccade.webp" alt="Saccade: a drop of blood with an eye that jumps from place to place" width="820">

**The fast eyes of Blood Rain. One picture and one question in, one answer out, in about 33 ms.**

[How it works](#how-it-works) · [How fast](#how-fast) · [What it needs](#what-it-needs) · [Use it in your own program](#use-it-in-your-own-program) · [Licence](#licence)

</div>

A saccade is the quick jump of the eye to a new spot. This engine does the same on your screen: Blood Rain asks "where is the red drop?", and Saccade gives the place. Then Blood Rain clicks.

You get it with [Blood Rain](../README.md#install). There is nothing to install or to start: Blood Rain does both, and closes it again.

## How it works

<img src="saccade-look.webp" alt="The whole screen goes in, the model reads it, and one place comes out" width="820">

Most tools run a model in an engine that is made for all models. Saccade is made for one: [d1-2B](https://huggingface.co/LiquidAI/d1-2B) of LiquidAI, which has 2 billion weights and answers questions instead of writing text.

- **The whole screen, each time.** No cut-outs, and no search by colour in place of the model.
- **It says how sure it is.** If it is not sure, Blood Rain does not click, but asks the thinker.
- **It stays on your PC.** Only programs on the same PC can reach it, and it sends no picture anywhere.
- **2.5 MB, and nothing else.** No Python, no CUDA kit. It needs only the driver of your card. Everything around the model is written in [Blood](https://blood-lang.org), also the programs that run on the card.

## How fast

<img src="saccade-race.webp" alt="A race: llama.cpp needs 105 ms, Saccade 33 ms" width="820">

The same model, the same pictures and the same card, an RTX 3070:

| A look at a picture | llama.cpp | Saccade |
| --- | --- | --- |
| 500,000 dots | 105 ms | **33 ms** |
| 200,000 dots | 55 ms | **18 ms** |

With it Blood Rain makes **1,286 clicks a minute** in the grid test, and looks at a new picture for each one. [All numbers](measured.md), also those where it does badly.

## What it needs

| | |
| --- | --- |
| Graphics card | NVIDIA RTX 30 or newer with 3 GB of free memory. Only tested on an RTX 3070 |
| Memory | up to 650 MB |
| Disk | 4 GB for the model, which the first start downloads and checks |
| Start | 8 to 18 seconds, until the model is on the card |

`saccade.exe check` says in a moment if your card can run it.

## Use it in your own program

Start `saccade.exe` from the download, and ask it on `http://127.0.0.1:8011/v1/systemone`:

```json
{"model": "d1", "state": null, "images": ["data:image/jpeg;base64,..."],
 "questions": {"place": {"type": "box", "instructions": "the search button"},
               "red": {"type": "noul", "instructions": "Is there a red circle?"}}}
```

```json
{"model": "d1", "answers": {
  "place": {"type": "box", "box": {"top": 0.116, "bottom": 0.196, "left": 0.729, "right": 0.855}, "found": 1.0, "confidence": 0.996},
  "red": {"type": "noul", "noul": 0.998}}}
```

| Type | Answer |
| --- | --- |
| `box` | Where a thing is, as parts of the picture from 0 to 1 |
| `noul` | How likely a statement is true |
| `choice` | One of a list |

Both sides of the picture must be multiples of 32. `saccade.exe 9000` takes another port.

## Licence

Saccade is free to use, at home and at work, and you may share unchanged copies. Its source is not public. The full text is in `LICENSE.txt` of the download. The model has a [licence of its own](https://huggingface.co/LiquidAI/d1-2B/blob/main/LICENSE).
