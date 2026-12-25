# Measured

On one Windows 11 PC (Ryzen 5 5600X with 6 cores, 16 GB, RTX 3070 with 8 GB), on test pages made for this, with `gpt-6-luna` as the model and `gpt-realtime-whisper` for speech. The fast model was `jev-1.16.0`, or d1-2B on the PC itself in Saccade, our own engine. It is in the download. The two never work together.

## The grid test

This is OpenAI's test: a thing jumps to another of 256 cells each time it is clicked, for one minute. On our page it is a small drop of blood on a dark grid. For every drop the fast model gets a new picture and says where to click. The numbers for Skydive are the ones OpenAI published, on its own page and hardware.

| | Clicks a minute | Time for each |
| --- | --- | --- |
| Blood Rain with d1-2B on the PC, lower of 2 runs | 1,286 | 45 ms |
| Blood Rain with Jev, median of 3 runs | 339 | 174 ms |
| Skydive, Fastest | 322 | 178 ms |
| Skydive, Default | 210 | 277 ms |
| Computer use before Skydive | 12 | 4,456 ms |

With d1-2B the two runs gave 1,286 and 1,321, without a miss. The model gets the whole window each time, never a part of it. An older version of the page had a blue square on white, as OpenAI's has. There three runs gave 1,403, 1,411 and 1,429. When other programs use the PC it gets slower.

Most of that comes from Saccade. The same model in llama.cpp, on the same pictures and through the same code:

| A look at a picture | llama.cpp | Saccade |
| --- | --- | --- |
| First look, 500,000 dots | 105 ms | 35 ms |
| A small look, 200,000 dots | 55 ms | 18 ms |

Until the first look, Saccade has to load its model. That took 8 to 18 seconds; the first of three starts was the slowest.

Once a thing was found, the next looks for it use 300,000 dots and take 21 ms, because with 200,000 the model was sure and wrong too often. A look that is not sure falls back to a full one.

For this test the local search by colour is taken out of the build. The normal program may use it for things that colour and size are enough to know. Then no model looks at each square, and it makes about 4,150 clicks a minute. That is a different thing, so it is not in the table.

## The arena

The grid test is too easy now, so it goes on. When its clock hits 0, the drop turns into a 3D drop with an eye, and the grid becomes a floor. Six waves follow. Only red drops count. There are drops in other colours, red things with another shape, drops that change their colour back and forth, and things that run away. A wrong click costs one of 10 health.

The person says one sentence before the grid test, and nothing after it. The game has no help for Blood Rain: it only sees the picture, and it learns from clicks that did nothing.

With d1-2B on the PC, in 27 to 30 seconds of play, it hits 117 to 213 drops and ends with 1 to 8 health. The run in the film has 132 hits and 5 health. Early versions died before the end. The game was not made easier after that: only Blood Rain changed.

## Real screens

A grid is easy. The public [ScreenSpot](https://huggingface.co/datasets/bevaya/ScreenSpot) test has pictures of real programs, and short instructions that other people wrote. On 120 of them that nothing was tuned on, the fast model alone:

| | Jev | d1-2B on the PC |
| --- | --- | --- |
| The thing is there: found the right thing | 90 | 76 |
| Took a wrong thing | 5 | 11 |
| Not sure, so the thinker looks | 17 | 24 |
| Found nothing | 8 | 9 |
| Words from another screen: took something | 12 | 11 |

Most of the 12 and of the 11 are words that fit this screen too, such as "search in the website". A search takes about 0.25 s with Jev and 0.04 to 0.08 s with `d1-2B`. When the fast model is not sure it never clicks, but asks the thinker once.

`d1-2B` replaces two older local models: joey-1 found 49 of the 120 with 4 wrong, and Holo found 67 with 13 wrong. Sending, buying and deleting still need a yes with every model.

The 25 that Jev was not sure about or did not find were also given to `gpt-6-luna`, with a short question outside the app. It was right 22 times and wrong 3 times.

## Picking a button by name

It is one model for everything: it finds things on whole pictures, judges if something is true on the screen, and picks buttons by name. Picking a button by name on 28 test screens, it got 13 right, 1 wrong, and left 14 to the thinker (with 0 clicks on 14 screens with nothing to click), where Jev knew 21 of 25.

## Reading the screen

Windows has a reader for texts on pictures. Blood Rain has its own, written in Blood, with a small network that learned from 4,300 made-up pages. Both read 24 other made-up pages with 5,916 words, many of them odd ones such as `y4LZw` or `€53,07%`:

| | Blood Rain | Windows |
| --- | --- | --- |
| Words with every sign right | 85.0% | 72.5% |
| The same for plain words | 90.2% | 84.6% |
| Time for a page | 20 ms | 204 ms |

On 40 real screens it took 12 ms, Windows 68 ms. 91% of the words that Windows read there, it read the same way. Names on maps are its weak spot.

## The exam

13 tasks with real models and real input. A page of our own judges the result. With Jev all 13 passed. With d1-2B too, in the last whole run. Earlier runs passed 12. One missed the message to the right Andrew, which two rules in the session now prevent. The others missed a tick on the checklist, and that was a mistake of the test: it clicked a new part in the first millisecond, before the part had moved to its place.

On 120 test pictures for `becomes_true` it scored 0.935 AUC with no false yes (49 of 60 yes right, 51 of 60 no right; its weak spot is full progress bars).

An exam says little if its sentences are known. So the same tasks are also asked in 26 other wordings that stand in no instruction. Two runs got the right first step 121 and 111 times of 130. The model does not answer the same each day. Most mistakes are "when it breaks, do this" in unusual words.

| Task, with d1-2B on the PC | Time |
| --- | --- |
| "Circle the export button" | 0.9 to 1.0 s |
| "Thicker" | 0.7 to 0.8 s |
| "How many red dots are there?" | 0.8 s |
| "Put a label that says duck on the orange square" | 0.9 to 1.0 s |
| "Play this game by itself" until the first move | 0.8 to 0.9 s |
| Light turns green, until Start is clicked | 0.14 to 0.16 s |
| "failed" appears, until Retry is clicked | 0.1 s |

Of the time until a first step, about 0.05 s is Blood Rain. The rest is the model on the internet. `BLOOD_RAIN_TIER=priority` took 8 to 17% off it with OpenAI.

- Speech: 12 of 12 made-up sentences written down word for word, 0.6 to 1.2 s after the voice stops. With a server that listens along, thinking starts about 0.3 s before that. They came from sound files with computer voices, not from a microphone.
- Taking over the mouse or pressing a key stops it within 6 ms.
- A model test plays a random world around the session: 2,000 runs and 160,000 steps without a broken rule. Of 24 mistakes planted on purpose it finds 23. The other one takes away a check that a second check repeats.

## The film

The recordings show the real program on our own pages, at real speed. Blood then draws every dot around the recordings and makes every sound. FFmpeg only unpacks the recordings and packs the film.
