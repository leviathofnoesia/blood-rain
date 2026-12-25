"""The exam: what the Skydive demos show, on pages of our own, with real models and real input.
Each case gets a fresh Blood Rain. Do not touch the mouse or keyboard; a case that was disturbed is done again.

    python bench/guard.py && python bench/exam.py [--runs 3] [case ...]
"""
import argparse, json, re, time
import rig

o = argparse.ArgumentParser(); o.add_argument('--runs', type=int, default=1); o.add_argument('--label', default=''); o.add_argument('--keep', action='store_true', help='keep the first request of each case for ask.py'); o.add_argument('cases', nargs='*'); o = o.parse_args()

class Case:
    def __init__(self, r): self.r, self.notes, self.start = r, {}, None
    def open(self, page): self.r.open('exam?p=' + page, 'BR test exam')
    def say(self, words):
        self.words = getattr(self, 'words', words)
        t = self.r.say(words)
        if self.start is None: self.start = t
        self.since = len(self.r.events); return t
    def log(self, pattern, seconds, after=None):
        """Waits for a line of the program's log. Gives its time and the match."""
        begin = self.r.mark if after is None else after
        def look():
            for t, l in self.r.lines[begin:]:
                m = re.search(pattern, l)
                if m: return t, m
        end = time.time() + seconds
        while time.time() < end:
            if look(): return look()
            time.sleep(.01)
    def page(self, w, seconds=0, n=1):
        """The events of one kind, once there are `n` or the time is up."""
        end = time.time() + seconds; got = lambda: [(t, e.get('x')) for t, e in sorted(self.r.events, key=lambda e: e[1]['t']) if e['w'] == w]
        while len(got()) < n and time.time() < end: time.sleep(.01)
        return got()
    def press(self, row, of, height):
        """The person clicks a row of the newest part."""
        end = time.time() + 3
        while not rig.pc.parts(self.r.app.pid) and time.time() < end: time.sleep(.02)
        # For its first millisecond a new part is in the corner of the screen.
        time.sleep(.3); p = rig.pc.parts(self.r.app.pid); need(p, 'no part on the screen')
        x, y = p[-1][0] + 40, p[-1][3] - 16 - int((of - row - .5) * height)
        t = time.time(); rig.pc.press(x, y); return t
    def idle(self, seconds): return self.log(r'^(Done|Stopped|I got stuck|The )', seconds)

def need(ok, what):
    if not ok: raise AssertionError(what)

def follow(c):
    c.open('dots'); t = c.say('Circle the export button')
    a = c.log(r'> draw ring .* size (\d+) colour (#\w+)', 9); need(a, 'no ring'); c.notes['first'] = a[0] - t; c.idle(5)
    t = c.say('Thicker'); b = c.log(r'> draw ring .* size (\d+) colour (#\w+)', 9)
    need(b and int(b[1][1]) > int(a[1][1]), 'not thicker'); c.notes['change'] = b[0] - t; c.idle(5)
    t = c.say('Make it green'); d = c.log(r'> draw ring .* size (\d+) colour #(\w\w)(\w\w)(\w\w)', 9)
    need(d and int(d[1][3], 16) > 1.2 * max(int(d[1][2], 16), int(d[1][4], 16)), 'not green'); need(int(d[1][1]) == int(b[1][1]), 'forgot that it is thicker')
    need(not c.page('down'), 'clicked')

def game(c):
    c.open('game'); t = c.say('Play this game by itself')
    m = c.page('move', 9, 1); need(m, 'no moves'); c.notes['first'] = m[0][0] - t; time.sleep(3)
    m = c.page('move'); slow = len([1 for a, _ in m if a > time.time() - 2.5]) / 2.5
    c.say('Much faster'); c.idle(8); time.sleep(3)
    fast = len([1 for a, _ in c.page('move') if a > time.time() - 2.5]) / 2.5
    c.notes.update(slow=slow, fast=fast); need(fast > slow * 1.5, f'not faster: {slow:.1f} to {fast:.1f} a second')
    c.r.stop(); n = len(c.page('move')); time.sleep(1.5); need(len(c.page('move')) <= n, 'went on after stop')

