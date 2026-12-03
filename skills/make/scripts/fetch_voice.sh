#!/usr/bin/env bash
# Downloads the pinned Kokoro model and the af_heart voice into <dir> and checks their SHA-256.
# A download needs the user's yes first: say the files, the source, and the sizes, then run with --yes.
#   model.onnx    325,532,232 bytes
#   af_heart.bin      522,240 bytes
#   source: huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX at the revision below
set -eu
DIR="${1:?usage: fetch_voice.sh <dir> --yes}"
[ "${2:-}" = "--yes" ] || { echo "Not downloaded. Ask the user first (model.onnx 326 MB + af_heart.bin 0.5 MB from Hugging Face), then pass --yes."; exit 2; }
REV=1939ad2a8e416c0acfeecc08a694d14ef25f2231
BASE="https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/$REV"
mkdir -p "$DIR"
# HTTPS only, also after a redirect. A file takes its name only after its checksum matches.
get() {
  echo "downloading $1 ($4)"
  curl -sSL --fail --proto '=https' --proto-redir '=https' --tlsv1.2 -o "$DIR/$1.part" "$BASE/$2"
  got="$(shasum -a 256 "$DIR/$1.part" | cut -d' ' -f1)"
  [ "$got" = "$3" ] || { rm -f "$DIR/$1.part"; echo "SHA-256 mismatch for $1: $got (file removed)"; exit 1; }
  mv "$DIR/$1.part" "$DIR/$1"; echo "ok $1"
}
get model.onnx onnx/model.onnx 8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb "326 MB, a few minutes on a slow line"
get af_heart.bin voices/af_heart.bin d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b "0.5 MB"
