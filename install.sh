#!/usr/bin/env bash
# Jarvis installer — Linux (Ubuntu/Debian) و macOS
#   ./install.sh          تثبيت عادي
#   ./install.sh --llm    + ينزّل موديل الدردشة المحلي (~2GB)
set -e
cd "$(dirname "$0")"
OS="$(uname -s)"
say() { printf "\n\033[1;35m▶ %s\033[0m\n" "$1"; }

if [ "$OS" = "Darwin" ]; then
  say "macOS"
  command -v brew >/dev/null || { echo "ثبّت Homebrew الأول: https://brew.sh"; exit 1; }
  brew list python@3.12 >/dev/null 2>&1 || brew install python@3.12
  PY="$(brew --prefix)/bin/python3.12"
  if [ "$1" = "--llm" ]; then command -v llama-server >/dev/null || brew install llama.cpp; fi
else
  say "Linux"
  if command -v apt >/dev/null; then
    sudo apt install -y python3-venv python3-pip pulseaudio-utils mpv libnotify-bin curl
    [ "$1" = "--llm" ] && ! command -v llama-server >/dev/null && \
      echo "⚠ llama-server مش موجود: نزّله من https://github.com/ggml-org/llama.cpp/releases وحط مساره في config.local.yaml"
  fi
  PY="$(command -v python3.12 || command -v python3)"
  if [ ! -w /dev/uinput ]; then
    say "إذن الكيبورد/الماوس الوهمي (uinput)"
    echo 'KERNEL=="uinput", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/70-jarvis-uinput.rules >/dev/null
    sudo udevadm control --reload-rules && sudo udevadm trigger /dev/uinput || true
    echo "لو لسه مش شغال: اعمل logout و login"
  fi
fi

say "Python venv"
"$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

say "موديل الإشارات"
mkdir -p models
[ -f models/gesture_recognizer.task ] || curl -L --fail -o models/gesture_recognizer.task \
  https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task

if [ "$1" = "--llm" ]; then
  say "موديل الدردشة (Qwen2.5 3B)"
  mkdir -p models/llm
  [ -f models/llm/qwen2.5-3b-instruct-q4_k_m.gguf ] || curl -L --fail -o models/llm/qwen2.5-3b-instruct-q4_k_m.gguf \
    https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf
fi

[ -f config.local.yaml ] || cp config.local.example.yaml config.local.yaml
chmod +x run.sh
say "خلصنا ✅  شغّل: ./run.sh"
[ "$OS" = "Darwin" ] && echo "أول مرة: اسمح للترمينال بـ Camera و Microphone و Accessibility من System Settings → Privacy & Security"
true
