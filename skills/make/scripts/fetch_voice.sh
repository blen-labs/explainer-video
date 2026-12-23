#!/usr/bin/env bash
# Downloads the pinned Kokoro model and the af_heart voice into <dir> and checks their SHA-256.
# A download needs the user's yes first: say the files, the source, and the sizes, then run with --yes.
#   model.onnx    325,532,232 bytes
#   af_heart.bin      522,240 bytes
#   source: huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX at the revision below
# With --words after the folder: the same voice, from the model that also reports how long it holds each
# sound (voice_words.py needs it for a film). model.onnx is 325,532,171 bytes, from
# huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped. Use another <dir> for it.
# With --voice <name> after the folder: only that other voice, 522,240 bytes, for a model already there.
set -eu
DIR="${1:?usage: fetch_voice.sh <dir> [--words | --voice <name>] --yes}"
REPO=Kokoro-82M-v1.0-ONNX
REV=1939ad2a8e416c0acfeecc08a694d14ef25f2231
SUM=8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb
if [ "${2:-}" = "--words" ]; then
  REPO=Kokoro-82M-v1.0-ONNX-timestamped
  REV=dd4401a9add81ac692d20e240d22ec9dda82cc29
  SUM=651ea8291843a92276a4a003581a215cb07d15e47dde6fcfb1b768f9a1682054
  shift
fi
VOICE=
if [ "${2:-}" = "--voice" ]; then
  VOICE="${3:-}"
  case "$VOICE" in
    af_bella) SUM=f69d836209b78eb8c66e75e3cda491e26ea838a3674257e9d4e5703cbaf55c8b ;;
    am_michael) SUM=1d1f21dd8da39c30705cd4c75d039d265e9bc4a2a93ed09bc9e1b1225eb95ba1 ;;
    *) echo "No checksum for the voice '$VOICE'. Known: af_bella (female), am_michael (male)."; exit 2 ;;
  esac
  shift 2
  [ "${2:-}" = "--yes" ] || { echo "Not downloaded. Ask the user first ($VOICE.bin 0.5 MB from Hugging Face), then pass --yes."; exit 2; }
fi
[ "${2:-}" = "--yes" ] || { echo "Not downloaded. Ask the user first (model.onnx 326 MB + af_heart.bin 0.5 MB from Hugging Face), then pass --yes."; exit 2; }
BASE="https://huggingface.co/onnx-community/$REPO/resolve/$REV"
mkdir -p "$DIR"
# HTTPS only, also after a redirect. A file takes its name only after its checksum matches.
get() {
  echo "downloading $1 ($4)"
  part="$(mktemp "$DIR/$1.part.XXXXXX")"; trap 'rm -f "$part"' EXIT      # its own: two downloads at once must not share a file
  curl -sSL --fail --proto '=https' --proto-redir '=https' --tlsv1.2 -o "$part" "$BASE/$2"
  got="$(shasum -a 256 "$part" | cut -d' ' -f1)"
  [ "$got" = "$3" ] || { echo "SHA-256 mismatch for $1: $got (file removed)"; exit 1; }
  chmod 644 "$part"; mv "$part" "$DIR/$1"; echo "ok $1"
}
if [ -n "$VOICE" ]; then get "$VOICE.bin" "voices/$VOICE.bin" "$SUM" "0.5 MB"; exit; fi
get model.onnx onnx/model.onnx "$SUM" "326 MB, a few minutes on a slow line"
get af_heart.bin voices/af_heart.bin d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b "0.5 MB"
