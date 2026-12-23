#!/usr/bin/env bash
# 10안(S01~S10), 히트맵(H01~H03), 범위 모호(V01~V02), 새 첫 화면(P01)을 다시 만든다.
# Main·Map·Ring과 canvas.json은 손으로 고친 부분이 있어 만든 그대로 둔다.
set -euo pipefail
cd "$(dirname "$0")"
node gen/layouts.js
python3 gen/scale.py
python3 gen/scalepages.py
python3 gen/heat.py
python3 gen/heatpages.py
python3 gen/vdata.py
node gen/vlayout.js
python3 gen/vviz.py
python3 gen/vpages.py
node gen/plyt.js
python3 gen/pgen.py
