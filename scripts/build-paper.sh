#!/bin/sh
# Build the exact archive in an empty directory, never the working manuscript.
set -eu
cd "$(dirname "$0")/.."
mkdir -p output/source output/pdf build
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
with ZipFile('output/source/absorber-source.zip','w') as z:
    for name in ('main.tex','geometry.pdf','response.pdf'):
        data=(Path('paper')/name).read_bytes()
        if not data:
            raise ValueError('Empty '+name)
        i=ZipInfo(name,(2026,1,1,0,0,0))
        i.external_attr=0o100644<<16
        z.writestr(i,data,compress_type=ZIP_DEFLATED)
PY
dir=$(mktemp -d "$PWD/build/latex.XXXXXXXX")
python3 -m zipfile -e output/source/absorber-source.zip "$dir"
(
 cd "$dir"
 if command -v pdflatex >/dev/null; then
   for i in 1 2 3; do pdflatex -interaction=nonstopmode -halt-on-error main.tex >"pass-$i.txt"; done
 else
   tectonic --keep-logs main.tex
 fi
 if grep -E 'Overfull|undefined references|undefined citations|Citation .*undefined|Reference .*undefined|Missing character|multiply defined' main.log; then
   echo 'LaTeX diagnostics must be resolved.' >&2
   exit 1
 fi
)
cp "$dir/main.pdf" output/pdf/absorber.pdf
echo "$dir"
