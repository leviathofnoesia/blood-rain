"""Teaches the reader of texts (`src/reading`). Everything it learns from is made up on this PC.

  make.py pages FROM TO    draws pages with random words in Edge, without a window and without the network
  make.py lines FROM TO    cuts the lines out of them and finds their words
  make.py learn MINUTES [OLD]    trains the network on an NVIDIA card, from an older one if given
  make.py put MODEL        writes what it learned into src/reading/weights.blood

Needs numpy, pillow, websocket-client and torch. Works in the folder READER_WORK. 4,400 pages, all but 110 of them to learn
from, and three rounds of 9 to 14 minutes gave the network that is in use. It is `model.pt` here, to go on from.
"""
import base64, collections, glob, json, os, queue, re, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = Path(os.environ.get("READER_WORK") or sys.exit("Set READER_WORK to an empty folder.")).resolve()
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
PAGES, LINES = WORK / "pages", WORK / "lines"


def words():
    """Common words from texts that are on every PC with Python and Git."""
    count = collections.Counter()
    for f in glob.glob(f"{Path(np.__file__).parent.parent}/**/*.py", recursive=True)[::6] + glob.glob("C:/Program Files/Git/usr/share/**/*.txt", recursive=True):
        try: count.update(re.findall(r"[A-Za-z][a-z']{0,15}", Path(f).read_text("utf8")))
        except (UnicodeDecodeError, OSError): continue
    (WORK / "words.js").write_text("const WORDS=" + json.dumps([w for w, _ in count.most_common(26000)]) + ";", "utf8")


