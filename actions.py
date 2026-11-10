import os
import re
import shutil
import subprocess
import threading
import time

from osutil import MAC, OPEN, notify, osa, quote

try:
    from evdev import UInput, ecodes as e
except Exception:
    UInput = None

KEYMAP = {
    "space": "KEY_SPACE", "right": "KEY_RIGHT", "left": "KEY_LEFT", "up": "KEY_UP",
    "down": "KEY_DOWN", "esc": "KEY_ESC", "f5": "KEY_F5", "b": "KEY_B", "shift": "KEY_LEFTSHIFT",
    "ctrl": "KEY_LEFTCTRL", "alt": "KEY_LEFTALT", "pagedown": "KEY_PAGEDOWN", "pageup": "KEY_PAGEUP",
    "l": "KEY_L", "j": "KEY_J", "k": "KEY_K", "tab": "KEY_TAB", "super": "KEY_LEFTMETA", "h": "KEY_H",
}


def _run(cmd, timeout=3):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def _spawn(cmd):
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


class MacKeys:
    """الكيبورد على الماك بـ pynput (محتاج إذن Accessibility للترمينال). Alt بيبقى Cmd عشان Cmd+Tab."""

    def __init__(self):
        from pynput.keyboard import Controller, Key
        self.kb, K = Controller(), Key
        self.map = {"space": K.space, "right": K.right, "left": K.left, "up": K.up, "down": K.down, "esc": K.esc,
                    "f5": K.f5, "shift": K.shift, "ctrl": K.ctrl, "alt": K.cmd, "super": K.cmd,
                    "pagedown": K.page_down, "pageup": K.page_up, "tab": K.tab, "playpause": K.media_play_pause}

    def _k(self, n):
        return self.map.get(n, n)

    def write(self, name, down):
        (self.kb.press if down else self.kb.release)(self._k(name))


