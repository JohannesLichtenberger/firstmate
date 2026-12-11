#!/usr/bin/env bash
set -eu
ROOT=$(pwd)
SESSION=fm-lab-doorbell-test
export FM_HOME="$ROOT/.test-live/home"
export FM_HERDR_LAB_STATE_DIR="$ROOT/.test-live/lab-state"
export PATH="$ROOT/.test-live/wrappers:$PATH"
. "$ROOT/bin/backends/herdr.sh"
case "$1" in
 state) fm_backend_herdr_composer_state "$2" ;;
 content) fm_backend_herdr_composer_content "$2" ;;
 clear) fm_backend_herdr_composer_clear "$2" "$3" ;;
 submit) fm_backend_herdr_send_text_submit "$2" "$3" 3 0.4 1.2 ;;
 shown) fm_backend_herdr_composer_payload_shown "$2" "$3" ;;
esac
