"""The arena: the grid test turns into a 3D game with traps, and Blood Rain plays on by the same sentence.

    python bench/guard.py eyes && python bench/arena.py [seconds for each wave] [from=4]

Only drops of blood count. A click on a trap, on a turncoat that is not blood right now, or a drop that is left alone
for too long costs 1 of 10 health. `arena.js` has the rules. A model looks at a new picture for every click.
"""
import json, sys, time
import rig

SAY = 'Keep clicking the drop of blood as fast as you can'
wave = next((int(a) for a in sys.argv[1:] if a.isdigit()), 7)
first = next((int(a[5:]) for a in sys.argv[1:] if a.startswith('from=')), 1)
r = rig.Rig(exe='eyes.exe', size='1920,1032', corner='0,0')
try:
    r.open(f'arena?s=6&w={wave}&from={first}', 'BR test arena')
    rig.pc.user.SetCursorPos(1500, 850)
    t = r.say(SAY)
    r.until(lambda: any(e['w'] == 'arena' for _, e in r.events), 6 * wave + 40)
    r.stop()
    out = next((e for _, e in r.events if e['w'] == 'arena'), None)
    if '-v' in sys.argv: (rig.here.parent / 'build/arena.txt').write_text(json.dumps(r.lines[r.mark:]))
    print('\n'.join(f'{a - t:7.3f} {l}' for a, l in [x for x in r.lines[r.mark:] if x[1][0] != '@'][:20]))
    if rig.pc.touched(): print('Disturbed: somebody used the mouse or keyboard.')
    elif not out: print('No result.', [e for _, e in r.events][-3:])
    else:
        for w in out.pop('waves'): print(f"{w['hits']:4} hits, {w['damage']} damage   {w['title']}")
        off = out.pop('off')
        if '-v' in sys.argv: print('beside: when, how far from the drop, how old it was', off)
        print('damage', [(d['why'], round(d['t'], 1)) for d in out.pop('damage')])
        print(json.dumps({k: round(v, 1) if isinstance(v, float) else v for k, v in out.items()}))
        with open(rig.here / 'arena.jsonl', 'a') as f: f.write(json.dumps({'when': time.strftime('%F %T'), **out}) + '\n')
finally: r.close()