class Actions:
    def __init__(self, cfg, dry=False):
        self.cfg = cfg
        self.dry = dry
        self.lock = threading.Lock()
        self.ui = None
        self.reply = {}
        self.mac = None
        if not dry and MAC:
            try:
                self.mac = MacKeys()
            except Exception as ex:
                print(f"[!] الكيبورد مش متاح ({ex}) — اسمح للترمينال من Accessibility")
        if not dry and UInput and not MAC:
            try:
                self.ui = UInput({e.EV_KEY: [getattr(e, v) for v in KEYMAP.values()]}, name="jarvis-gesture")
                time.sleep(0.3)
            except Exception as ex:
                print(f"[!] uinput مش متاح ({ex}) — مفاتيح الكيبورد مش هتشتغل")

    def log(self, msg, say_ar=None, say_en=None):
        self.reply = {"ar": say_ar, "en": say_en}
        print(f"  → {msg}", flush=True)
        if not self.dry:
            notify(msg)

    def key(self, *names):
        if self.mac and not self.dry:
            if names[0] == "super" and len(names) == 2:
                if names[1] in ("up", "down"):
                    names = ("ctrl", "super", "f")
                else:
                    return print("  (تقسيم النافذة يمين/شمال مش مدعوم على الماك)")
            with self.lock:
                for n in names:
                    self.mac.write(n, True)
                time.sleep(0.02)
                for n in reversed(names):
                    self.mac.write(n, False)
            return
        if self.dry or not self.ui:
            return
        codes = [getattr(e, KEYMAP[n]) for n in names]
        with self.lock:
            for c in codes:
                self.ui.write(e.EV_KEY, c, 1)
            self.ui.syn()
            time.sleep(0.02)
            for c in reversed(codes):
                self.ui.write(e.EV_KEY, c, 0)
            self.ui.syn()

    def hold(self, name, down):
        if self.mac and not self.dry:
            with self.lock:
                self.mac.write(name, down)
            return
        if self.dry or not self.ui:
            return
        with self.lock:
            self.ui.write(e.EV_KEY, getattr(e, KEYMAP[name]), 1 if down else 0)
            self.ui.syn()

    # ---------- media (MPRIS) ----------
    def _players(self):
        if MAC:
            return []
        out = _run(["gdbus", "call", "--session", "--dest", "org.freedesktop.DBus",
                    "--object-path", "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus.ListNames"])
        return re.findall(r"'(org\.mpris\.MediaPlayer2\.[^']+)'", out)

    def _status(self, p):
        out = _run(["gdbus", "call", "--session", "--dest", p, "--object-path", "/org/mpris/MediaPlayer2",
                    "--method", "org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player",
                    "PlaybackStatus"])
        m = re.search(r"'(\w+)'", out)
        return m.group(1) if m else ""

    def _player(self):
        players = self._players()
        if not players:
            return None
        by = {p: self._status(p) for p in players}
        for want in ("Playing", "Paused"):
            for p, s in by.items():
                if s == want:
                    return p
        return players[0]

    def _mpris(self, method, *args):
        p = self._player()
        if not p:
            return False
        _run(["gdbus", "call", "--session", "--dest", p, "--object-path", "/org/mpris/MediaPlayer2",
              "--method", f"org.mpris.MediaPlayer2.Player.{method}", *args])
        return True

    def play_pause(self):
        self.log("تشغيل/إيقاف", "تمام", "Done")
        if not self.dry and not self._mpris("PlayPause"):
            self.key("playpause" if MAC else "space")

    def play(self):
        self.log("تشغيل", "تمام، شغلت الفيديو", "Playing")
        if not self.dry and not self._mpris("Play"):
            self.key("space")

    def pause(self):
        self.log("إيقاف", "تمام، وقفت الفيديو", "Paused")
        if not self.dry and not self._mpris("Pause"):
            self.key("space")

    def seek(self, sec):
        self.log(f"{'قدّم' if sec > 0 else 'رجّع'} {abs(sec)} ثانية", f"{'قدّمت' if sec > 0 else 'رجّعت'} {abs(sec)} ثانية",
                 f"{'Forward' if sec > 0 else 'Back'} {abs(sec)} seconds")
        if not self.dry and not self._mpris("Seek", f"int64 {int(sec * 1_000_000)}"):
            self.key("right" if sec > 0 else "left")

    # ---------- slides ----------
    def next_slide(self):
        self.log("الشريحة اللي بعدها", "الشريحة الجاية", "Next slide")
        self.key("right")

    def prev_slide(self):
        self.log("الشريحة اللي قبلها", "الشريحة اللي فاتت", "Previous slide")
        self.key("left")

    def start_show(self):
        self.log("ابدأ العرض", "بدأت العرض", "Starting the presentation")
        self.key("f5")

    def end_show(self):
        self.log("اخرج من العرض", "خرجت من العرض", "Presentation closed")
        self.key("esc")

    def blank(self):
        self.log("شاشة سودا")
        self.key("b")

    # ---------- system ----------
    def volume(self, delta):
        self.log(f"الصوت {'+' if delta > 0 else '-'}{abs(delta)}%", "رفعت الصوت" if delta > 0 else "خفضت الصوت",
                 "Volume up" if delta > 0 else "Volume down")
        if not self.dry and MAC:
            osa(f"set volume output volume ((output volume of (get volume settings)) + ({delta}))")
        elif not self.dry:
            _run(["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", f"{abs(delta)}%{'+' if delta > 0 else '-'}"])

    def set_volume(self, pct):
        pct = max(0, min(150, pct))
        self.log(f"الصوت على {pct}%", f"الصوت بقى {pct} في المية", f"Volume set to {pct} percent")
        if not self.dry and MAC:
            osa(f"set volume output volume {min(pct, 100)} without output muted")
        elif not self.dry:
            _run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"])
            _run(["wpctl", "set-volume", "-l", "1.5", "@DEFAULT_AUDIO_SINK@", f"{pct / 100:.2f}"])

    def mute(self):
        self.log("كتم الصوت", "", "")
        if not self.dry and MAC:
            osa("set volume output muted not (output muted of (get volume settings))")
        elif not self.dry:
            _run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])

    def lock_screen(self):
        self.log("قفل الشاشة", "حاضر، هقفل الشاشة", "Locking the screen")
        if not self.dry:
            _spawn(["pmset", "displaysleepnow"] if MAC else ["loginctl", "lock-session"])

    def launch_app(self, app):
        self.log(f"فتح برنامج: {app['name']}", f"حاضر، بفتحلك {app['name']}", f"Opening {app['name']}")
        if not self.dry:
            _spawn(["open", "-a", app["id"]] if MAC else ["gtk-launch", app["id"]])

    def close_app(self, app):
        self.log(f"قفل برنامج: {app['name']}", f"قفلت {app['name']}", f"Closed {app['name']}")
        if self.dry:
            return
        if MAC:
            osa(f"tell application {quote(app['name'])} to quit")
        elif app.get("bin"):
            _run(["pkill", "-x", app["bin"][:15]])

    def open_project(self, path):
        name = re.sub(r"^[\d\s\-_.]+", "", os.path.basename(path)) or os.path.basename(path)
        self.log(f"فتح مشروع: {os.path.basename(path)}", f"حاضر، بفتح مشروع {name}", f"Opening the {name} project")
        if not self.dry:
            editor = self.cfg.get("editor") or OPEN
            _spawn([editor if shutil.which(editor) else OPEN, path])

    def open_folder(self, path):
        name = re.sub(r"^[\d\s\-_.]+", "", os.path.basename(path)) or os.path.basename(path)
        self.log(f"فتح فولدر: {os.path.basename(path)}", f"فتحت فولدر {name}", f"Opened the {name} folder")
        if not self.dry:
            fm = self.cfg.get("file_manager")
            _spawn([fm if fm and shutil.which(fm) else OPEN, path])

    def play_youtube(self, query):
        import urllib.parse
        import urllib.request
        url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"})
            html = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", "ignore")
            m = re.search(r'"videoId":"([\w-]{11})"', html)
            if m:
                url = f"https://www.youtube.com/watch?v={m.group(1)}"
        except Exception:
            pass
        self.log(f"يوتيوب: {query}", f"حاضر، بشغّلك {query}", f"Playing {query}")
        if not self.dry:
            _spawn([OPEN, url])

    def open_url(self, url):
        self.log(f"فتح: {url}", "حاضر، فتحته", "Opening it")
        if not self.dry:
            _spawn([OPEN, url])
