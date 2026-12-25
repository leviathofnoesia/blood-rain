"""What the benchmark needs from Windows: keys, the window in front, and whether a person is there."""
import ctypes, threading, time
from ctypes import wintypes as W

user = ctypes.windll.user32
user.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]; user.FindWindowExW.restype = ctypes.c_void_p
user.SetForegroundWindow.argtypes = user.IsWindowVisible.argtypes = [ctypes.c_void_p]; user.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]; user.GetForegroundWindow.restype = ctypes.c_void_p
user.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
F5, ESC, ENTER, CTRL, SHIFT, SPACE = 116, 27, 13, 17, 16, 32

class Key(ctypes.Structure): _fields_ = [('vk', W.WORD), ('scan', W.WORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
class Mouse(ctypes.Structure): _fields_ = [('dx', W.LONG), ('dy', W.LONG), ('data', W.DWORD), ('flags', W.DWORD), ('time', W.DWORD), ('extra', ctypes.c_size_t)]
class Either(ctypes.Union): _fields_ = [('key', Key), ('mouse', Mouse)]
class Input(ctypes.Structure): _fields_ = [('type', W.DWORD), ('u', Either)]
class Last(ctypes.Structure): _fields_ = [('size', ctypes.c_uint), ('time', ctypes.c_uint)]

def send(i): user.SendInput(1, ctypes.byref(i), ctypes.sizeof(Input))
def key(vk, scan=0, flags=0): send(Input(1, Either(key=Key(vk, scan, flags, 0, 0))))

def chord(*keys):
    for k in keys: key(k)
    time.sleep(.03)
    for k in reversed(keys): key(k, flags=2)

def letter(c):
    key(0, ord(c), 4); key(0, ord(c), 6)

def title():
    b = ctypes.create_unicode_buffer(200)
    user.GetWindowTextW(user.GetForegroundWindow(), b, 200)
    return b.value

def in_front(pid):
    p = W.DWORD()
    user.GetWindowThreadProcessId(user.GetForegroundWindow(), ctypes.byref(p))
    return p.value == pid

def bring(name):
    """Windows lets a program move a window to the front only just after input, so move the mouse by nothing."""
    h = 0
    while h := user.FindWindowExW(None, h, None, None):
        b = ctypes.create_unicode_buffer(200); user.GetWindowTextW(h, b, 200)
        if b.value.startswith(name) and user.IsWindowVisible(h): break
    if h: send(Input(0, Either(mouse=Mouse(0, 0, 0, 1, 0, 0)))); user.SetForegroundWindow(h)

def parts(pid):
    """The places of Blood Rain's parts (lists, choices, timers), from top to bottom."""
    out, h = [], 0
    while h := user.FindWindowExW(None, h, None, 'Blood Rain'):
        p, r = W.DWORD(), W.RECT(); user.GetWindowThreadProcessId(h, ctypes.byref(p)); user.GetWindowRect(ctypes.c_void_p(h), ctypes.byref(r))
        if p.value == pid and user.IsWindowVisible(h) and r.right - r.left == 340: out.append((r.left, r.top, r.right, r.bottom))
    return sorted(out, key=lambda r: r[1])

def press(x, y):
    """A click of the person at a spot of the screen."""
    user.SetCursorPos(x, y); time.sleep(.05)
    send(Input(0, Either(mouse=Mouse(0, 0, 0, 2, 0, 0)))); time.sleep(.04); send(Input(0, Either(mouse=Mouse(0, 0, 0, 4, 0, 0))))

def quiet_for():
    """Milliseconds since a person last touched the mouse or keyboard. What came before we started may be our own."""
    return (time.time() - (_last or _begin)) * 1000

def _before():
    l = Last(8, 0)
    user.GetLastInputInfo(ctypes.byref(l))
    return ((ctypes.windll.kernel32.GetTickCount() - l.time) & 0xffffffff) / 1000

_begin = time.time() - _before()


# A person's own input is not marked as injected. This counts it, so that a disturbed run can be thrown away.
_hand, _last = 0, 0
_Proc = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, W.WPARAM, W.LPARAM)
user.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, W.WPARAM, W.LPARAM]
user.SetWindowsHookExW.argtypes = [ctypes.c_int, _Proc, ctypes.c_void_p, W.DWORD]

def _count(at):
    def see(code, w, l):
        global _hand, _last
        if code >= 0 and not ctypes.cast(l + at, ctypes.POINTER(W.DWORD))[0] & (0x10 if at == 8 else 1): _hand += 4 if at == 8 else 1; _last = time.time()
        return user.CallNextHookEx(None, code, w, l)
    return _Proc(see)

def _watch():
    keep = [_count(12), _count(8)]
    user.SetWindowsHookExW(14, keep[0], None, 0); user.SetWindowsHookExW(13, keep[1], None, 0)
    m = W.MSG()
    while user.GetMessageW(ctypes.byref(m), None, 0, 0) > 0: pass

threading.Thread(target=_watch, daemon=True).start()

def touched():
    """True if a person used the mouse or keyboard since the last call. One key is enough, a bump of the desk is not."""
    global _hand
    n, _hand = _hand, 0
    return n > 3
