class WindowControl:
    """
    🤏 قرصة قصيرة            = تشغيل/إيقاف (زي الأول)
    🤏 قرصة طويلة + حرّك      = امسك النافذة: يمين/شمال = نص الشاشة، فوق = تكبير، تحت = ترجيع/تصغير
    ✌️ صباعين وحرّك يمين/شمال = Alt+Tab بين البرامج (Alt فاضل مضغوط لحد ما تغيّر الإشارة)
    ☝️ صباع واحد وحرّك        = التاب الجاية / اللي قبلها في البرنامج اللي قدامك (Ctrl+Tab)
    """

    def __init__(self, cfg, actions, emit):
        self.a, self.emit = actions, emit
        self.grab_hold = cfg.get("grab_hold", 0.6)
        self.grab_step = cfg.get("grab_step", 0.08)
        self.app_step = cfg.get("app_step", 0.08)
        self.tab_step = cfg.get("tab_step", 0.09)
        self.grace = 0.3
        self.pinch_start = None
        self.grab = False
        self.alt = False
        self.ref = {"peace": None, "point": None}
        self.seen = {"peace": 0, "point": 0}
        self.busy_until = 0
        self.state = ""

    def busy(self, t):
        return self.grab or self.alt or t < self.busy_until

    def release(self):
        if self.alt:
            self.a.hold("alt", False)
            self.alt = False
        self.grab = False
        self.pinch_start = None
        self.ref = {"peace": None, "point": None}

    def _pinch(self, g, x, y, t):
        if g == "pinch":
            if self.pinch_start is None:
                self.pinch_start, self.px, self.py = t, x, y
            if not self.grab and t - self.pinch_start >= self.grab_hold:
                if abs(x - self.px) < 0.07 and abs(y - self.py) < 0.07:
                    self.grab, self.gx, self.gy = True, x, y
                    self.done_dirs = set()
                    self.a.log("مسكت النافذة ✊ حرّك يمين/شمال/فوق/تحت")
                else:
                    self.pinch_start, self.px, self.py = t, x, y
            if self.grab:
                dx, dy = x - self.gx, y - self.gy
                d = None
                if abs(dx) > self.grab_step and abs(dx) > abs(dy):
                    d = "right" if dx > 0 else "left"
                elif abs(dy) > self.grab_step:
                    d = "up" if dy < 0 else "down"
                if d and d not in self.done_dirs:
                    self.a.log({"right": "النافذة يمين", "left": "النافذة شمال", "up": "تكبير النافذة",
                                "down": "ترجيع النافذة"}[d])
                    self.a.key("super", d)
                    opposite = {"right": "left", "left": "right", "up": "down", "down": "up"}[d]
                    self.done_dirs = {d}
                    self.done_dirs.discard(opposite)
                if d:
                    self.gx, self.gy = x, y
                self.state = "WINDOW GRAB"
            return True
        if self.pinch_start is not None:
            if self.grab:
                self.a.log("سبت النافذة")
                self.busy_until = t + 0.8
            elif t - self.pinch_start < self.grab_hold:
                self.emit("pinch")
            self.pinch_start, self.grab = None, False
        return False

    def _slide(self, kind, g, x, t):
        if g == kind:
            self.seen[kind] = t
            if self.ref[kind] is None:
                self.ref[kind] = x
            step = self.app_step if kind == "peace" else self.tab_step
            n = int((x - self.ref[kind]) / step)
            if n:
                if kind == "peace" and not self.alt:
                    self.a.hold("alt", True)
                    self.alt = True
                for _ in range(abs(n)):
                    if kind == "peace":
                        self.a.key("shift", "tab") if n < 0 else self.a.key("tab")
                    else:
                        self.a.key("ctrl", "shift", "tab") if n < 0 else self.a.key("ctrl", "tab")
                self.ref[kind] += n * step
                self.busy_until = t + 1.0
                if kind == "point":
                    self.a.log("التاب " + ("اللي قبلها" if n < 0 else "الجاية"))
            if self.alt or t < self.busy_until:
                self.state = "ALT+TAB" if kind == "peace" else "TABS"
            return
        if t - self.seen[kind] > self.grace:
            self.ref[kind] = None
            if kind == "peace" and self.alt:
                self.a.hold("alt", False)
                self.alt = False
                self.a.log("غيّرت البرنامج")
                self.busy_until = t + 0.8

    def update(self, lm, g, t):
        x, y = lm[9].x, lm[9].y
        self.state = ""
        if self._pinch(g, x, y, t):
            return
        self._slide("peace", g, x, t)
        self._slide("point", g, x, t)
