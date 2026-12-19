#!/bin/sh
# Dùng: NOIBO_PW=... sh tools/sync.sh <thư mục chứa các file get_values>
set -e
cd "$(dirname "$0")/.."
python3 -I tools/parse2.py "$1" data.json
python3 -I tools/parse2.py "$1" /tmp/full.json full data.json
python3 -I -c "import json;d=json.load(open('data.json'))['u'];assert len(d)>500 and not any('ph' in o or 'c' in o for o in d)"
python3 -I tools/enc.py /tmp/full.json noibo/data.enc
rm -f /tmp/full.json
