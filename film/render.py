"""Makes the film. Blood draws every dot and plays every sound; FFmpeg unpacks the recordings and packs the film.

    python film/render.py            writes film/blood-rain.mp4
    python film/render.py 120 900    writes only these frames, as build/film/frame-<n>.png
"""
import json, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent; build = here.parent / 'build'; exe = build / 'film.exe'
subprocess.run(['blood', 'build', 'blood_rain_film.main', '--release', '-o', str(exe)], cwd=here, check=True)
first, *rows = subprocess.run([exe, 'plan'], capture_output=True, text=True, check=True).stdout.splitlines()
total, clips = int(first), [(n, float(a), int(c), int(f)) for n, a, c, f in (r.split() for r in rows)]

def recordings(clips):
    """The recordings one after the other, as raw dots."""
    inputs = [x for n, a, c, _ in clips for x in ('-i', str(build / f'film/{n}.mp4'))]
    cut = ';'.join(f'[{i}:v]trim=start_frame={round(a * 60)}:end_frame={round(a * 60) + c},setpts=PTS-STARTPTS,format=bgra[v{i}]' for i, (_, a, c, _) in enumerate(clips))
    join = ''.join(f'[v{i}]' for i in range(len(clips))) + f'concat=n={len(clips)}:v=1[v]'
    return subprocess.Popen(['ffmpeg', '-v', 'error', *inputs, '-filter_complex', f'{cut};{join}', '-map', '[v]', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)

RAW = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '1920x1080', '-r', '60', '-i', '-']
if sys.argv[1:]:
    for n in map(int, sys.argv[1:]):
        inside = [(name, a + (n - f) / 60, 1, f) for name, a, c, f in clips if f <= n < f + c]
        source = recordings(inside) if inside else None
        film = subprocess.run([exe, 'frames', str(n), str(n + 1)], cwd=here, stdin=source.stdout if source else subprocess.DEVNULL, capture_output=True, check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *RAW, '-frames:v', '1', str(build / f'film/frame-{n}.png')], input=film.stdout, check=True)
else:
    take = json.loads((build / 'film/arena.json').read_text('utf8')); wake = next(t for t, what, _ in take['events'] if what == 'wake')
    clicks = [(t - wake, int(l.split()[1]) / 1920) for t, l in take['log'] if l.startswith('@ ')]
    (build / 'film/clicks.txt').write_text(''.join(f'{t:.3f} {x:.3f}\n' for t, x in clicks))
    subprocess.run([exe, 'sound', str(build / 'film/film.wav'), str(build / 'film/clicks.txt')], cwd=here, check=True)
    source = recordings(clips)
    film = subprocess.Popen([exe, 'frames', '0', str(total)], cwd=here, stdin=source.stdout, stdout=subprocess.PIPE)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *RAW, '-i', str(build / 'film/film.wav'), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(here / 'blood-rain.mp4')], stdin=film.stdout, check=True)
