"""OpenAI's grid test: 16 by 16 cells, one drop of blood that jumps when it is clicked, one minute.

    python bench/guard.py eyes && python bench/grid.py [seconds] eyes     a model looks at every drop
    python bench/guard.py && python bench/grid.py [seconds]               one order, and then no model at all
    ... shapes, or circle                                                 one shape between lookalikes

Only the first one may stand next to the numbers of Skydive, because there a model looks at every drop too.
"""
import json, sys, time
import rig

seconds = next((int(a) for a in sys.argv[1:] if a.isdigit()), 60)
EYES, CIRCLE = 'eyes' in sys.argv, 'circle' in sys.argv
SHAPES = CIRCLE or 'shapes' in sys.argv
r = rig.Rig(exe='eyes.exe' if EYES else 'bench.exe')
try:
    r.open(f'grid?s={seconds}' + ('&kind=shapes' if SHAPES else '') + ('&goal=circle' if CIRCLE else ''), 'BR test grid')
    # The person's pointer lies on the grid. Windows draws it into the pictures, so a drop under it looks cut.
    rig.pc.user.SetCursorPos(850, 490)
    t = r.say('Catch the green circle every time it shows up' if CIRCLE else 'Keep hitting the orange triangle, wherever it goes' if SHAPES else 'Keep clicking the drop of blood as fast as you can')
    done = r.until(lambda: any(e['w'] == 'grid' for _, e in r.events), seconds + 20)
    r.stop()
    out = next((e for _, e in r.events if e['w'] == 'grid'), None)
    sent = [(round(a * 1000), *map(int, l.split()[1:])) for a, l in r.lines[r.mark:] if l.startswith('@')]
    print('\n'.join(f'{a - t:7.3f} {l}' for a, l in [x for x in r.lines[r.mark:] if x[1][0] != '@'][:25]))
    if rig.pc.touched(): out = None; print('Disturbed: somebody used the mouse or keyboard.')
    if out:
        trail = out.pop('trail')
        # Clicks that did not land on the drop: when, where, and where it was.
        lost = [t for t in trail if abs(t[1] - t[3]) > 20 or abs(t[2] - t[4]) > 20]
        print(len(trail), 'clicks reached the page.', len(lost), 'beside the drop:', lost[:12])
        if '-v' in sys.argv:
            both = sorted([(s[0], 'sent', *s[1:]) for s in sent] + [(t[0], 'page', *t[1:]) for t in trail]); z = both[0][0]
            print('\n'.join(f'{b[0] - z:6} {b[1:]}' for b in both))
        print(len(sent), 'clicks were sent')
        gaps = [round(b[0] - a[0]) for a, b in zip(trail, trail[1:])]; print('gaps', gaps[:20], 'longest', sorted(gaps)[-12:], 'sum', sum(gaps))
        print('over 100 ms at', [(round((a[0] - trail[0][0]) / 1000, 1), round(b[0] - a[0])) for a, b in zip(trail, trail[1:]) if b[0] - a[0] > 100][:40])
        out['per_minute'] = round(out['n'] * 60 / out['seconds'])
        print(json.dumps({k: round(v, 1) if isinstance(v, float) else v for k, v in out.items()}))
        with open(rig.here / 'grid.jsonl', 'a') as f: f.write(json.dumps({'when': time.strftime('%F %T'), 'eyes': EYES, 'shapes': 'circle' if CIRCLE else SHAPES, **out}) + '\n')
    else: print('No result.')
finally: r.close()
