import asyncio
import hashlib
import os
import queue
import re
import shutil
import subprocess
import threading
import time


def is_ar(s):
    return bool(re.search(r"[؀-ۿ]", s or ""))


class Speaker(threading.Thread):
    """يرد بالصوت: edge-tts (صوت مصري) ولو مفيش نت يستخدم صوت الجهاز. الردود بتتخزن عشان تتقال تاني فورًا."""

    def __init__(self, cfg, cache_dir):
        super().__init__(daemon=True)
        self.cfg = cfg or {}
        self.enabled = self.cfg.get("enabled", True)
        self.cache = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.q = queue.Queue()
        self.busy = False
        self.quiet_until = 0
        if self.enabled:
            self.start()

    @property
    def speaking(self):
        return self.busy or not self.q.empty() or time.time() < self.quiet_until

    def say(self, text, lang=None):
        if not self.enabled or not text:
            return
        lang = lang or ("ar" if is_ar(text) else "en")
        print(f"  🔊 {text}")
        self.q.put((text, lang))

    def _file_any(self, text, voices):
        last = None
        for attempt in range(2):
            for v in voices:
                try:
                    return self._file(text, v)
                except Exception as ex:
                    last = ex
                    time.sleep(0.3)
        raise last

    def _file(self, text, voice):
        h = hashlib.md5(f"{voice}|{text}".encode()).hexdigest()[:16]
        path = os.path.join(self.cache, f"{h}.mp3")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
        import edge_tts
        rate = self.cfg.get("rate", "+8%")

        async def go():
            await edge_tts.Communicate(text, voice, rate=rate).save(path)
        asyncio.run(asyncio.wait_for(go(), timeout=6))
        return path

    def _play(self, path):
        from osutil import play_file
        play_file(path)

    def run(self):
        while True:
            text, lang = self.q.get()
            self.busy = True
            if lang == "ar":
                voices = [self.cfg.get("voice_ar", "ar-EG-ShakirNeural"), "ar-EG-SalmaNeural", "ar-EG-ShakirNeural"]
            else:
                voices = [self.cfg.get("voice_en", "en-US-AndrewNeural"), "en-US-BrianNeural", "en-US-AriaNeural"]
            try:
                self._play(self._file_any(text, list(dict.fromkeys(voices))))
            except Exception as ex:
                print(f"  [!] الصوت مش متاح دلوقتي ({type(ex).__name__})")
                from osutil import beep, say_offline
                say_offline(text) if lang == "en" else beep()
            self.busy = False
            self.quiet_until = time.time() + 0.4