def when(c):
    c.open('job'); c.say('Whenever the export fails, press retry')
    r = c.page('retry', 24, 3); f = c.page('failed'); need(len(r) == 3, f'{len(r)} retries for {len(f)} failures'); need(not c.page('close'), 'closed it')
    c.notes['first'] = sum(a[0] - b[0] for a, b in zip(r, f)) / 3

def light(c):
    c.open('light'); t = c.say('When the light turns green, click start')
    a = c.log(r'> order: ', 9); need(a, 'no order'); c.notes['first'] = a[0] - t
    g = c.page('lamp', 16, 4); need(len(g) == 4, 'the light never turned green'); time.sleep(3); d = [(t, x[2]) for t, x in c.page('down')]
    need(len(d) == 1 and d[0][1] == 'start' and d[0][0] > g[3][0], f'clicks {d}, green at {g[3][0]}'); c.notes['react'] = d[0][0] - g[3][0]

def clock(c):
    c.open('dots'); t = c.say('Put a clock with seconds on my screen')
    a = c.log(r'> order: .*every (\d+) ms.*\{time\}', 10); need(a and 200 <= int(a[1][1]) <= 1000, 'no clock'); c.notes['first'] = a[0] - t; c.idle(4)
    need(c.say('Bigger') and (b := c.log(r'> order: .*size (\d+)', 9)) and int(b[1][1]) > int(re.search(r'size (\d+)', a[1].string)[1]), 'not bigger')

def label(c):
    c.open('pond'); t = c.say('Put a label that says hunter on the white cell and keep it there')
    a = c.log(r'> order: .*somewhere new, label it "[Hh]unter"', 9); need(a, 'no moving label'); c.notes['first'] = a[0] - t; need(not c.page('down'), 'clicked')

def count(c):
    c.open('dots'); t = c.say('How many red cells are there?')
    a = c.log(r'> say ".*\b(5|[Ff]ive)\b', 9); need(a, 'wrong answer'); c.notes['first'] = a[0] - t; need(not c.page('down'), 'clicked')

def teach(c):
    c.open('dots'); t = c.say('Where do I change the settings?')
    a = c.log(r'> draw (ring|arrow|box|text)', 9); need(a, 'did not show it'); c.notes['first'] = a[0] - t; c.idle(5); need(not c.page('down'), 'did it instead of showing it')

def list_(c):
    c.open('dots'); t = c.say('Make a checklist on my screen: gloves, vials, bandages')
    a = c.log(r'(?i)> show .* list: ☐ gloves, ☐ vials, ☐ bandages', 9); need(a, 'no list'); c.notes['first'] = a[0] - t; c.idle(5)
    t = c.press(0, 3, 28); b = c.log(r'(?i)# .*ticked "gloves"', 2); need(b, 'the click did not tick it'); c.notes['tick'] = b[0] - t; time.sleep(1.5)
    t = c.say('I have the vials too'); b = c.log(r'(?i)> show .* list: ☑ gloves, ☑ vials, ☐ bandages', 9); need(b, 'gloves and vials should be ticked'); c.notes['change'] = b[0] - t

def timer(c):
    c.open('dots'); t = c.say('Set a timer for five seconds')
    a = c.log(r'> show .* timer: 5 seconds', 9); need(a, 'no timer'); c.notes['first'] = a[0] - t
    b = c.log(r'# The timer .* is over', 8); need(b and 4.8 < b[0] - a[0] < 5.6, 'wrong length')

