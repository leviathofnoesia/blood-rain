"""Makes the second film, an edit on the beat. Blood draws every dot and plays every sound; FFmpeg cuts the sources and packs the film.

    python film/hype.py            writes film/blood-rain-hype.mp4
    python film/hype.py 120 900    writes only these frames, as build/hype/frame-<n>.png

The sources go to build/hype/<name>.mp4, and the arena to build/film/arena.mp4 (see `record.py`). They are not part of this project. The old films come from the Internet Archive.
Deadman Wonderland belongs to its owners: ask them before you publish the film.
"""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Where each source comes from, and the part of its picture without black edges.
ARCHIVE, TUBE = 'https://archive.org/details/', 'https://www.youtube.com/watch?v='
SOURCES = {
    'nosf': (ARCHIVE + 'Nosferatu1922HD', None), 'andalou': (ARCHIVE + 'UnChienAndalou1929_201807', 'crop=iw*.95:ih*.94'), 'vampyr': (ARCHIVE + 'Vampyr1932', 'crop=iw*.96:ih*.84:iw*.02:ih*.07'),
    'revive': (ARCHIVE + 'Experime1940', 'crop=iw*.96:ih*.96'), 'tokyo': (ARCHIVE + 'ADC-8648', 'crop=iw*.95:ih*.95'), 'corridors': (ARCHIVE + 'Corridors_of_Blood_trailer', 'crop=iw*.92:ih*.96'),
    'phase': (ARCHIVE + 'phasemicroscopyofnormallivingbloodcells', 'crop=iw*.72:ih*.92:iw*.14:ih*.04'),
    'dmw_a': (TUBE + 'BA_fnEQ5PEk', None), 'dmw_b': (TUBE + 'Q5__pfJH_-E', None), 'dmw_c': (TUBE + 'd6ye7BSkxuk', 'crop=iw:ih*.77:0:ih*.115'), 'dmw_op': (TUBE + 'GTLPu-bguqI', None),
    'arena': (None, 'crop=1876:991:22:31'),
}
here = Path(__file__).resolve().parent; build = here.parent / 'build'; exe = build / 'hype.exe'; work = build / 'hype'
def file_of(name): return build / 'film/arena.mp4' if name == 'arena' else work / f'{name}.mp4'

subprocess.run(['blood', 'build', 'blood_rain_film.main', '--release', '-o', str(exe)], cwd=here, check=True)
first, *rows = subprocess.run([exe, 'hype', 'plan'], capture_output=True, text=True, check=True).stdout.splitlines()
total, cuts, begin = int(first), [], 0
for r in rows:
    n, a, c = r.split(); cuts.append((n, float(a), int(c), begin)); begin += int(c)
for n in {c[0] for c in cuts}:
    if not file_of(n).exists(): sys.exit(f'{file_of(n)} is missing. It comes from {SOURCES[n][0]}')

def piece(i):
    """Cut `i` as exactly its frames, in the size that the film reads."""
    n, a, c, _ = cuts[i]; out = work / f'cut-{i:03}.nut'
    look = ','.join(filter(None, [SOURCES[n][1], 'setpts=PTS-STARTPTS', 'fps=60', 'scale=1920:1032:force_original_aspect_ratio=increase:flags=lanczos', 'crop=1920:1032', 'setsar=1', 'tpad=stop=-1:stop_mode=clone', 'format=bgra']))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-t', str(c / 60 + .2), '-i', str(file_of(n)), '-an', '-vf', look, '-frames:v', str(c), '-c:v', 'rawvideo', '-f', 'rawvideo', str(out)], check=True)
    return out

RAW = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '1920x1080', '-r', '60', '-i', '-']; SIZE = 1920 * 1032 * 4
if sys.argv[1:]:
    for n in map(int, sys.argv[1:]):
        raw = b''
        for i, (_, _, c, b) in enumerate(cuts):
            if b <= n < b + c:
                p = piece(i)
                with p.open('rb') as f: f.seek((n - b) * SIZE); raw = f.read(SIZE)
                p.unlink()
        film = subprocess.run([exe, 'hype', 'frames', str(n), str(n + 1)], cwd=here, input=raw, capture_output=True, check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *RAW, '-frames:v', '1', str(work / f'frame-{n:04}.png')], input=film.stdout, check=True)
else:
    clicks = build / 'film/clicks.txt'
    subprocess.run([exe, 'hype', 'sound', str(work / 'hype.wav'), str(clicks)], cwd=here, check=True)
    film = subprocess.Popen([exe, 'hype', 'frames', '0', str(total)], cwd=here, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    pack = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', *RAW, '-i', str(work / 'hype.wav'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', str(here / 'blood-rain-hype.mp4')], stdin=film.stdout)
    # Raw cuts are big, so only four of them wait on the disk at a time.
    with ThreadPoolExecutor(4) as pool:
        waiting = []
        for i in range(len(cuts) + 4):
            if i < len(cuts): waiting.append(pool.submit(piece, i))
            if i >= 3 and waiting:
                p = waiting.pop(0).result()
                with p.open('rb') as f:
                    while data := f.read(1 << 24): film.stdin.write(data)
                p.unlink()
        while waiting:
            p = waiting.pop(0).result(); film.stdin.write(p.read_bytes()); p.unlink()
    film.stdin.close()
    if film.wait() or pack.wait(): sys.exit('the film failed')
