import os
import shutil
import subprocess
import sys

MAC = sys.platform == "darwin"
OPEN = "open" if MAC else "xdg-open"


def spawn(cmd):
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def osa(script, timeout=3):
    try:
        return subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""


def notify(msg):
    if MAC:
        spawn(["osascript", "-e", f'display notification {quote(msg)} with title "Jarvis"'])
    elif shutil.which("notify-send"):
        spawn(["notify-send", "-a", "Jarvis", "-t", "1500", "Jarvis", msg])


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def beep():
    if MAC:
        spawn(["afplay", "/System/Library/Sounds/Tink.aiff"])
        return
    f = "/usr/share/sounds/freedesktop/stereo/message.oga"
    if os.path.exists(f) and shutil.which("paplay"):
        spawn(["paplay", f])


def play_file(path):
    for cmd in (["afplay", path], ["mpv", "--no-video", "--really-quiet", path],
                ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    return False


def say_offline(text):
    cmd = ["say", text] if MAC else ["spd-say", "-w", "-l", "en", text]
    if shutil.which(cmd[0]):
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
