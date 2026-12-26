#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
test "$(git -C upstream rev-parse HEAD)" = 74dd083d21f63d25b90fe00145c2a2be91274d95
test "$(git -C ARC-AGI rev-parse HEAD)" = 399030444e0ab0cc8b4e199870fb20b863846f34
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
.venv/bin/python predict.py router
.venv/bin/python predict.py 19m_transformer
.venv/bin/python predict.py 300k_cogcore
.venv/bin/python score.py
