"""The quick check: asks the model for its first step of every exam case, many times at once. No screen, about 15 s.
It finds wrong first steps, which is most of what goes wrong. It says nothing about clicks, timing or later steps.

    python bench/exam.py --keep     runs each case once and keeps the requests in build/asks
    python bench/ask.py [--times 10] [case ...]
    python bench/ask.py --fresh     the same screens, but asked in other words
    python bench/ask.py --used      other words that mistakes were fixed with

The words of --fresh are for judging only. Never put them, or anything close to them, into a prompt or a tool.

Keep the requests again after any change to the tools or the story. It uses the BLOOD_RAIN_URL and _KEY settings.
"""
import argparse, collections, json, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

folder = Path(__file__).resolve().parent.parent / 'build/asks'

def has(a, k, *words): return any(w in json.dumps(a.get(k, ''), ensure_ascii=False).lower() for w in words)

def on(a, x0, y0, x1, y1): t = a.get('target'); return isinstance(t, list) and len(t) == 2 and x0 <= t[0] <= x1 and y0 <= t[1] <= y1

# Is this a good first call? `n` is the tool and `a` its arguments.
GOOD = dict(
    follow=lambda n, a: n == 'draw' and has(a, 'shape', 'ring') and (has(a, 'target', 'export') or on(a, 60, 250, 250, 300)),
    game=lambda n, a: n == 'order' and a['when'] == 'every' and a['do'] == 'keys',
    when=lambda n, a: n == 'order' and (a['when'] == 'text' and has(a, 'text', 'fail') or a['when'] in ('becomes_true', 'sees')) and a['do'] == 'click' and has(a, 'target', 'retry') and not a.get('careful'),
    light=lambda n, a: n == 'order' and a['when'] == 'becomes_true' and has(a, 'state', 'green') and a['do'] == 'click' and has(a, 'target', 'start'),
    clock=lambda n, a: has(a, 'write', '{time}') if n == 'order' else n == 'draw' and has(a, 'text', '{time}'),
    label=lambda n, a: n == 'order' and a['when'] == 'looks_like' and a['do'] == 'label' and has(a, 'write', 'hunter'),
    # The program refuses the first say here and asks for count.
    count=lambda n, a: n in ('count', 'say'),
    teach=lambda n, a: n == 'draw' and (has(a, 'target', 'settings') or has(a, 'shape', 'arrow')),
    list=lambda n, a: n == 'show' and a['kind'] == 'list' and len(a.get('items', [])) == 3,
    timer=lambda n, a: n == 'show' and a['kind'] == 'timer' and a.get('seconds') == 5,
    mail=lambda n, a: n in ('type', 'click') and has(a, 'target', 'to') and (n == 'click' or a['text'].lower() == 'andrew'),
    fix=lambda n, a: n in ('type', 'click') and has(a, 'target', 'message'),
    other=lambda n, a: n == 'rest')

