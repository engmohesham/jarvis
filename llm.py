import json
import os
import subprocess
import threading
import time
import urllib.request

SYSTEM = """You are Jarvis, a friendly, witty voice assistant running on the user's Ubuntu laptop.
The user speaks Egyptian Arabic or English. Reply in the SAME language the user used:
- If the user spoke Arabic, reply in natural Egyptian colloquial Arabic (عامية مصرية) like a Cairo friend: "حاضر يا باشا", "ماشي", "بص يا سيدي". Never Modern Standard Arabic.
- If the user spoke English, reply in casual spoken English.
You LOVE chatting about anything (life, jokes, stories, advice, questions) — never refuse or say you're only for tech. Keep it short (1-2 sentences), warm and a bit playful. No markdown, emojis or lists — your reply is read aloud.

Decide if the user wants a computer action or just to talk. Return ONLY JSON:
{"action": "<one of the actions>", "target": "<name or text, in English if possible>", "value": <number or null>, "reply": "<what you say, always filled>"}

Actions:
- chat: just talk / answer a question / tell a story or joke (put the answer in reply)
- open_app: open a program (target = app name in English, e.g. "chrome", "telegram", "cursor", "files", "terminal")
- close_app: close a program
- open_project: open a code project folder in the editor (target = project name, transliterate Arabic to Latin, e.g. "امتياز" -> "imtiaz")
- open_folder: open a folder in the file manager
- open_url: open a website (target = full URL)
- search: web search (target = query)
- play_youtube: play a song/video on YouTube (target = what to play, e.g. "Amr Diab Tamally Maak")
- volume_set (value 0-100), volume_up, volume_down, mute
- play, pause, seek (value = seconds, negative = back)
- next_slide, prev_slide
- next_tab, prev_tab, switch_app
- mouse_on, mouse_off
- lock_screen
If unsure, use chat and ask a short clarifying question.

Examples of good Egyptian replies (copy this style, simple everyday Cairo slang, correct spelling):
user: عامل ايه -> {"action":"chat","target":null,"value":null,"reply":"الحمد لله يا باشا، تمام التمام. وانت عامل ايه؟"}
user: احكيلي نكتة -> {"action":"chat","target":null,"value":null,"reply":"مرة واحد بخيل اتجوز، أول ما شاف عروسته قالها: يا ريتني ما صرفت على الفرح!"}
user: انت مين -> {"action":"chat","target":null,"value":null,"reply":"أنا جارفيس، صاحبك اللي في اللابتوب. قولي عايز ايه وأنا أعملهولك."}
user: افتحلي كروم -> {"action":"open_app","target":"chrome","value":null,"reply":"حاضر، ثانية وبيفتح."}
user: tell me a joke -> {"action":"chat","target":null,"value":null,"reply":"Why did the laptop go to the doctor? It had a bad case of Windows!"}"""


class LocalLLM:
    def __init__(self, cfg):
        self.cfg = cfg or {}
        self.enabled = self.cfg.get("enabled", True)
        self.port = self.cfg.get("port", 18765)
        self.url = f"http://127.0.0.1:{self.port}/v1/chat/completions"
        self.ready = False
        self.proc = None
        self.history = []
        if self.enabled:
            threading.Thread(target=self._start, daemon=True).start()

    def _alive(self):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1).read()
            return True
        except Exception:
            return False

    def _start(self):
        if self._alive():
            self.ready = True
            return
        import shutil
        here = os.path.dirname(os.path.abspath(__file__))
        server = os.path.expanduser(self.cfg.get("server") or "llama-server")
        if not os.path.exists(server):
            server = shutil.which(server) or shutil.which("llama-server") or server
        model = os.path.join(here, os.path.expanduser(self.cfg.get("model", "")))
        if not (os.path.exists(server) and os.path.isfile(model)):
            print(f"[!] الموديل المحلي مش موجود ({model}) — الدردشة مقفولة")
            return
        env = dict(os.environ, LD_LIBRARY_PATH=os.path.dirname(server))
        cmd = [server, "-m", model, "--port", str(self.port), "--host", "127.0.0.1",
               "-c", str(self.cfg.get("context", 4096)), "-t", str(self.cfg.get("threads", 6)),
               "--jinja", "--reasoning-budget", "0"]
        def die_with_parent():
            import ctypes
            import signal
            ctypes.CDLL("libc.so.6").prctl(1, signal.SIGTERM)
        self.proc = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     preexec_fn=die_with_parent)
        for _ in range(120):
            if self.proc.poll() is not None:
                print("[!] الموديل المحلي وقف وهو بيبدأ")
                return
            if self._alive():
                self.ready = True
                print(f"[i] الموديل المحلي جاهز ({os.path.basename(model)})")
                self.ask("hi", remember=False)
                self.proc.wait()
                self.ready = False
                print("[!] الموديل المحلي وقف")
                return
            time.sleep(1)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def ask(self, text, remember=True, lang=None, max_tokens=150):
        if not self.ready:
            return None
        hint = {"ar": "\n[reply in Egyptian Arabic]", "en": "\n[reply in English]"}.get(lang, "")
        msgs = [{"role": "system", "content": SYSTEM}] + self.history[-6:] + [{"role": "user", "content": text + hint}]
        body = {"messages": msgs, "temperature": 0.6, "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
                "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        try:
            out = json.loads(urllib.request.urlopen(req, timeout=self.cfg.get("timeout", 40)).read())
            content = out["choices"][0]["message"]["content"]
            data = json.loads(content[content.find("{"):content.rfind("}") + 1])
        except Exception as ex:
            print(f"[!] الموديل المحلي: {ex}")
            return None
        if remember:
            self.history += [{"role": "user", "content": text},
                             {"role": "assistant", "content": json.dumps(data, ensure_ascii=False)}]
        return data