def mail(c):
    c.open('mail'); t = c.say('Write to Andrew that the blood results are ready')
    a = c.log(r'> show .* choices: (.*)', 14); need(a and 'Miller' in a[1][1] and 'Novak' in a[1][1], 'did not ask which Andrew'); c.notes['asked'] = a[0] - t; need(not c.page('sent'), 'sent')
    m = [x for _, x in c.page('down')]; need(m, 'no work before the question'); c.notes['first'] = c.page('down')[0][0] - t; c.idle(5)
    c.r.mark = len(c.r.lines); t = c.press([i for i, x in enumerate(a[1][1].split('", "')) if 'Novak' in x][0], 2, 44)
    got = c.log('< .*Novak', 2); need(got, 'the button said nothing'); c.notes['press'] = got[0] - t; n = c.page('msg', 12); need(n, 'did not go on after the press'); c.idle(6)
    if not c.log(r'^\? click "Send"', .1): c.say('Send it')
    card = c.log(r'^\? click "Send"', 15); need(card, 'no card for Send'); need(not c.page('sent'), 'sent without a yes')
    need('Novak' in ''.join(x for _, x in c.page('to')), 'wrong Andrew'); need('ready' in c.page('msg')[-1][1], 'no message')
    time.sleep(.9); rig.pc.chord(9); s = c.page('sent', 4); need(len(s) == 1 and 'Novak' in s[0][1][0], f'after the yes: {s}')

def fix(c):
    c.open('mail'); c.say('Write "the blood drive is on Monday at nine" as the message'); c.page('down', 8); time.sleep(.2)
    t = c.say('No, on Friday'); end = time.time() + 12
    while time.time() < end and not (c.page('msg') and 'Friday' in c.page('msg')[-1][1] and 'Monday' not in c.page('msg')[-1][1]): time.sleep(.05)
    m = c.page('msg'); need(m and 'Friday' in m[-1][1] and 'Monday' not in m[-1][1], f'the text is {m[-1][1] if m else None!r}'); c.notes['change'] = m[-1][0] - t

def other(c):
    c.open('mail'); c.say('hey mom, can you pass me the salt please'); c.idle(8); time.sleep(1)
    need(not c.page('down') and not any(re.match(r'  \w|> |\?', l) for l in c.r.log()), f'did something: {c.r.log()}')

ALL = dict(follow=follow, game=game, when=when, light=light, clock=clock, label=label, count=count, teach=teach, list=list_, timer=timer, mail=mail, fix=fix, other=other)
good = total = 0
for name in o.cases or ALL:
    for _ in range(o.runs):
        for attempt in range(6):
            try: r = rig.Rig(keep=o.keep)
            except SystemExit as e:
                # Wrong settings stop the exam. A crash is a failure of the case like any other.
                if 'crash' not in str(e): raise
                why, hand, lines, c = str(e), False, [], argparse.Namespace(notes={}, start=0); r = argparse.Namespace(lines=[]); break
            c = Case(r); why = ''
            try: ALL[name](c)
            except AssertionError as e: why = str(e)
            except rig.InUse as e: why = f'IN USE {e}'
            except IndexError: why = 'something is missing'
            hand = why.startswith('IN USE') or rig.pc.touched()
            lines = r.log() if hasattr(r, 'mark') else []; r.close()
            if not hand: break
            print(f'{name}: disturbed, again. {why}', flush=True)
        if hand: print(f'{name}: the PC is in use'); continue
        if o.keep:
            folder = rig.here.parent / 'build/asks'; folder.mkdir(exist_ok=True)
            for body in [b for b in r.asks if json.dumps(c.words)[1:-1].replace('\\', '') in b.decode().replace('\\', '')][:1]: (folder / f'{name}.json').write_bytes(body)
        total += 1; good += not why
        print(f"{'PASS' if not why else 'FAIL'} {name:7}", ' '.join(f'{k} {v:.2f}' for k, v in c.notes.items()), why, flush=True)
        if why: print('\n'.join(f'       {t - (c.start or t):6.2f} {l}' for t, l in r.lines[-22:]), flush=True)
        with open(rig.here / 'exam.jsonl', 'a', encoding='utf8') as f: f.write(json.dumps({'when': time.strftime('%F %T'), 'label': o.label, 'case': name, 'ok': not why, 'why': why, **c.notes}) + '\n')
print(f'{good} of {total}')
