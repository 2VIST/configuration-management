#!/bin/sh
cd "$(dirname "$0")" || exit 1
mkdir -p examples/minimal
for dir in minimal files deep; do
    python3 -m src.main --vfs "examples/$dir" --script scripts/start.txt
done
python3 -m src.main --vfs examples/files --script missing.txt
python3 -m src.main --script scripts/reset.txt
