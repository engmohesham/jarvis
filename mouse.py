import math
import time

try:
    from evdev import AbsInfo, UInput, ecodes as e
except Exception:
    UInput = None

RANGE = 65535


class OneEuro:
    """فلتر بينعّم الرعشة وانت ثابت، ومن غير تأخير وانت بتتحرك بسرعة."""

    def __init__(self, min_cutoff=1.2, beta=0.02, d_cutoff=1.0):
        self.mc, self.beta, self.dc = min_cutoff, beta, d_cutoff
        self.x = self.dx = self.t = None

    @staticmethod
    def _a(cutoff, dt):
        r = 2 * math.pi * cutoff * dt
        return r / (r + 1)

    def __call__(self, x, t):
        if self.x is None:
            self.x, self.dx, self.t = x, 0.0, t
            return x
        dt = max(t - self.t, 1e-3)
        dx = (x - self.x) / dt
        self.dx += self._a(self.dc, dt) * (dx - self.dx)
        cutoff = self.mc + self.beta * abs(self.dx)
        self.x += self._a(cutoff, dt) * (x - self.x)
        self.t = t
        return self.x

    def reset(self):
        self.x = None


class MacMouse:
    def __init__(self):
        from pynput.mouse import Button, Controller
        self.m, self.B = Controller(), Button

    def move(self, x, y):
        pass

    def move_rel(self, dx, dy):
        if dx or dy:
            self.m.move(int(dx), int(dy))

    def button(self, btn, down):
        b = self.B.left if btn == "left" else self.B.right
        (self.m.press if down else self.m.release)(b)

    def scroll(self, n):
        if n:
            self.m.scroll(0, n)


class VirtualMouse:
    def __new__(cls, dry=False, relative=True):
        import sys
        if sys.platform == "darwin" and not dry:
            try:
                return MacMouse()
            except Exception as ex:
                print(f"[!] الماوس مش متاح: {ex}")
        return super().__new__(cls)

    def __init__(self, dry=False, relative=True):
        self.ui = None
        self.relative = relative
        if dry or not UInput:
            return
        try:
            caps = {e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
                    e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL] if relative else [e.REL_WHEEL, e.REL_HWHEEL]}
            if not relative:
                caps[e.EV_ABS] = [(e.ABS_X, AbsInfo(0, 0, RANGE, 0, 0, 0)), (e.ABS_Y, AbsInfo(0, 0, RANGE, 0, 0, 0))]
            self.ui = UInput(caps, name="jarvis-air-mouse")
            time.sleep(0.3)
        except Exception as ex:
            print(f"[!] الماوس الوهمي مش متاح: {ex}")

    def move(self, x, y):
        if self.ui:
            self.ui.write(e.EV_ABS, e.ABS_X, int(min(max(x, 0), 1) * RANGE))
            self.ui.write(e.EV_ABS, e.ABS_Y, int(min(max(y, 0), 1) * RANGE))
            self.ui.syn()

    def move_rel(self, dx, dy):
        if self.ui and (dx or dy):
            self.ui.write(e.EV_REL, e.REL_X, int(dx))
            self.ui.write(e.EV_REL, e.REL_Y, int(dy))
            self.ui.syn()

    def button(self, btn, down):
        if self.ui:
            self.ui.write(e.EV_KEY, {"left": e.BTN_LEFT, "right": e.BTN_RIGHT}[btn], 1 if down else 0)
            self.ui.syn()

    def scroll(self, n):
        if self.ui and n:
            self.ui.write(e.EV_REL, e.REL_WHEEL, n)
            self.ui.syn()


