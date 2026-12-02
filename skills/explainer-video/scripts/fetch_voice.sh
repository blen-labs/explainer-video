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
curl -sSL --fail -o "$DIR/model.onnx" "$BASE/onnx/model.onnx"
curl -sSL --fail -o "$DIR/af_heart.bin" "$BASE/voices/af_heart.bin"
check() { got="$(shasum -a 256 "$DIR/$1" | cut -d' ' -f1)"; [ "$got" = "$2" ] || { echo "SHA-256 mismatch for $1: $got"; exit 1; }; echo "ok $1"; }
check model.onnx 8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb
check af_heart.bin d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b
