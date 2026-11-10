#!/usr/bin/env bash
cd "$(dirname "$0")"
export HF_HOME="$PWD/models" HF_HUB_DISABLE_XET=1
export GLOG_minloglevel=2 TF_CPP_MIN_LOG_LEVEL=2
exec .venv/bin/python main.py "$@" 2> >(grep --line-buffered -vE "^(W0000|I0000|WARNING: All log|INFO: Created|Warning: Ignoring XDG)" >&2)