def _d(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


class AirMouse:
    """
    ☝️ صباع السبابة بس = الماوس يتحرك (باقي الصوابع بتتجاهل)
    🤏 إبهام + سبابة = كليك شمال (اقرص وحرّك = سحب، قرصتين بسرعة = دبل كليك)
    ✌️ صباعين وحرّكهم فوق/تحت = سكرول (الكليك مقفول وانت بتعمل سكرول)
    ✊ قبضة = الماوس يقف (ترجّع إيدك لنص الكادر من غير ما يتحرك)

    كل حالة لازم تثبت كام فريم ورا بعض قبل ما تتنفذ، عشان رعشة الصوابع وانت بتحرّك متعملش كليك أو سكرول بالغلط.
    """

    def __init__(self, cfg, dry=False):
        from collections import deque
        self.cfg = cfg
        self.relative = cfg.get("relative", True)
        self.dev = VirtualMouse(dry, self.relative)
        self.prev = None
        self.acc = [0.0, 0.0]
        mc, beta = cfg.get("smoothing", 1.2), cfg.get("responsiveness", 0.02)
        self.fx, self.fy = OneEuro(mc, beta), OneEuro(mc, beta)
        self.hist = deque(maxlen=cfg.get("stable_frames", 5))
        self.mode = "idle"
        self.left = False
        self.right_since = None
        self.right_done = False
        self.freeze_until = 0
        self.no_click_until = 0
        self.scroll_y = None
        self.scrolling = False
        self.state = "-"
        self.pos = (0.5, 0.5)

    def area(self):
        return self.cfg.get("area", [0.2, 0.15, 0.8, 0.7])

    def release(self):
        if self.left:
            self.dev.button("left", False)
        self.left = False
        self.right_since, self.right_done = None, False
        self.scroll_y, self.scrolling = None, False
        self.hist.clear()
        self.mode = "idle"
        self.prev = None
        self.fx.reset()
        self.fy.reset()

    def _raw(self, lm):
        """4 أشكال بس، والإبهام مش بيتحسب غير في القرصة. أي شكل تاني = مفيش حاجة بتحصل."""
        palm = _d(lm[0], lm[9]) or 1e-6
        ext = [_d(lm[tp], lm[0]) > _d(lm[pp], lm[0]) * 1.05 for tp, pp in ((8, 6), (12, 10), (16, 14), (20, 18))]
        pin = _d(lm[4], lm[8]) / palm
        down_t, up_t = self.cfg.get("pinch_down", 0.28), self.cfg.get("pinch_up", 0.42)
        index_out = _d(lm[8], lm[0]) > palm * 0.95
        if index_out and (pin < down_t or (self.left and pin < up_t)):
            return "pinch"
        if not any(ext):
            return "fist"
        if ext == [True, True, False, False]:
            return "scroll"
        if ext[0] and not ext[2] and not ext[3]:
            return "move"
        return "idle"

    def update(self, lm, t):
        if self.cfg.get("click_only", True):
            return self._click_only(lm, t)
        raw = self._raw(lm)
        self.hist.append(raw)
        need = self.hist.maxlen - 1
        cand = max(set(self.hist), key=self.hist.count)
        if raw in ("scroll", "fist"):
            self.no_click_until = t + self.cfg.get("after_scroll_block", 0.35)
        if cand != self.mode and self.hist.count(cand) >= need and not (cand == "pinch" and t < self.no_click_until):
            self.mode = cand
            self.fx.reset()
            self.fy.reset()
            self.prev = None
        mode = self.mode

        if mode != "pinch" and self.left:
            self.left, self.freeze_until = False, t + 0.12
            self.dev.button("left", False)
        if mode != "scroll":
            self.scroll_y, self.scrolling = None, False

        if mode in ("fist", "idle"):
            self.state = "PAUSED" if mode == "fist" else "-"
            self.prev = None
            return
        if mode == "scroll":
            if raw != "scroll":
                self.scroll_y, self.scrolling = None, False
                self.state = "SCROLL"
                return
            y = (lm[8].y + lm[12].y) / 2
            if self.scroll_y is None:
                self.scroll_y, self.scroll_acc, self.scroll_t = y, 0.0, t
            dz = self.cfg.get("scroll_deadzone", 0.04)
            off = self.scroll_y - y
            dt = t - self.scroll_t
            self.scroll_t = t
            if abs(off) > dz:
                rate = (abs(off) - dz) * self.cfg.get("scroll_speed", 120)
                self.scroll_acc += rate * dt * (1 if off > 0 else -1)
                n = int(self.scroll_acc)
                if n:
                    self.scroll_acc -= n
                    self.dev.scroll(-n if self.cfg.get("scroll_invert", True) else n)
                self.scrolling = True
            else:
                self.scroll_acc = 0.0
            self.state = "SCROLL"
            return
        if mode == "pinch" and not self.left:
            self.left, self.freeze_until = True, t + 0.15
            self.dev.button("left", True)
        if raw != mode:
            self.prev = None
            self.state = "..."
            return
        if self.relative:
            self._move_relative(lm, t)
        else:
            x0, y0, x1, y1 = self.area()
            p = lm[5]
            sx = self.fx((p.x - x0) / (x1 - x0), t)
            sy = self.fy((p.y - y0) / (y1 - y0), t)
            if t >= self.freeze_until:
                self.pos = (min(max(sx, 0), 1), min(max(sy, 0), 1))
                self.dev.move(*self.pos)
        self.state = "DRAG/CLICK" if self.left else "MOVE"

    def _click_only(self, lm, t):
        """الماوس بتاعك العادي بيحرّك المؤشر، والقرصة 🤏 = كليك واحد بس. مفيش حركة ولا سكرول ولا سحب."""
        palm = _d(lm[0], lm[9]) or 1e-6
        pin = _d(lm[4], lm[8]) / palm
        index_out = _d(lm[8], lm[0]) > palm * 0.95
        down_t, up_t = self.cfg.get("pinch_down", 0.22), self.cfg.get("pinch_up", 0.42)
        if not hasattr(self, "c_on"):
            self.c_on, self.c_since, self.c_last = False, None, 0
        if not self.c_on:
            if index_out and pin < down_t:
                if self.c_since is None:
                    self.c_since = t
                elif t - self.c_since >= self.cfg.get("click_hold", 0.15) and t - self.c_last > self.cfg.get(
                        "click_cooldown", 0.5):
                    self.c_on, self.c_last = True, t
                    self.dev.button("left", True)
                    self.dev.button("left", False)
                    self.state = "CLICK!"
                    return
            else:
                self.c_since = None
            self.state = "pinch = click"
        elif pin > up_t:
            self.c_on, self.c_since = False, None
            self.state = "pinch = click"

    def _move_relative(self, lm, t):
        """زي التاتش باد: الماوس بيتحرك بقد حركة صباعك (مش مربوط بمكان في الكادر).
        حركة بطيئة = دقيقة، حركة سريعة = يروح بعيد. القبضة ✊ = ترفع إيدك من التاتش باد وترجّعها."""
        if self.left:
            tx, ty = (lm[4].x + lm[8].x) / 2, (lm[4].y + lm[8].y) / 2
        else:
            tx, ty = lm[8].x, lm[8].y
        x, y = self.fx(tx, t), self.fy(ty, t)
        if self.prev is None or t < self.freeze_until:
            self.prev = (x, y, t)
            return
        px, py, pt = self.prev
        self.prev = (x, y, t)
        dx, dy, dt = x - px, y - py, max(t - pt, 1e-3)
        speed = math.hypot(dx, dy) / dt
        if math.hypot(dx, dy) < self.cfg.get("deadband", 0.0012):
            return
        gain = self.cfg.get("speed", 1.6) * (1 + self.cfg.get("acceleration", 1.8) * speed)
        palm = _d(lm[0], lm[9]) or 1e-6
        if not self.left and _d(lm[4], lm[8]) / palm < 0.5:
            gain *= 0.4
        sw, sh = self.cfg.get("screen", [1920, 1080])
        self.acc[0] += dx * sw * gain
        self.acc[1] += dy * sh * gain * (sw / sh) * 0.75
        mx, my = int(self.acc[0]), int(self.acc[1])
        self.acc[0] -= mx
        self.acc[1] -= my
        self.dev.move_rel(mx, my)
        self.pos = (min(max(self.pos[0] + mx / sw, 0), 1), min(max(self.pos[1] + my / sh, 0), 1))
