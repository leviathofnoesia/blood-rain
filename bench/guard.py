"""Builds the copy of Blood Rain that the benchmark uses. It can read only windows titled "BR test ...",
so a test run never sends anything else on the screen to a model. The timing code is not touched.

    python bench/guard.py        writes build/bench.exe
    python bench/guard.py show   writes build/show.exe, whose panel and drawings a screen recorder can see
    python bench/guard.py eyes   writes build/eyes.exe, without the local search by colour and size, so that a
                                 model looks at a new picture for every click. Only this one may be compared
                                 with the numbers of other agents.
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent

CHANGES = [
    # The window in front counts only if it is the test page.
    ('src/win/see/capture.blood', '    if front == 0 { return out }\n',
     '    if front == 0 { return out }\n    if !title(front).starts_with("BR test") { return out }\n'),
    # So do the names of the other windows.
    ('src/win/see/names.blood', 'hidden == 0 && !name.is_empty()', 'hidden == 0 && name.starts_with("BR test")'),
    ('src/win/see/names.blood', 'priv fn title(', 'pub fn title('),
    # The small picture of the desktop shows the test window instead.
    ('src/win/see/eyes.blood', 'photo(live.desk, DESK_EDGE)', 'photo(newest, DESK_EDGE)'),
    # The clicks of standing orders are written down too, with their place.
    ('src/app/effects.blood', 'if order == 0 { d.did(line) }', 'if order == 0 { d.did(line) } else { say("@ ${from.x} ${from.y}") }'),
]
SHOW, EYES = 'show' in sys.argv, 'eyes' in sys.argv

def without_local_search(copy):
    """Takes looks_like out of the tools and the story, so the thinker only knows sees."""
    for name, cuts in {
        'src/asking/tools.blood': [(r'\\"looks_like\\",', ''), (r'looks_like: a thing with the look.*?(?=every: each ms)', ''), (r'\\"like\\":(?:(?!\\"like\\").)*?example of the thing\.\\"\},', ''), (r'looks_like or sees', 'sees')],
        'src/asking/story.blood': [(r'looks_like, or sees if colour and size are not enough to know it', 'sees'), (r'looks_like', 'sees')],
        'src/line/lines.blood': [(r'when == "looks_like"', 'when == "no such thing"')]}.items():
        f = copy / name; text = f.read_text('utf8')
        for old, new in cuts:
            text, n = re.subn(old, new, text, flags=re.S)
            if not n: raise SystemExit(f'{name} changed. Fix the guard before you run a test.')
        f.write_bytes(text.encode())
if SHOW: CHANGES += [('src/win/show/overlay.blood', 'Ui.unseen(h, 0x11)', 'Ui.unseen(h, 0)'), ('src/win/show/kit.blood', 'screen_share_private: true', 'screen_share_private: false')]

with tempfile.TemporaryDirectory(prefix='br') as t:
    copy = Path(t, 'c')
    shutil.copytree(root / 'src', copy / 'src')
    for f in ('package.blood', 'package.lock'): shutil.copy(root / f, copy)
    for name, old, new in CHANGES:
        f = copy / name
        text = f.read_text('utf8')
        if old not in text: raise SystemExit(f'{name} changed. Fix the guard before you run a test.')
        f.write_bytes(text.replace(old, new).encode())
    if EYES: without_local_search(copy)
    (root / 'build').mkdir(exist_ok=True)
    subprocess.run(['blood', '--db', os.path.join(t, 'db'), 'build', 'blood_rain.app.main', '-o', str(root / 'build' / ('show.exe' if SHOW else 'eyes.exe' if EYES else 'bench.exe'))], cwd=copy, check=True)
