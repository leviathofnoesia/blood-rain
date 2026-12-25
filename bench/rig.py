"""The bench: a page of our own in Edge, the guarded build, and a hand that types. Nobody may touch the mouse or keyboard."""
import urllib.request
import atexit, json, os, shutil, socket, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import pc

here = Path(__file__).resolve().parent
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

class InUse(Exception): pass

# Only one bench may use the screen at a time.
_lock = socket.socket()
try: _lock.bind(('127.0.0.1', 47613))
except OSError: raise SystemExit('Another bench is still running.')

def quiet(ms=45000, wait=int(os.environ.get('BENCH_WAIT', 45))):
    """Waits until nobody has touched the PC for a while."""
    end = time.time() + wait
    while pc.quiet_for() < ms:
        if time.time() > end: raise InUse('The PC is in use.')
        time.sleep(.25)
    pc.touched()

class Rig:
    def __init__(self, exe='bench.exe', ears=None, keep=False, size='1100,900', corner='300,40'):
        self.events, self.lines, self.size, self.corner = [], [], size, corner
        rig = self
        class Site(BaseHTTPRequestHandler):
            def do_GET(self):
                name = self.path.strip('/').split('?')[0]
                if name == 'favicon.ico': self.send_response(404); return self.end_headers()
                js = name.endswith('.js')
                self.send_response(200); self.send_header('content-type', 'text/javascript' if js else 'text/html'); self.end_headers()
                self.wfile.write((here / (name if js else f'{name}.html')).read_bytes())
            def do_HEAD(self): self.send_response(200); self.end_headers()
            def do_POST(self):
                body = self.rfile.read(int(self.headers['content-length']))
                if self.path.startswith('/model'):
                    # Passes a request on to the model and keeps a copy.
                    rig.asks.append(body)
                    r = urllib.request.urlopen(urllib.request.Request(os.environ['BLOOD_RAIN_URL'] + self.path[6:], body, {'Authorization': self.headers['authorization'] or '', 'Content-Type': 'application/json'}))
                    self.send_response(200); self.send_header('content-type', r.headers['content-type']); self.end_headers()
                    try:
                        for row in r: self.wfile.write(row); self.wfile.flush()
                    except ConnectionError: pass  # Blood Rain has moved on to something newer.
                    return
                e = json.loads(body)
                rig.events.append((time.time(), e))
                self.send_response(200); self.end_headers()
            def log_message(self, *_): pass
        self.site = ThreadingHTTPServer(('127.0.0.1', 0), Site)
        threading.Thread(target=self.site.serve_forever, daemon=True).start()
        self.profile = tempfile.mkdtemp(prefix='br-edge'); self.edge = None
        atexit.register(self.close)
        self.asks, env = [], dict(os.environ, **(ears or {}))
        if keep: env['BLOOD_RAIN_URL'] = f'http://127.0.0.1:{self.site.server_port}/model'
        self.app = subprocess.Popen([here.parent / 'build' / exe], stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, encoding='utf8', env=env)
        threading.Thread(target=self._read, daemon=True).start()
        time.sleep(2.5)
        if self.app.poll() is not None: raise SystemExit('Blood Rain did not start: ' + ' | '.join(l for _, l in self.lines))
    def _read(self):
        for l in self.app.stderr: self.lines.append((time.time(), l.rstrip()))
    def open(self, page, title):
        """Shows a page and waits until it is in front."""
        quiet()
        if self.edge: self.shut_page()
        self.title = title
        self.edge = subprocess.Popen([EDGE, f'--app=http://127.0.0.1:{self.site.server_port}/{page}', f'--user-data-dir={self.profile}', '--inprivate', '--incognito', '--disable-sync', '--no-first-run', '--no-default-browser-check', '--disable-features=msEdgeFirstRunExperience,msUndersideButton,msEdgeOnRampFRE,msEdgeRewards',
                                      f'--window-size={self.size}', f'--window-position={self.corner}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.until(lambda: any(e['w'] == 'open' for _, e in self.events), 10); time.sleep(.6)
        end = time.time() + 6
        while not pc.title().startswith('BR test') and time.time() < end: pc.bring(title); time.sleep(.1)
        if not pc.title().startswith('BR test'): raise InUse('The test page is not in front.')
        time.sleep(.6)
    def shut_page(self):
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.edge.pid)], capture_output=True); self.edge = None; time.sleep(.5)
        self.events.clear()
    def say(self, words):
        """Types into Blood Rain's box, only while that box really has the keyboard. Gives the time of the Enter key."""
        pc.chord(pc.CTRL, pc.SHIFT, pc.SPACE); time.sleep(.3)
        for c in words:
            if not pc.in_front(self.app.pid): raise InUse('Another window took the keyboard.')
            pc.letter(c); time.sleep(.004)
        time.sleep(.1)
        if not pc.in_front(self.app.pid): raise InUse('Another window took the keyboard.')
        self.mark = len(self.lines); t = time.time(); pc.chord(pc.ENTER)
        return t
    def stop(self):
        pc.chord(pc.ESC); time.sleep(.05); pc.chord(pc.ESC); time.sleep(.4)
    def until(self, test, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if test(): return time.time()
            time.sleep(.004)
        return None
    def log(self): return [l for _, l in self.lines[self.mark:]]
    def close(self):
        atexit.unregister(self.close)
        if self.app.poll() is None: self.app.kill()
        if self.edge: self.shut_page()
        self.site.shutdown(); shutil.rmtree(self.profile, ignore_errors=True)