def pages(first, last):
    import websocket
    PAGES.mkdir(parents=True, exist_ok=True)
    if not (WORK / "words.js").exists(): words()
    shutil.copy(HERE / "page.html", WORK)
    home, todo = tempfile.mkdtemp(prefix="reader"), queue.Queue()
    for k in range(first, last): todo.put(k)
    edge = subprocess.Popen([EDGE, "--headless=new", "--disable-gpu", "--no-first-run", "--inprivate", "--disable-extensions", "--disable-sync",
        "--host-resolver-rules=MAP * ~NOTFOUND", "--hide-scrollbars", "--remote-debugging-port=0", "--remote-allow-origins=*",
        "--allow-file-access-from-files", f"--user-data-dir={home}", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    port = Path(home, "DevToolsActivePort")
    while not port.exists(): time.sleep(0.1)
    time.sleep(0.3)
    door = port.read_text().split()[0]

    def tab():
        new = urllib.request.Request(f"http://127.0.0.1:{door}/json/new?about:blank", method="PUT")
        wire = websocket.create_connection(json.load(urllib.request.urlopen(new))["webSocketDebuggerUrl"], timeout=40)
        n = 0

        def do(method, **what):
            nonlocal n
            n += 1
            wire.send(json.dumps(dict(id=n, method=method, params=what)))
            while (r := json.loads(wire.recv())).get("id") != n: pass
            return r.get("result", r)

        while True:
            try: k = todo.get_nowait()
            except queue.Empty: return
            do("Emulation.setDeviceMetricsOverride", width=1200, height=1500, deviceScaleFactor=[1, 1, 1.25, 1.5, 2, 1][k % 6], mobile=False)
            do("Page.navigate", url=f"{(WORK / 'page.html').as_uri()}?s={k}")
            truth, give_up = None, time.time() + 10
            while not truth and time.time() < give_up:
                truth = do("Runtime.evaluate", expression=f"document.readyState=='complete'&&location.search=='?s={k}'&&document.querySelector('script[type=truth]')?.textContent||''").get("result", {}).get("value")
                time.sleep(0.03)
            if not truth: continue
            (PAGES / f"{k}.png").write_bytes(base64.b64decode(do("Page.captureScreenshot", format="png")["data"]))
            (PAGES / f"{k}.json").write_bytes(base64.b64decode(truth))

    tabs = [threading.Thread(target=tab) for _ in range(6)]
    for t in tabs: t.start()
    for t in tabs: t.join()
    edge.kill(); edge.wait(); time.sleep(0.5)
    shutil.rmtree(home, ignore_errors=True)


def cutter():
    """The finder of the project with `cut.blood` as its main file."""
    exe, copy = WORK / "cut.exe", WORK / "cut"
    if exe.exists(): return exe
    shutil.copytree(ROOT / "src", copy / "src", ignore=shutil.ignore_patterns("app"))
    shutil.copy(HERE / "cut.blood", copy / "src" / "win")
    for f in ("package.blood", "package.lock"): shutil.copy(ROOT / f, copy)
    subprocess.run(["blood", "--db", str(WORK / "db"), "build", "blood_rain.win.main", "-o", str(exe)], cwd=copy, check=True)
    return exe


def lines(first, last):
    from PIL import Image
    LINES.mkdir(parents=True, exist_ok=True)
    exe, dots, texts, from_page = cutter(), [], [], []
    for start in range(first, last, 24):
        ids, todo = [k for k in range(start, min(last, start + 24)) if (PAGES / f"{k}.json").exists()], []
        for k in ids:
            im = Image.open(PAGES / f"{k}.png").convert("RGBA")
            (LINES / f"{k}.raw").write_bytes(im.tobytes())
            todo.append(f"{k}\t{LINES / f'{k}.raw'}\t{im.width}\t{im.height}")
        ask, said = LINES / f"{first}.txt", LINES / f"{first}.bin"
        ask.write_text("\n".join(todo), newline="\n")
        subprocess.run([exe, ask, said], check=True)
        for k in ids: (LINES / f"{k}.raw").unlink()
        truth = {k: json.loads((PAGES / f"{k}.json").read_text("utf8")) for k in ids}
        boxes = {k: np.array([w[:4] for w in truth[k]], float) for k in ids}
        data, i = np.fromfile(said, np.uint8), 0
        while i < len(data):
            k, l, t, r, b, w = (int(v) for v in np.frombuffer(data[i:i + 24].tobytes(), "<u4"))
            line, i, B = data[i + 24:i + 24 + w * 24].reshape(24, w), i + 24 + w * 24, boxes[k]
            middle, shared = (B[:, 1] + B[:, 3]) / 2, np.minimum(B[:, 2], r) - np.maximum(B[:, 0], l)
            on = sorted(np.where((middle > t - 2) & (middle < b + 2) & (shared > 0.5))[0], key=lambda j: B[j, 0])
            # A word that is cut in two would teach nonsense, and so would two lines on top of each other.
            if any(shared[j] < 0.75 * (B[j, 2] - B[j, 0]) for j in on) or any(B[y, 0] < (B[x, 0] + B[x, 2]) / 2 for x, y in zip(on, on[1:])): continue
            dots.append(line.T); texts.append(" ".join(truth[k][j][4] for j in on)); from_page.append(k)
    np.savez(LINES / f"{first}.npz", dots=np.concatenate(dots), w=np.array([len(d) for d in dots]), text=np.array(texts, dtype=object), page=np.array(from_page))
    print(first, len(texts), "lines")


def put(model):
    import torch
    from net import packed
    saved = torch.load(model, map_location="cpu")
    signs = "".join(saved["chars"]).replace("\\", "\\\\").replace('"', '\\"').replace("$", "$$")
    (ROOT / "src/reading/weights.blood").write_text(f'''/// What the network has learned. Made by `local/reader/make.py`, never by hand.
namespace blood_rain.reading

/// The signs that it knows.
priv const SIGNS: str = "{signs}"
/// Its weights, layer by layer, as base64. `Packed` reads them.
priv const LEARNED: str = "{packed(saved["net"])}"
''', "utf8", newline="\n")


if __name__ == "__main__":
    what, rest = sys.argv[1], sys.argv[2:]
    if what == "learn":
        from learn import learn
        learn(LINES, WORK / "model.pt", float(rest[0]), rest[1] if len(rest) > 1 else None)
    elif what == "put": put(rest[0])
    else: {"pages": pages, "lines": lines}[what](int(rest[0]), int(rest[1]))
