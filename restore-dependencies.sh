#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
checkout() {
  local url="$1" path="$2" pin="$3"
  if [[ ! -e "$path" ]]; then
    git clone "$url" "$path"
    git -C "$path" checkout --detach "$pin"
  fi
  test "$(git -C "$path" rev-parse HEAD)" = "$pin"
  test -z "$(git -C "$path" status --porcelain)"
}
checkout https://github.com/fchollet/ARC-AGI.git ARC-AGI 399030444e0ab0cc8b4e199870fb20b863846f34
checkout https://github.com/arcprize/arc-agi-benchmarking.git official-harness 82d20e6859f5e1bf7ebca20870d74d6929d9714f
if [[ "${1:-}" != '--scoring-only' ]]; then
  checkout https://github.com/double-ai/arc-agi-cogcore.git upstream 74dd083d21f63d25b90fe00145c2a2be91274d95
  sha256sum -c SHA256SUMS
fi
