#!/bin/sh
# Dùng: NOIBO_PW=... sh tools/sync.sh <thư mục 5 file get_values>
set -e
cd "$(dirname "$0")/.."
python3 -I tools/parse.py "$1/" data.json
python3 -I tools/parse.py "$1/" /tmp/full.json full data.json
python3 -I -c "import json;d=json.load(open('data.json'))['u'];assert len(d)>100 and 'ph' not in d[0] and 'c' not in d[0]"
python3 -I tools/enc.py /tmp/full.json noibo/data.enc
rm -f /tmp/full.json
