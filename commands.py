import glob
import os
import re
import urllib.parse

from rapidfuzz import fuzz

TR = {
    "ا": "a", "أ": "a", "إ": "e", "آ": "a", "ب": "b", "ت": "t", "ث": "th", "ج": "g", "ح": "h", "خ": "kh",
    "د": "d", "ذ": "z", "ر": "r", "ز": "z", "س": "s", "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z",
    "ع": "a", "غ": "gh", "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "a",
    "و": "o", "ي": "i", "ى": "a", "ء": "", "ئ": "e", "ؤ": "o", "پ": "p", "ڤ": "v", "گ": "g",
}
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
NUM_WORDS = {"خمس": 5, "خمسه": 5, "عشر": 10, "عشره": 10, "خمستاشر": 15, "عشرين": 20, "تلاتين": 30,
             "ثلاثين": 30, "اربعين": 40, "خمسين": 50, "دقيقه": 60, "دقيقتين": 120}
MARKERS = ("package.json", ".git", "pubspec.yaml", "composer.json", "pyproject.toml", "requirements.txt",
           "manage.py", "go.mod", "Cargo.toml", "artisan", "app.json")
SKIP_DIRS = {"node_modules", "vendor", ".venv", "venv", "build", "dist", "__pycache__", ".next", "android",
             "ios", "storage", "public", "src", "lib", "assets", "test", "tests", "app", "components"}