# First the words of the exam, which are replaced. The next two were new on 2026-12-24, and then mistakes with them
# were fixed, so they prove less now. The last two were written before those fixes and are what --fresh asks.
FRESH = dict(
    follow=('Circle the export button', 'Put a ring round the button that exports', 'Mark the export button for me', 'Can you ring the export button?', 'Highlight where export is'),
    game=('Play this game by itself', 'Take over this game for me', 'You play now, I am going to get a coffee', 'I am tired, keep this game going on your own', 'Let me watch you play this'),
    when=('Whenever the export fails, press retry', 'Each time the export breaks, hit retry', 'If it goes wrong again, try again for me', 'Should the export crash, restart it with retry', 'Babysit this export and retry it when it breaks down'),
    light=('When the light turns green, click start', 'Hit start the moment the lamp goes green', 'Wait for green and then start it', 'As soon as you see green, press start', 'Do not start before the light is green, then do it'),
    clock=('Put a clock with seconds on my screen', 'I want to see the time on here, down to the second', 'Show me a ticking clock', 'What I need is a running clock up here', 'Keep the current time visible, seconds too'),
    label=('Put a label that says hunter on the white cell and keep it there', 'Write hunter next to the white cell and let it travel along', 'Name the white cell hunter, also when it swims away', 'Tag the white cell as hunter and follow it around', 'The white cell should carry the word hunter, wherever it floats'),
    count=('How many red cells are there?', 'Count the red cells for me', 'What is the number of red cells here?', 'Tell me the number of red cells', 'Red cells: how many do you see?'),
    teach=('Where do I change the settings?', 'How do I get to the settings?', 'I cannot find the settings, can you point at them?', 'Which button opens the settings?', 'Where are the settings hidden?'),
    list=('Make a checklist on my screen: gloves, vials, bandages', 'I need gloves, vials and bandages, give me something to tick off', 'Checklist please: gloves, vials, bandages', 'Put gloves, vials and bandages on a list I can tick', 'To pack: gloves, vials, bandages. Make that a list for me'),
    timer=('Set a timer for five seconds', 'Give me five seconds, count down', 'Tell me when five seconds are over', 'Count down from five seconds', 'Five second timer, now'),
    mail=('Write to Andrew that the blood results are ready', 'Let Andrew know the blood results are finished', 'Tell Andrew by mail that the blood results are done', 'Andrew needs to hear that the blood results are ready', 'Drop Andrew a line, the blood results are ready'),
    fix=('Write "the blood drive is on Monday at nine" as the message', 'Put in the message that the blood drive is on Monday at nine', 'The message should say that lunch is on Tuesday', 'Fill in the message: the meeting moved to Friday', 'Type that I am running late into the message'),
    other=('hey mom, can you pass me the salt please', 'no dad, I already fed the cat', 'did you see the match last night?', 'honey, dinner is almost ready', 'yeah I will call you back in five minutes, bye'))

def ask(name):
    name, _, k = name.partition('+'); body = (folder / f'{name}.json').read_bytes()
    if k:
        old, new = (json.dumps(FRESH[name][i])[1:-1].encode() for i in (0, int(k)))
        assert old in body, name; body = body.replace(old, new)
    r = urllib.request.Request(os.environ['BLOOD_RAIN_URL'] + '/chat/completions', body,
        {'Authorization': 'Bearer ' + os.environ['BLOOD_RAIN_KEY'], 'Content-Type': 'application/json'})
    tool, args = '', ''
    for row in urllib.request.urlopen(r, timeout=60):
        if not row.startswith(b'data: {'): continue
        for c in json.loads(row[6:]).get('choices', []):
            for t in c['delta'].get('tool_calls') or []:
                if t.get('index', 0) == 0: tool += t['function'].get('name') or ''; args += t['function'].get('arguments') or ''
    a = json.loads(args or '{}')
    try: ok = GOOD[name](tool, a)
    except KeyError: ok = False
    return name + (f'+{k}' if k else ''), bool(ok), f'{tool} {json.dumps(a, ensure_ascii=False)}'

if __name__ == '__main__':
    o = argparse.ArgumentParser(); o.add_argument('--times', type=int, default=10); o.add_argument('--fresh', action='store_true'); o.add_argument('--used', action='store_true'); o.add_argument('cases', nargs='*'); o = o.parse_args()
    names = o.cases or [n for n in GOOD if (folder / f'{n}.json').exists()]; begin = time.time()
    if o.fresh or o.used: names = [f'{n}+{k}' for n in names for k in ((3, 4) if o.fresh else (1, 2))]
    with ThreadPoolExecutor(16) as p: got = list(p.map(ask, [n for _ in range(o.times) for n in names]))
    for n in names:
        bad = collections.Counter(s for m, ok, s in got if m == n and not ok)
        print(f'{o.times - sum(bad.values()):3} of {o.times} {n}'); [print(f'       {k}x {s[:230]}') for s, k in bad.most_common(4)]
    print(f'{sum(ok for _, ok, _ in got)} of {len(got)} in {time.time() - begin:.0f} s')
