import argparse
import os
import sys
import time

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("HF_HOME", os.path.join(HERE, "models"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from actions import Actions  # noqa: E402
from commands import CommandRouter, norm  # noqa: E402
from speaker import Speaker, is_ar  # noqa: E402
from random import choice as random_pick  # noqa: E402

LABELS = {"pinch": "PINCH", "point_right": "POINT RIGHT", "point_left": "POINT LEFT", "palm": "PALM", "fist": "FIST", "point": "POINT", "peace": "PEACE",
          "thumbs_up": "THUMB UP", "thumbs_down": "THUMB DOWN"}


class App:
    def __init__(self, cfg, dry=False):
        self.cfg = cfg
        self.a = Actions(cfg, dry=dry)
        self.router = CommandRouter(cfg, self.a)
        self.mode = cfg.get("default_mode", "mouse")
        self.last = ""
        self.voice = None
        self.last_t = 0
        self.armed_until = 0
        self.mouse = None
        self.router.app = self
        self.llm = None
        self.speaker = Speaker(cfg.get("tts", {}) if not dry else {"enabled": False}, os.path.join(HERE, "models", "tts"))
        self.faceid_ready = False
        self.owner_seen = 0
        self.ht = None

    NOISE = {"شكرا للمشاهده", "اشتركوا في القناه", "thank you", "thanks for watching", "you", "bye", "موسيقي",
             "ترجمه نانسي قنقر", "شكرا"}

    def say(self, ar, en):
        lang = self.cfg.get("tts", {}).get("language", "en")
        self.speaker.say(en if lang == "en" else ar, lang)

    def on_text(self, text, require_wake):
        t0 = time.time()
        t = norm(text)
        if not t or t in self.NOISE or len(t) < 2:
            return
        stripped = self.router.strip_wake(t, self.cfg["voice"].get("wake_words", []))
        called = stripped is not None or not require_wake
        if stripped == "":
            self.speaker.say(random_pick(["Yes?", "I'm listening.", "Go ahead."]), "en")
            self.voice.trigger()
            return
        if require_wake and stripped is None and self.cfg["voice"].get("require_wake", False):
            return
        t = stripped if stripped is not None else t
        self.last = f"voice: {text}"
        ok = self.router.handle(t)
        if ok:
            if called:
                self.say(self.a.reply.get("ar") or "تمام", self.a.reply.get("en") or "Done")
            print(f"  ⏱ {time.time() - t0:.1f}s")
            return
        if self.llm and self.llm.ready:
            self.ask_llm(t, "en", talk=called)
            print(f"  ⏱ {time.time() - t0:.1f}s")
            return
        if called:
            if self.router.miss:
                self.say(f"مش لاقي {self.router.miss}", f"I couldn't find {self.router.miss}")
            else:
                self.say("مش فاهمك، قول تاني", "Sorry, I didn't catch that")

    def ask_llm(self, t, lang, talk=True):
        print("  🤖 بفكر...")
        rl = self.cfg.get("llm", {}).get("reply_language", "en")
        lang = lang if rl == "auto" else rl
        data = self.llm.ask(t, lang=lang, max_tokens=150 if talk else 60)
        if not data:
            if not talk:
                return
            return self.speaker.say("معلش، مخي هنج ثانية. قول تاني؟" if lang == "ar" else "Sorry, I blanked. Say again?",
                                    lang)
        act, target, val = data.get("action", "chat"), (data.get("target") or "").strip(), data.get("value")
        reply = (data.get("reply") or "").strip()
        print(f"  🤖 {act} {target} {val if val is not None else ''}")
        r, a = self.router, self.a
        a.reply = {}
        done = True
        try:
            val = float(val) if val is not None else None
        except (TypeError, ValueError):
            val = None
        if act == "chat":
            if not talk:
                print("  (كلام عادي من غير نداء — اتجاهل)")
                return
            return self.speaker.say(reply or ("تمام" if lang == "ar" else "Okay"), lang)
        elif act in ("open_app", "close_app"):
            app = r.find_app(target)
            if app:
                a.launch_app(app) if act == "open_app" else a.close_app(app)
            elif act == "open_app" and r.find_project(target):
                a.open_project(r.find_project(target))
            else:
                done = False
        elif act in ("open_project", "open_folder"):
            path = r.find_project(target, projects_only=act == "open_project")
            if path:
                a.open_project(path) if act == "open_project" else a.open_folder(path)
            else:
                done = False
        elif act == "open_url" and target:
            a.open_url(target if target.startswith("http") else "https://" + target)
        elif act == "search" and target:
            import urllib.parse
            a.open_url(self.cfg.get("search_url", "https://www.google.com/search?q=") + urllib.parse.quote(target))
        elif act == "play_youtube" and target:
            a.play_youtube(target)
        elif act == "volume_set" and val is not None:
            a.set_volume(int(val))
        elif act == "volume_up":
            a.volume(int(val or 10))
        elif act == "volume_down":
            a.volume(-int(val or 10))
        elif act == "mute":
            a.mute()
        elif act == "play":
            a.play()
        elif act == "pause":
            a.pause()
        elif act == "seek":
            a.seek(int(val or 10))
        elif act == "next_slide":
            a.next_slide()
        elif act == "prev_slide":
            a.prev_slide()
        elif act in ("next_tab", "prev_tab"):
            a.key("ctrl", "shift", "tab") if act == "prev_tab" else a.key("ctrl", "tab")
        elif act == "switch_app":
            a.key("alt", "tab")
        elif act in ("mouse_on", "mouse_off"):
            self.set_mode("mouse" if act == "mouse_on" else "video")
        elif act == "lock_screen":
            a.lock_screen()
        else:
            done = False
        if not talk:
            return
        if not done:
            return self.speaker.say(f"مش لاقي {target}" if lang == "ar" else f"I couldn't find {target}", lang)
        msg = a.reply.get(lang) or reply or ("تمام" if lang == "ar" else "Done")
        self.speaker.say(msg, lang)

    def armed(self):
        return (self.mode == "mouse" or not self.cfg["gestures"].get("require_arm", True)
                or time.time() < self.armed_until)

    def set_mode(self, m):
        if self.mode == "mouse" and m != "mouse" and self.mouse:
            self.mouse.release()
        if getattr(self, "wc", None):
            self.wc.release()
        self.mode = m
        names = {"video": "حركة الإيد ✋ (👍 للماوس)", "slides": "برزنتيشن", "mouse": "ماوس 🖱️ (👍 لحركة الإيد)"}
        say = {"video": ("وضع حركة الإيد", "Hand gestures"), "slides": ("وضع البرزنتيشن", "Presentation mode"),
               "mouse": ("الماوس", "Mouse mode")}[m]
        self.a.log(f"الوضع: {names[m]}", *say)

    def gesture(self, ev):
        g = self.cfg["gestures"]
        video = self.mode == "video"
        if ev not in ("lock", "unlock") and self.ht and self.ht.locked and ev != "eyes_closed":
            return
        if ev in ("lock", "unlock") and self.mode == "mouse":
            self.ht.locked = False
            return
        if ev in ("lock", "unlock"):
            self.a.log("الإشارات متوقفة 🔒 (قبضة تاني للفتح)" if ev == "lock" else "الإشارات شغالة 🔓")
            return
        if ev == "thumbs_up":
            if time.time() - getattr(self, "mode_t", 0) > 1.5:
                self.mode_t = time.time()
                self.set_mode("video" if self.mode == "mouse" else "mouse")
            return
        if not self.armed():
            if ev == "palm":
                self.armed_until = time.time() + g.get("arm_timeout", 6)
                from voice import beep
                beep()
                self.a.log("الإشارات اتفعّلت ✋")
            return
        if ev not in ("lock", "unlock"):
            self.armed_until = time.time() + g.get("arm_timeout", 6)
        if ev == "peace" and self.last == "gesture: peace" and time.time() - self.last_t < 1.5:
            return
        if self.mode == "mouse":
            return
        self.last, self.last_t = f"gesture: {ev}", time.time()
        print(f"[✋] {ev} ({self.mode})")
        if ev == "palm":
            self.a.play_pause() if video else self.a.blank()
        elif ev == "pinch":
            self.a.play_pause() if video else (self.a.log("Space"), self.a.key("space"))
        elif ev == "nod":
            self.a.play_pause() if video else self.a.next_slide()
        elif ev == "tilt_right":
            self.a.volume(g["volume_step"])
        elif ev == "tilt_left":
            self.a.volume(-g["volume_step"])
        elif ev == "kiss":
            self.a.mute()
        elif ev == "smile":
            self.gesture("peace")
        elif ev == "eyes_closed":
            self.ht.locked = not self.ht.locked
            self.gesture("lock" if self.ht.locked else "unlock")
        elif ev in ("swipe_right", "head_right", "point_right"):
            self.a.seek(g["seek_seconds"]) if video else self.a.next_slide()
        elif ev in ("swipe_left", "head_left", "point_left"):
            self.a.seek(-g["seek_seconds"]) if video else self.a.prev_slide()
        elif ev == "thumbs_up":
            self.a.volume(g["volume_step"])
        elif ev == "thumbs_down":
            self.a.volume(-g["volume_step"])
        elif ev == "peace":
            pass
        elif ev in ("lock", "unlock"):
            self.a.log("الإشارات متوقفة 🔒" if ev == "lock" else "الإشارات شغالة 🔓")

    def pick_hand(self, res, me, shape):
        """يرفض الإيد الوهمية: ثقة قليلة، أو صغيرة جدًا مقارنة بوشك، أو بعيدة عنك."""
        if not res.multi_hand_landmarks:
            return None
        import math
        gc = self.cfg["gestures"]
        h, w = shape[:2]
        best, best_size = None, 0
        for lm, hd in zip(res.multi_hand_landmarks, res.multi_handedness):
            if hd.classification[0].score < gc.get("hand_confidence", 0.75):
                continue
            p = lm.landmark
            size = math.hypot((p[0].x - p[9].x) * w, (p[0].y - p[9].y) * h)
            if size < h * 0.06:
                continue
            if me is not None:
                f = me.landmark
                face_w = math.hypot((f[234].x - f[454].x) * w, (f[234].y - f[454].y) * h)
                if size < face_w * gc.get("hand_face_ratio", 0.35):
                    continue
                if abs(p[9].x - f[1].x) * w > face_w * 4:
                    continue
            if size > best_size:
                best, best_size = lm, size
        return best

    def run(self, use_voice=True):
        import cv2
        import mediapipe as mp
        from faceid import FaceID
        from gestures import FaceTracker, HandTracker

        if self.cfg.get("llm", {}).get("enabled", True):
            from llm import LocalLLM
            self.llm = LocalLLM(self.cfg.get("llm", {}))
        if use_voice and self.cfg["voice"].get("enabled", True):
            from voice import Voice
            self.voice = Voice(self.cfg["voice"], self.on_text, os.path.join(HERE, "models"))
            self.voice.speaker = self.speaker
            words = list((self.cfg.get("aliases") or {}).keys())
            from voice import PROMPT
            self.voice.prompt = PROMPT + " " + "، ".join(words)
            self.voice.start()

        c = self.cfg["camera"]
        cap = cv2.VideoCapture(c.get("index", 0), cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, c.get("width", 640))
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, c.get("height", 480))
        if not cap.isOpened():
            sys.exit("[✗] الكاميرا مش بتفتح — غيّر camera.index في config.yaml")

        gc = self.cfg["gestures"]
        import hands as hands_mod
        hands = hands_mod.create(os.path.join(HERE, "models"), gc)
        hand_streak = 0
        from mouse import AirMouse
        self.mouse = AirMouse(self.cfg.get("mouse", {}), dry=self.a.dry)
        from wincontrol import WindowControl
        self.wc = WindowControl(self.cfg.get("windows", {}), self.a, self.gesture)
        fc = self.cfg["face"]
        face_on = fc.get("enabled", False)
        fm = mp.solutions.face_mesh
        face = None
        if face_on:
            from types import SimpleNamespace
            from mediapipe.tasks.python import BaseOptions, vision
            face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=os.path.join(HERE, "models", "face_landmarker.task")),
                running_mode=vision.RunningMode.VIDEO, num_faces=3, output_face_blendshapes=True,
                min_face_detection_confidence=0.5, min_tracking_confidence=0.5))
        last_ts, smooth = 0, []
        ht, ft = HandTracker(self.cfg["gestures"]), FaceTracker(fc)
        self.ht = ht
        fid = FaceID(os.path.join(HERE, "models"), fc.get("match_threshold", 0.40))
        owner_only = fc.get("owner_only", True) and fid.ready
        self.faceid_ready = fid.ready
        if fc.get("owner_only", True) and not fid.ready:
            print("[!] وشك مش متسجل — شغّل ./run.sh --enroll عشان يستجيب ليك انت بس")
        draw, conns = mp.solutions.drawing_utils, mp.solutions.hands.HAND_CONNECTIONS
        import draw as gfx
        mesh_a, line_a = fc.get("mesh_opacity", 0.18), fc.get("lines_opacity", 0.5)
        face_owner, frame_i = [], 0
        show = c.get("show_window", True)
        print("[i] شغال. q/Esc = خروج | a = تفعيل | o = ماوس | p = إيقاف مؤقت | v = اسمع أمر | m = غيّر الوضع")

        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            if c.get("mirror", True):
                frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            now = time.time()
            g, frame_i, yaw = None, frame_i + 1, None
            faces, me = [], None
            if face:
                last_ts = max(last_ts + 1, int(time.monotonic() * 1000))
                fr = face.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last_ts)
                faces = [SimpleNamespace(landmark=l, bs={c.category_name: c.score for c in b})
                         for l, b in zip(fr.face_landmarks, fr.face_blendshapes or [[]] * len(fr.face_landmarks))]
                if len(faces) != len(face_owner) or frame_i % 6 == 0:
                    raw = [fid.score(frame, f.landmark) for f in faces]
                    if len(smooth) != len(raw):
                        smooth = list(raw)
                    smooth = [r if (r is None or o is None) else o * 0.6 + r * 0.4 for r, o in zip(raw, smooth)]
                    face_owner = [(sc is None or sc >= fid.thr, sc) for sc in smooth]
                me = next((f for f, (ok_, _) in zip(faces, face_owner) if ok_), None)
                if me is not None:
                    self.owner_seen = now
                    for ev in ft.update(me.landmark, now, me.bs):
                        self.gesture(ev)
                    yaw = ft.info.get("yaw")
                if show:
                    for f, (ok_, sc) in zip(faces, face_owner):
                        dim = 1.0 if ok_ else 0.45
                        if mesh_a > 0:
                            gfx.connections(frame, f.landmark, fm.FACEMESH_TESSELATION, 1, dim, alpha=mesh_a)
                        gfx.connections(frame, f.landmark, fm.FACEMESH_CONTOURS, 1, dim, 0.6, alpha=line_a)
                        gfx.connections(frame, f.landmark, fm.FACEMESH_IRISES, 1, dim, 1.2, alpha=line_a)
                        top = f.landmark[10]
                        tag = ("YOU" if ok_ else "UNKNOWN") + (f"  {sc * 100:.0f}%" if sc is not None else "")
                        gfx.badge(frame, tag, (int(top.x * frame.shape[1]), int(top.y * frame.shape[0]) - 18), ok_)
            allowed = not owner_only or now - self.owner_seen < 1.5
            res = hands.process(rgb)
            lm = self.pick_hand(res, me, frame.shape)
            hand_streak = hand_streak + 1 if lm else 0
            if lm and hand_streak >= gc.get("hand_min_frames", 4) and gc.get("enabled", True) and allowed:
                g, ev = ht.update(lm.landmark, now, getattr(lm, "ml", None))
                if self.mode == "mouse":
                    ht.locked = False
                    self.mouse.update(lm.landmark, now)
                elif self.armed() and not ht.locked and self.cfg.get("windows", {}).get("enabled", True):
                    self.wc.update(lm.landmark, g, now)
                if self.armed():
                    self.armed_until = max(self.armed_until, now + 2)
                if ev == "pinch" or (ev and self.wc.busy(now) and ev not in ("lock", "unlock")):
                    ev = None
                if ev:
                    self.gesture(ev)
                if show:
                    gfx.hand(frame, lm.landmark, conns, self.cfg["gestures"].get("hand_opacity", 0.7))
                    c9 = lm.landmark[9]
                    gfx.ring(frame, (int(c9.x * frame.shape[1]), int(c9.y * frame.shape[0])), ht.progress,
                             LABELS.get(g, ""))
            else:
                ht.reset()
                if self.mouse:
                    self.mouse.release()
                    self.wc.release()

            if show and self.mode != "mouse" and self.wc.state:
                gfx.badge(frame, self.wc.state, (frame.shape[1] // 2, frame.shape[0] - 14), True)
            if show and self.mode == "mouse":
                H, W = frame.shape[:2]
                x0, y0, x1, y1 = self.mouse.area() if not self.mouse.relative else (0, 0, 1, 1)
                if not self.mouse.relative:
                    cv2.rectangle(frame, (int(x0 * W), int(y0 * H)), (int(x1 * W), int(y1 * H)),
                                  gfx.grad(now * 0.35), 1, cv2.LINE_AA)
                px, py = self.mouse.pos
                cv2.circle(frame, (int((x0 + px * (x1 - x0)) * W), int((y0 + py * (y1 - y0)) * H)), 6,
                           gfx.PURPLE if self.mouse.left else gfx.BLUE, -1, cv2.LINE_AA)
                gfx.badge(frame, f"MOUSE: {self.mouse.state}", (W // 2, H - 14), True)
            if show:
                if self.cfg["gestures"].get("require_arm", True):
                    if self.mode == "mouse":
                        gfx.badge(frame, "MOUSE MODE", (frame.shape[1] - 90, 22), True)
                    elif self.armed():
                        gfx.badge(frame, f"ACTIVE  {self.armed_until - now:.0f}s", (frame.shape[1] - 90, 22), True)
                    else:
                        gfx.badge(frame, "SLEEP - hold palm to start", (frame.shape[1] - 150, 22), False)
                lines = [f"MODE: {self.mode.upper()}" + ("  [LOCKED]" if ht.locked else ""),
                         f"HAND: {LABELS.get(g, '-')}" + (f"   HEAD: {yaw:+.2f}" if yaw is not None else ""),
                         ("FACE: " + (",".join(ft.info.get("active", [])) or "-")
                          + "  smile:{:.0%}".format(ft.info.get("smile", 0))) if face else "FACE: off",
                         f"MIC: {self.voice.status if self.voice else 'off'}"
                         + ("" if allowed else "   [WAITING FOR YOU]"),
                         self.last[:60]]
                for i, s in enumerate(lines):
                    gfx.text(frame, s, (10, 25 + i * 24), phase=i * 0.25, color=gfx.DEEP if ht.locked else None)
                cv2.imshow("Jarvis - gesture & voice", frame)
                k = cv2.waitKey(1) & 0xFF
                if k == ord("p"):
                    ht.locked = not ht.locked
                    self.gesture("lock" if ht.locked else "unlock")
                if k in (ord("q"), 27):
                    break
                if k == ord("v") and self.voice:
                    self.voice.trigger()
                if k == ord("o"):
                    self.set_mode("video" if self.mode == "mouse" else "mouse")
                if k == ord("a"):
                    self.armed_until = 0 if self.armed() else now + 3600
                if k == ord("m"):
                    self.set_mode("video" if self.mode == "mouse" else "mouse")
        cap.release()
        cv2.destroyAllWindows()


def enroll(cfg):
    import cv2
    import mediapipe as mp
    import draw as gfx
    from faceid import FaceID

    fid = FaceID(os.path.join(HERE, "models"))
    if fid.rec is None:
        sys.exit("[✗] موديل التعرف على الوش مش موجود في models/")
    c = cfg["camera"]
    cap = cv2.VideoCapture(c.get("index", 0), cv2.CAP_V4L2)
    mesh = mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True)
    embs, last, need = [], 0, 25
    print("[i] بص للكاميرا وحرّك راسك شوية يمين وشمال وفوق وتحت...")
    while len(embs) < need:
        ok, frame = cap.read()
        if not ok:
            continue
        if c.get("mirror", True):
            frame = cv2.flip(frame, 1)
        r = mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if r.multi_face_landmarks and time.time() - last > 0.2:
            embs.append(fid.embed(frame, r.multi_face_landmarks[0].landmark))
            last = time.time()
            gfx.connections(frame, r.multi_face_landmarks[0].landmark, mp.solutions.face_mesh.FACEMESH_TESSELATION)
        gfx.text(frame, f"ENROLLING {len(embs)}/{need}", (10, 30), 0.8)
        cv2.imshow("Jarvis - enroll face", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            sys.exit("اتلغى")
    cap.release()
    cv2.destroyAllWindows()
    fid.save(embs)
    print(f"[✓] وشك اتسجل ({len(embs)} صورة) في models/owner.npy")


def merge(base, extra):
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            merge(base[k], v)
        else:
            base[k] = v


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--text", help="جرّب أمر صوتي كتابة من غير ميكروفون")
    p.add_argument("--dry", action="store_true", help="اطبع الأوامر من غير ما تنفذها")
    p.add_argument("--no-voice", action="store_true")
    p.add_argument("--enroll", action="store_true", help="سجّل وشك عشان يستجيب ليك انت بس")
    p.add_argument("--config", default=os.path.join(HERE, "config.yaml"))
    args = p.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))
    local = os.path.join(os.path.dirname(args.config), "config.local.yaml")
    if os.path.exists(local):
        merge(cfg, yaml.safe_load(open(local, encoding="utf-8")) or {})
    if args.enroll:
        return enroll(cfg)
    app = App(cfg, dry=args.dry)
    if args.text:
        app.router.handle(args.text)
        return
    try:
        app.run(use_voice=not args.no_voice)
    except KeyboardInterrupt:
        pass
    if app.llm:
        app.llm.stop()
    os._exit(0)


if __name__ == "__main__":
    main()