def norm(s):
    s = s.lower().translate(AR_DIGITS)
    s = re.sub(r"[ً-ْـ]", "", s)
    s = re.sub(r"[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def translit(s):
    return "".join(TR.get(c, c) for c in s)


def skel(s):
    s = re.sub(r"[^a-z0-9]", "", s.lower())
    s = re.sub(r"[aeiouy]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


def has_ar(s):
    return bool(re.search(r"[؀-ۿ]", s))


def match_score(query, name):
    q, n = norm(query), norm(name)
    if not q or not n:
        return 0
    if q == n:
        return 101
    sim = fuzz.ratio if min(len(q), len(n)) < 5 else fuzz.WRatio
    best = sim(q, n)
    if has_ar(q):
        qt = translit(q)
        best = max(best, sim(qt, n) * 0.95)
        sq, sn = skel(qt), skel(n)
        if len(sq) >= 2 and sn:
            best = max(best, fuzz.ratio(sq, sn) * 0.95, fuzz.partial_ratio(sq, sn) * 0.85 if len(sq) >= 4 else 0)
    return best


# ---------------- indexes ----------------
def index_apps_mac():
    apps = []
    for d in ("/Applications", "/Applications/Utilities", "/System/Applications",
              "/System/Applications/Utilities", os.path.expanduser("~/Applications")):
        for f in glob.glob(os.path.join(d, "*.app")):
            name = os.path.basename(f)[:-4]
            apps.append({"id": f, "name": name, "names": [name], "kw": [], "bin": name})
    return apps


def index_apps():
    import sys
    if sys.platform == "darwin":
        return index_apps_mac()
    dirs = [os.path.expanduser("~/.local/share")] + os.environ.get(
        "XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    dirs += ["/var/lib/snapd/desktop", "/var/lib/flatpak/exports/share",
             os.path.expanduser("~/.local/share/flatpak/exports/share")]
    apps, seen = [], set()
    for d in dirs:
        for f in glob.glob(os.path.join(d, "applications", "*.desktop")):
            aid = os.path.basename(f)[:-8]
            if aid in seen:
                continue
            seen.add(aid)
            entry, section = {}, None
            try:
                for line in open(f, encoding="utf-8", errors="ignore"):
                    line = line.strip()
                    if line.startswith("["):
                        section = line
                        continue
                    if section == "[Desktop Entry]" and "=" in line:
                        k, v = line.split("=", 1)
                        entry.setdefault(k.strip(), v.strip())
            except OSError:
                continue
            if entry.get("Type") != "Application" or entry.get("NoDisplay") == "true" or entry.get("Hidden") == "true":
                continue
            exe = [t for t in entry.get("Exec", "").split() if "=" not in t and not t.startswith("%")]
            if exe and exe[0] == "env":
                exe = exe[1:]
            names = {entry.get("Name", ""), entry.get("Name[ar]", ""), entry.get("GenericName", ""), aid,
                     aid.split(".")[-1]}
            kw = {k for k in entry.get("Keywords", "").split(";") if k} | {entry.get("GenericName", "")}
            names.discard(entry.get("GenericName", ""))
            apps.append({"id": aid, "name": entry.get("Name", aid), "names": [n for n in names if n],
                         "kw": [k for k in kw if k],
                         "bin": os.path.basename(exe[0]) if exe else ""})
    return apps


def index_projects(roots, depth):
    out = []
    for root in roots:
        root = os.path.expanduser(root)
        base = root.rstrip("/").count("/")
        for cur, dirs, files in os.walk(root):
            lvl = cur.rstrip("/").count("/") - base
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS] if lvl < depth else []
            if cur == root:
                continue
            name = os.path.basename(cur)
            clean = re.sub(r"^[\d\s\-_.]+", "", name) or name
            is_proj = any(m in files or m in dirs or os.path.exists(os.path.join(cur, m)) for m in MARKERS[:2])
            is_proj = is_proj or any(m in files for m in MARKERS)
            out.append({"name": clean, "path": cur, "proj": is_proj, "depth": lvl})
    return out


# ---------------- parser ----------------
VERBS_OPEN = r"(?:افتح|افتحلي|افتحل|شغل|شغلي|شغللي|شغلل|اعرض|open|run|launch|start)"
VERBS_CLOSE = r"(?:اقفل|اقفلي|قفل|سكر|close|kill|quit)"


def contains(t, words):
    return any(w in t for w in words)


def find_seconds(t, default):
    m = re.search(r"\d+", t)
    if m:
        n = int(m.group())
        return n * 60 if contains(t, ["دقيق", "minute"]) else n
    for w, v in NUM_WORDS.items():
        if re.search(rf"\b{w}\b", t):
            return v
    return default


class CommandRouter:
    def __init__(self, cfg, actions):
        self.cfg = cfg
        self.a = actions
        self.aliases = {norm(k): v for k, v in (cfg.get("aliases") or {}).items()}
        self.sites = {norm(k): v for k, v in (cfg.get("sites") or {}).items()}
        self.apps = index_apps()
        self.projects = index_projects(cfg.get("project_roots") or [], cfg.get("project_depth", 3))
        print(f"[i] {len(self.apps)} برنامج، {len(self.projects)} فولدر/مشروع متفهرسين")

    def strict(self):
        """لو الموديل الذكي جاهز، الأوامر المش متأكدين منها تروحله بدل ما نفتح حاجة غلط."""
        app = getattr(self, "app", None)
        return bool(app and getattr(app, "llm", None) and app.llm.ready)

    def _alias(self, q):
        for k in sorted(self.aliases, key=len, reverse=True):
            if k in q:
                q = q.replace(k, self.aliases[k])
        return q.strip()

    def find_app(self, q):
        q = self._alias(q)
        best = max(((max([match_score(q, n) for n in a["names"]] + [match_score(q, k) * 0.88 for k in a["kw"]]), a)
                    for a in self.apps),
                   key=lambda x: x[0], default=(0, None))
        return best[1] if best[0] >= (90 if self.strict() else 78) else None

    def find_project(self, q, projects_only=True):
        q = self._alias(q)
        scored = []
        for p in self.projects:
            s = match_score(q, p["name"])
            if p["proj"]:
                s += 4
            elif projects_only:
                s -= 6
            s -= p["depth"]
            scored.append((s, p))
        best = max(scored, key=lambda x: x[0], default=(0, None))
        return best[1]["path"] if best[0] >= (82 if self.strict() else 70) else None

    def strip_wake(self, t, wake_words):
        words = t.split()
        ww = [norm(w) for w in wake_words]
        for i, w in enumerate(words[:3]):
            for k in ww:
                kw = k.split()[-1]
                if fuzz.ratio(w, kw) >= 75 or (has_ar(w) != has_ar(kw) and
                                               fuzz.ratio(skel(translit(w)), skel(translit(kw))) >= 80):
                    return " ".join(words[i + 1:]).strip()
        return None

    def handle(self, text):
        self.miss = None
        self.a.reply = {}
        t = norm(text)
        t = re.sub(r"^(يا|لو سمحت|please)\s+", "", t)
        t = re.sub(r"\s+(لو سمحت|please)$", "", t)
        if not t:
            return False
        print(f"[🎤] {text}")
        seek = self.cfg.get("gestures", {}).get("seek_seconds", 10)
        step = self.cfg.get("gestures", {}).get("volume_step", 5)

        if contains(t, ["كليك يمين", "right click", "كلك يمين"]):
            if getattr(self, "app", None) and self.app.mouse:
                self.app.mouse.dev.button("right", True)
                self.app.mouse.dev.button("right", False)
            return self.a.log("كليك يمين", "تمام", "Right click") or True
        if contains(t, ["دبل كليك", "double click"]):
            if getattr(self, "app", None) and self.app.mouse:
                for _ in range(2):
                    self.app.mouse.dev.button("left", True)
                    self.app.mouse.dev.button("left", False)
            return self.a.log("دبل كليك", "تمام", "Double click") or True
        if (contains(t, ["الماوس", "ماوس", "mouse", "الموس", "ماوز", "الماوز", "mous", "maus"])
                or re.search(r"\b(?:ال)?م[او]+ ?ا?[سزص]\b", t)) and getattr(self, "app", None):
            off = contains(t, ["اقفل", "قفل", "وقف", "الغي", "off", "stop", "close"])
            on = contains(t, ["شغل", "شكل", "شرق", "شغال", "افتح", "on", "start", "chug"])
            target = "video" if off else "mouse"
            return self.app.set_mode(target) or True
        if contains(t, ["الصوت", "volume", "صوت"]):
            if contains(t, ["اقصي", "اعلي صوت", "علي الاخر", "فول", "full", "max"]):
                return self.a.set_volume(100) or True
            if contains(t, ["فك الكتم", "unmute", "رجع الصوت"]):
                return self.a.set_volume(50) or True
            n = re.search(r"\d+", t)
            up = contains(t, ["ارفع", "علي", "زود", "up", "louder", "عالي"])
            down = contains(t, ["وطي", "اخفض", "قلل", "نزل", "down", "واطي"])
            if n and not up and not down:
                return self.a.set_volume(int(n.group())) or True
            amount = int(n.group()) if n else (step * 2 if not contains(t, ["شويه", "حبه"]) else step)
            if up:
                return self.a.volume(amount) or True
            if down:
                return self.a.volume(-amount) or True
        if contains(t, ["نص الصوت", "half volume"]):
            return self.a.set_volume(50) or True
        if contains(t, ["اكتم", "mute", "اسكت", "اقفل الصوت"]):
            return self.a.mute() or True
        if contains(t, ["الشريحه الجايه", "السلايد الجاي", "السلايد اللي بعد", "الشريحه اللي بعد", "next slide",
                        "الصفحه الجايه", "اللي بعده"]):
            return self.a.next_slide() or True
        if contains(t, ["الشريحه اللي فاتت", "السلايد اللي فات", "الشريحه اللي قبل", "السلايد اللي قبل",
                        "previous slide", "اللي قبله"]):
            return self.a.prev_slide() or True
        if contains(t, ["ابدا العرض", "شغل العرض", "start presentation", "start slideshow"]):
            return self.a.start_show() or True
        if contains(t, ["اخرج من العرض", "اقفل العرض", "end presentation", "exit presentation"]):
            return self.a.end_show() or True
        if contains(t, ["اقفل الشاشه", "lock screen", "قفل الجهاز"]):
            return self.a.lock_screen() or True
        if re.match(r"^(وقف|استوب|pause|stop)\b", t):
            return self.a.pause() or True
        if re.match(r"^(كمل|play|resume)\b", t) or contains(t, ["شغل الفيديو", "كمل الفيديو", "شغل الاغنيه"]):
            return self.a.play() or True
        if re.match(r"^(قدم|اقدم|forward|skip)\b", t):
            return self.a.seek(find_seconds(t, seek)) or True
        if re.match(r"^(رجع|ارجع|back|rewind)\b", t):
            return self.a.seek(-find_seconds(t, seek)) or True

        m = re.match(r"^(?:ابحث|دور|سيرش|search|google)\s+(?:عن|علي|for)?\s*(.+)", t)
        if m:
            return self.a.open_url(self.cfg.get("search_url", "https://www.google.com/search?q=")
                                   + urllib.parse.quote(m.group(1))) or True

        m = re.match(rf"^{VERBS_CLOSE}\s+(?:لي\s+)?(?:برنامج\s+)?(.+)", t)
        if m:
            app = self.find_app(m.group(1))
            if app:
                return self.a.close_app(app) or True
            print(f"  ✗ مش لاقي برنامج اسمه: {m.group(1)}")
            self.miss = m.group(1)
            return False

        m = re.match(rf"^{VERBS_OPEN}\s+(?:لي\s+)?(.+)", t)
        if m:
            target = m.group(1).strip()
            kind = None
            km = re.match(r"^(ال)?(مشروع|بروجكت|project)\s+(.+)", target)
            if km:
                kind, target = "project", km.group(3)
            km = re.match(r"^(ال)?(فولدر|مجلد|folder)\s+(.+)", target)
            if km:
                kind, target = "folder", km.group(3)
            km = re.match(r"^(ال)?(برنامج|ابلكيشن|تطبيق|app)\s+(.+)", target)
            if km:
                kind, target = "app", km.group(3)
            target = re.sub(r"^(موقع|website)\s+", "", target)

            if kind is None:
                for k, url in self.sites.items():
                    if fuzz.ratio(target, k) >= 85 or target == k:
                        return self.a.open_url(url) or True
            if kind in (None, "app"):
                app = self.find_app(target)
                if app:
                    return self.a.launch_app(app) or True
            if kind in ("project", "folder") or (kind is None and not self.strict()):
                path = self.find_project(target, projects_only=kind != "folder")
                if path:
                    return (self.a.open_folder(path) if kind == "folder" else self.a.open_project(path)) or True
            print(f"  ✗ مش لاقي: {target}")
            self.miss = target
            return False

        print("  ✗ أمر مش مفهوم")
        return False
