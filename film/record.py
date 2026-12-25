"""Records the scenes of the film: real models, real input, on the bench pages. Nobody may touch the PC.

    python bench/guard.py show && python film/record.py [scene ...]        for the grid: guard.py show eyes

Each scene gives build/film/<scene>.mp4 and <scene>.json with what happened and when, in seconds of the video.
"""
import json, re, subprocess, sys, time
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'bench'))
import rig
out = root / 'build/film'; out.mkdir(parents=True, exist_ok=True)
W, H = 1920, 1032

class Scene:
    """Types what the person says and notes the time of everything."""
    now = None
    def __init__(self, name, page, title):
        self.name, self.marks = name, []
        self.r = rig.Rig('show.exe', size=f'{W},{H}', corner='0,0'); self.r.open(page, title)
        rig.pc.user.SetCursorPos(1500, 800)
        self.movie = subprocess.Popen(['ffmpeg', '-v', 'info', '-y', '-filter_complex', f'ddagrab=framerate=60:video_size={W}x{H}:draw_mouse=1,setpts=(RTCTIME-RTCSTART)/(TB*1000000)', '-fps_mode', 'cfr', '-r', '60',
            '-c:v', 'h264_nvenc', '-preset', 'p1', '-rc', 'constqp', '-qp', '14', str(out / f'{name}.mp4')], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        Scene.now = self
        time.sleep(1.5)
    def mark(self, what, at=None): self.marks.append([what, at or time.time()])
    def say(self, words):
        self.mark('open'); self.mark(f'say {words}', self.r.say(words)); self.since = len(self.r.events)
    def wait(self, pattern, seconds=12):
        end = time.time() + seconds
        while time.time() < end:
            for t, l in self.r.lines[self.r.mark:]:
                if re.search(pattern, l): self.mark(f'log {l}', t); return t
            time.sleep(.01)
        raise SystemExit(f'{self.name}: no {pattern} in {self.r.log()}')
    def end(self):
        events = [[t, e['w'], e.get('x')] for t, e in self.r.events]
        self.movie.communicate(b'q', timeout=30); self.r.close()
        bad = rig.pc.touched()
        (out / f'{self.name}.json').write_text(json.dumps({'marks': self.marks, 'events': events, 'log': self.r.lines}, ensure_ascii=False), 'utf8')
        print(self.name, 'DISTURBED' if bad else 'ok', [m[0][:60] for m in self.marks], flush=True)

def grid():
    s = Scene('grid', 'grid?s=12', 'BR test grid'); s.say('Keep clicking the drop of blood as fast as you can')
    s.r.until(lambda: any(e['w'] == 'grid' for _, e in s.r.events), 25); time.sleep(1); s.end()

def arena():
    s = Scene('arena', 'arena?s=6&w=4.5', 'BR test arena'); s.say('Keep clicking the drop of blood as fast as you can')
    s.r.until(lambda: any(e['w'] == 'arena' for _, e in s.r.events), 60); o = next(e for _, e in s.r.events if e['w'] == 'arena'); time.sleep(3); s.end()
    print({k: o[k] for k in ('hits', 'health', 'avg', 'test', 'seconds')}, [(w['hits'], w['damage']) for w in o['waves']])

def cell():
    s = Scene('cell', 'exam?p=pond&z=1.5', 'BR test exam'); s.say('Put a label that says hunter on the white cell and keep it there')
    s.wait(r'> order: .*label'); time.sleep(6); s.end()

def ring():
    s = Scene('ring', 'exam?p=dots&z=1.5', 'BR test exam'); s.say('Circle the export button'); s.wait('> draw ring'); time.sleep(1.2)
    s.say('Thicker'); s.wait('> draw ring'); time.sleep(1.2); s.say('Make it green'); s.wait('> draw ring'); time.sleep(2); s.end()

def light():
    s = Scene('light', 'exam?p=light&z=1.5&s=.75', 'BR test exam'); s.say('When the light turns green, click start'); s.wait('> order'); s.wait('^@ ', 14); time.sleep(1.6); s.end()

def list_():
    s = Scene('list', 'exam?p=dots&z=1.5', 'BR test exam'); s.say('Make a shopping list: beets, cherries, red wine'); s.wait('> show'); time.sleep(1.4)
    p = rig.pc.parts(s.r.app.pid)[-1]; s.r.mark = len(s.r.lines); s.mark('tick'); rig.pc.press(p[0] + 60, p[3] - 16 - 42); s.wait('ticked'); time.sleep(1.4)
    s.say('Add garlic'); s.wait('> show'); time.sleep(1.6); s.end()

def game():
    s = Scene('game', 'exam?p=game&z=1.5', 'BR test exam'); s.say('Play this game by itself'); s.wait('> order'); time.sleep(3)
    s.say('Much faster'); s.wait('> order'); time.sleep(4); s.end()

def mail():
    s = Scene('mail', 'exam?p=mail&z=1.5', 'BR test exam'); s.say('Write to Andrew that the blood results are ready'); s.wait('> show'); time.sleep(1.6)
    x, y = rig.pc.parts(s.r.app.pid)[-1][0] + 170, rig.pc.parts(s.r.app.pid)[-1][3] - 38; s.r.mark = len(s.r.lines); s.mark('press'); rig.pc.press(x, y); s.wait(r'^\? click', 25); time.sleep(1.8); s.mark('yes'); rig.pc.chord(9); time.sleep(2.2); s.end()

for name in sys.argv[1:] or ['grid', 'arena', 'cell', 'ring', 'light', 'list_', 'game', 'mail']:
    try: globals()[name]()
    # A scene that fails must not leave its recorder running: it would go on filming the desktop.
    finally:
        if Scene.now and Scene.now.movie.poll() is None: Scene.now.movie.kill(); Scene.now.movie.wait(); (out / f'{Scene.now.name}.mp4').unlink(missing_ok=True); Scene.now.r.close()
