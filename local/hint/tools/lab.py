"""Control my own copy of the test emulator. Only touches the process it started."""
import os, ctypes as c, socket, subprocess, sys, time, struct
from ctypes import wintypes as w
from pathlib import Path
HERE = Path(__file__).parent
user = c.WinDLL('user32')
KEYS = {'enter':0x0D,'up':0x26,'down':0x28,'left':0x25,'right':0x27,'w':0x57,'s':0x53,'a':0x41,'q':0x51,'d':0x44,
        'select':0x08,'f10':0x79,'f1':0x70,'f2':0x71,'tab':0x09}
class Lab:
    def __init__(self, name=None, port=None):
        name = name or os.environ.get('LAB', 'lab'); port = port or 19173 + int(name[3:] or 1)
        self.dir = Path(os.environ.get('LABS') or HERE.parent) / name; self.port = port; self.pidfile = self.dir / 'my.pid'; self.sock = None; self.buf = b''
        self.pid = int(self.pidfile.read_text()) if self.pidfile.exists() else 0
    def start(self, cue, *extra):
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        si = subprocess.STARTUPINFO(); si.dwFlags = subprocess.STARTF_USESHOWWINDOW; si.wShowWindow = int(os.environ.get('LABSHOW', 4))  # 4 show not active, 7 minimized
        p = subprocess.Popen([str(self.dir / 'duckstation-qt-x64-ReleaseLTCG.exe'), '-batch', *extra, '--', str(cue)], cwd=self.dir,
                             creationflags=flags, startupinfo=si, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.pid = p.pid; self.pidfile.write_text(str(p.pid)); return p.pid
    def stop(self):
        self.close()
        if self.pid: subprocess.run(['taskkill', '/PID', str(self.pid), '/F'], check=False, capture_output=True)
        self.pidfile.unlink(missing_ok=True); self.pid = 0; time.sleep(.7)
    def window(self):
        found = []
        @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def check(h, _):
            o = w.DWORD(); user.GetWindowThreadProcessId(h, c.byref(o))
            if o.value == self.pid and user.IsWindowVisible(h):
                t = c.create_unicode_buffer(255); user.GetWindowTextW(h, t, 255); found.append((h, t.value))
            return True
        user.EnumWindows(check, 0)
        for h, t in found:
            if any(n in t for n in ('Resident', 'Bio', 'BIO')): return h
        return found[0][0] if found else None
    def key(self, key, down):
        h, code = self.window(), KEYS[key]; scan = user.MapVirtualKeyW(code, 0)
        ext = (1 << 24) if key in ('up','down','left','right') else 0
        user.PostMessageW(h, 0x100 if down else 0x101, code, (1 if down else 0xC0000001) + (scan << 16) + ext)
    def tap(self, key, t=.12, after=.4): self.key(key, 1); time.sleep(t); self.key(key, 0); time.sleep(after)
    # debugger
    def open(self):
        if self.sock: return
        for _ in range(40):
            try: self.sock = socket.create_connection(('127.0.0.1', self.port), 3); break
            except OSError: time.sleep(.25)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); self.sock.settimeout(8); self.buf = b''
    def close(self):
        if self.sock:
            try: self.sock.close()
            except OSError: pass
            self.sock = None
    def send(self, body): r = body.encode(); self.sock.sendall(b'$' + r + b'#%02x' % (sum(r) & 255))
    def reply(self, t=8):
        self.sock.settimeout(t)
        while True:
            a = self.buf.find(b'$'); b = self.buf.find(b'#', a + 1)
            if a >= 0 and b >= 0 and len(self.buf) >= b + 3:
                r, self.buf = self.buf[a+1:b], self.buf[b+3:]; self.sock.sendall(b'+'); return r.decode()
            d = self.sock.recv(65536)
            if not d: raise EOFError
            self.buf += d
    def ask(self, body, t=8): self.send(body); return self.reply(t)
    def detach(self):
        """let the emulator run"""
        if self.sock: self.sock.sendall(b'$D#44'); time.sleep(.05); self.close()
    def read(self, a, n):
        out = b''
        for o in range(0, n, 2048): out += bytes.fromhex(self.ask(f'm{a+o:x},{min(n-o,2048):x}'))
        return out
    def write(self, a, data):
        for o in range(0, len(data), 1024):
            p = data[o:o+1024]; r = self.ask(f'M{a+o:x},{len(p):x}:{p.hex()}')
            assert r == 'OK', r
    def u32(self, a): return struct.unpack('<I', self.read(a, 4))[0]
    def peek(self, a, n):
        self.open(); d = self.read(a, n); self.detach(); return d
    def poke(self, *pairs):
        self.open()
        for a, d in pairs: self.write(a, d)
        self.detach()
    def shot(self):
        before = set((self.dir / 'screenshots').glob('*.png')); self.tap('f10', after=0)
        for _ in range(30):
            time.sleep(.15); new = set((self.dir / 'screenshots').glob('*.png')) - before
            if new: time.sleep(.3); return str(max(new, key=lambda f: f.stat().st_mtime))
