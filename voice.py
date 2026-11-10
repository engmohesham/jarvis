import os
import queue
import shutil
import subprocess
import threading
import time
from collections import deque

import numpy as np

SR = 16000
BLOCK = 480  # 30ms
PROMPT = ("جارفيس افتح مشروع، شغل برنامج، افتح كروم، وقف الفيديو، كمل، قدم عشر ثواني، رجع، "
          "ارفع الصوت، وطي الصوت، الشريحة الجاية، ابحث عن. open project, run, chrome, cursor, terminal.")
PROMPT_EN = ("Jarvis, open Chrome. Open my project. Play the video, pause, skip ten seconds, go back. "
             "Volume up, volume down, mute. Next slide. Open Telegram, Cursor, Terminal. Mouse on. Tell me a joke.")
from osutil import MAC, beep  # noqa: F401


class Voice(threading.Thread):
    def __init__(self, cfg, on_text, models_dir):
        super().__init__(daemon=True)
        self.cfg = cfg
        self.on_text = on_text
        self.models_dir = models_dir
        self.trig = threading.Event()
        self.q = queue.Queue()
        self.status = "loading"
        self.last_text = ""

    def trigger(self):
        beep()
        self.trig.set()

    def _reader(self):
        if MAC or not (shutil.which("parec") or shutil.which("arecord")):
            return self._reader_sd()
        dev = self.cfg.get("device")
        cmd = ["parec", "--format=float32le", f"--rate={SR}", "--channels=1", "--latency-msec=30"]
        if dev:
            cmd.append(f"--device={dev}")
        if not shutil.which("parec"):
            cmd = ["arecord", "-q", "-f", "FLOAT_LE", "-r", str(SR), "-c", "1", "-t", "raw"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        n = BLOCK * 4
        while True:
            data = proc.stdout.read(n)
            if len(data) < n:
                print("[✗] تسجيل الصوت وقف")
                return
            blk = np.frombuffer(data, dtype=np.float32)
            self.q.put(blk - blk.mean())

    def _reader_sd(self):
        import sounddevice as sd

        def cb(data, frames, t, status):
            blk = data[:, 0].astype(np.float32).copy()
            self.q.put(blk - blk.mean())
        with sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=BLOCK * 4,
                            device=self.cfg.get("device"), callback=cb):
            threading.Event().wait()

    def _language(self, audio):
        """يحدد انت بتتكلم عربي ولا إنجليزي (بس الاتنين دول) قبل ما يكتب."""
        lang = self.cfg.get("language")
        allowed = self.cfg.get("languages", ["ar", "en"])
        if lang and lang != "auto":
            return lang
        try:
            _, _, probs = self.model.detect_language(audio)
            p = dict(probs)
            return max(allowed, key=lambda k: p.get(k, 0))
        except Exception:
            return allowed[0]

    def _transcribe(self, audio):
        self.status = "thinking"
        t0 = time.time()
        fixed = self.cfg.get("language")
        lang = fixed if fixed and fixed != "auto" else None
        if lang is None:
            # موديل صغير (base) بيحدد اللغة في ~0.4 ثانية، والكبير يكتب مرة واحدة بس
            _, _, probs = self.detector.detect_language(audio)
            p = dict(probs)
            # العامية المصرية ساعات بتتفهم إنجليزي، فالإنجليزي لازم يكون أوضح بكتير من العربي
            ar, en = p.get("ar", 0), p.get("en", 0)
            lang = "en" if en > ar * self.cfg.get("english_margin", 3.0) else "ar"
            print(f"  🌐 ar={ar:.2f} en={en:.2f} → {lang}")
        prompt = getattr(self, "prompt", PROMPT) if lang == "ar" else PROMPT_EN
        segs, _ = self.model.transcribe(audio, language=lang, beam_size=1, without_timestamps=True,
                                        initial_prompt=prompt, condition_on_previous_text=False,
                                        no_speech_threshold=0.6)
        text = " ".join(s.text for s in segs).strip()
        self.last_text = text
        if text:
            print(f"  ⏱ سمعت في {time.time() - t0:.1f}s ({lang})")
        return text

    def run(self):
        from faster_whisper import WhisperModel
        print(f"[i] بحمّل موديل الصوت ({self.cfg.get('model', 'small')})... أول مرة بياخد وقت عشان التحميل")
        self.model = WhisperModel(self.cfg.get("model", "small"), device="cpu", compute_type="int8",
                                  cpu_threads=self.cfg.get("threads", 8), download_root=self.models_dir)
        self.detector = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=4,
                                     download_root=self.models_dir) if self.cfg.get("language") in (None, "auto") else None
        always = self.cfg.get("always_listen", True)
        sil_blocks = int(self.cfg.get("silence_seconds", 0.8) * SR / BLOCK)
        max_blocks = int(self.cfg.get("max_seconds", 8) * SR / BLOCK)

        threading.Thread(target=self._reader, daemon=True).start()
        if True:
            self.status = "calibrating"
            noise = [float(np.sqrt(np.mean(self.q.get() ** 2))) for _ in range(40)]
            thr = max(np.percentile(noise, 80) * 3.0, 0.004)
            print(f"[i] الميكروفون جاهز (threshold={thr:.4f})" + (" — قول 'جارفيس' + الأمر" if always else ""))
            pre = deque(maxlen=10)
            buf, speaking, silent, triggered, trig_t = [], False, 0, False, 0
            while True:
                blk = self.q.get()
                sp = getattr(self, "speaker", None)
                if sp is not None and sp.speaking:
                    speaking, buf, silent = False, [], 0
                    pre.clear()
                    continue
                if self.trig.is_set():
                    self.trig.clear()
                    triggered, trig_t, buf, speaking, silent = True, time.time(), [], False, 0
                if triggered and not speaking and time.time() - trig_t > 5:
                    triggered = False
                self.status = "listening!" if triggered else ("idle" if always else "off")
                if not (always or triggered):
                    continue
                rms = float(np.sqrt(np.mean(blk ** 2)))
                if not speaking:
                    pre.append(blk)
                    if rms > thr:
                        speaking, buf, silent = True, list(pre), 0
                    continue
                buf.append(blk)
                silent = silent + 1 if rms < thr * 0.7 else 0
                if silent >= sil_blocks or len(buf) >= max_blocks:
                    speaking = False
                    if len(buf) - silent < 12:  # أقل من ~0.36 ثانية كلام = دوشة
                        continue
                    text = self._transcribe(np.concatenate(buf))
                    was_trig, triggered = triggered, False
                    with self.q.mutex:
                        self.q.queue.clear()
                    if text:
                        self.on_text(text, require_wake=not was_trig)
