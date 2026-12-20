"""Gộp tab theo tòa (mới, có ngày đầy đủ) + tab theo loại căn (cũ) thành data.json.
Dùng: python3 parse2.py <thư mục file get_values> <out.json> [full] [prev.json]"""
import json, glob, re, sys, os, hashlib, datetime
D, OUT = sys.argv[1], sys.argv[2]
FULL = len(sys.argv) > 3 and sys.argv[3] == 'full'
PREVF = sys.argv[4] if len(sys.argv) > 4 else OUT
NOW = datetime.datetime.now(datetime.UTC).replace(tzinfo=None) + datetime.timedelta(hours=7)
TODAY = NOW.date()
PREV = {}
try:
    for o in json.load(open(PREVF))['u']: PREV[o['i']] = o.get('nw', '')
except Exception: pass
HERE = os.path.dirname(os.path.abspath(__file__))
B = {}
try: B = json.load(open(os.path.join(HERE, 'b1.json')))
except Exception: pass

# Cột theo vị trí (0=A). Mặc định cho phần lớn tab theo tòa.
BASE = dict(d=0, ph=1, c=2, t=3, a=4, tw=5, band=6, dr=7, n=8, nt=9, p=10, pl=11, st=12, on=13, f=14)
TABS = {
    'SA': dict(zn='Sakura'), 'GS': dict(zn='Miami', on=None), 'Impe': dict(zn='Imperia'),
    'VIC': dict(zn='Victoria', on=None, f=13), 'MWH': dict(zn='Masteri West Heights'),
    'Lumiere': dict(zn='Lumière', on=None, f=13),
    'Canopy': dict(zn='Canopy', tw=4, a=5, lg=12, st=13, on=14, f=15),
    'LumiHN': dict(zn='Lumi', tw=4, a=5, lg=12, on=15, st=16, f=17),
    'S1,2,3,4': dict(zn='Sapphire', dr=8, n=9, nt=10, p=11, pl=12, st=13, on=14, f=15),
    'Tonkin': dict(zn='Tonkin', nt=10, p=11, pl=12, st=13, lg=14, on=15, f=16),
    'Sola': dict(zn='Sola', tw=4, band=5, dr=6, n=7, nt=8, p=9, pl=10, st=11, on=12, f=13, a=15, vw=16),
}
OLD = {'STU': 'Studio', '1N': '1PN', '1N+1': '1PN+1', '2N2VS': '2PN', '2PN+1': '2PN+1'}
PFX = {'Studio': 'STU', '1PN': '1N', '1PN+1': '1N1', '2PN': '2N', '2PN+1': '2N1', '3PN': '3N'}
ZPRE = {'SA': 'Sakura', 'GS': 'Miami', 'I': 'Imperia', 'V': 'Victoria', 'TC': 'Canopy', 'TK': 'Tonkin', 'G': 'Sola', 'S': 'Sapphire'}

def cell(r, i): return r[i].strip() if i is not None and i < len(r) else ''
def key(code):
    k = re.sub(r'[^A-Z0-9]', '', code.upper())
    m = re.match(r'^(SA|GS|TC|TK)0(\d)(\d+)', k)
    return m.group(1) + m.group(2) + m.group(3) if m else k
def ntype(s, fallback=''):
    x = s.lower().replace(' ', '')
    if 'studio' in x or x.startswith('stu'): return 'Studio'
    m = re.search(r'(\d)\s*(pn|n)', x)
    if m:
        n = m.group(1)
        return f'{n}PN+1' if '+1' in x or '+' in x else f'{n}PN'
    if 'duplex' in x: return 'Duplex'
    return fallback
def price(s):
    s = s.replace(',', '.'); m = re.match(r'^\s*([\d.]+)', s)
    if not m: return None
    p = m.group(1)
    if p.count('.') == 1 and len(p.split('.')[1]) == 3: p = p.replace('.', '')
    try: p = float(p)
    except ValueError: return None
    if p < 50: p *= 1000
    return round(p) if 800 <= p <= 60000 else None
def pdate(s):
    m = re.match(r'^(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?', s.strip())
    if not m: return None
    d, mo = int(m.group(1)), int(m.group(2)); y = int(m.group(3)) if m.group(3) else TODAY.year
    if y < 100: y += 2000
    try: x = datetime.date(y, mo, d)
    except ValueError: return None
    if not m.group(3) and x > TODAY: x = x.replace(year=y - 1)
    return x
def furn(s):
    s = s.lower()
    return 'Full đồ' if 'full' in s else 'Đồ cơ bản' if 'cơ bản' in s else 'Nguyên bản' if 'nguyên' in s else ''
def legal(lg, note):
    s = (lg + ' ' + note).lower()
    if re.search(r'(có|sẵn|đã có)\s*sổ', s): return 'Sẵn sổ'
    if 'chờ sổ' in s or 'đang làm sổ' in s: return 'Chờ sổ'
    if 'chưa nộp' in s: return 'Chưa làm sổ'
    if 'bàn giao' in s or 'hđmb' in s: return 'HĐMB'
    return ''
def loan(s):
    s = s.lower()
    if re.search(r'\b(k|ko|không|khong)\s*vay', s): return 'Không vay'
    if 'vay' in s: return 'Có vay'
    return ''
def floor_of(fl, code):
    if fl.isdigit() and 0 < int(fl) < 70: return str(int(fl))
    k = re.sub(r'[^A-Z0-9]', '', code.upper()); m = re.match(r'^[A-Z]+(\d+)', k)
    if not m: return ''
    ds = m.group(1)
    f = ds[1:3] if len(ds) == 5 else ds[2:4] if len(ds) == 6 else ds[:2] if len(ds) == 4 else ''
    return str(int(f)) if f.isdigit() and 0 < int(f) < 70 else ''
def zone_of(code):
    m = re.match(r'^([A-Z]+)', code.upper()); p = m.group(1) if m else ''
    for k in sorted(ZPRE, key=len, reverse=True):
        if p.startswith(k): return ZPRE[k]
    return p

recs = {}
def add(o, dt):
    k = o['_k']
    old = recs.get(k)
    if old and (old['_dt'] or datetime.date.min) >= (dt or datetime.date.min): return
    o['_dt'] = dt; recs[k] = o

for f in sorted(glob.glob(os.path.join(D, '*.txt'))):
    d = json.load(open(f)); v = d['values']
    tab = d['range'].split('!')[0].strip("' ").strip()
    if tab in TABS:
        S = {**BASE, **TABS[tab]}
        for r in v[1:]:
            code = cell(r, S['c']).replace('\n', '').upper()
            if not re.match(r'^[A-Z]+\d', code): continue
            st = cell(r, S['st']).lower()
            if st and 'chưa bán' not in st and 'giá tốt' not in st: continue
            p = price(cell(r, S['p']))
            if not p: continue
            note = cell(r, S['nt'])
            pl = cell(r, S['pl']).upper()
            twr = re.sub(r'\s*\(.*?\)', '', cell(r, S['tw'])).upper().replace(' ', '')
            a = re.match(r'^\s*(\d+(?:[.,]\d+)?)', cell(r, S.get('a')))
            a = float(a.group(1).replace(',', '.')) if a else None
            if a and not 15 <= a <= 300: a = None
            dt = pdate(cell(r, S['d']))
            dr = cell(r, S['dr']).capitalize()
            if len(dr) > 15 or any(ch.isdigit() for ch in dr): dr = ''
            add(dict(_k=key(code), _c=code, _ph=cell(r, S['ph']), _on=cell(r, S.get('on')), _nt=note,
                     t=ntype(cell(r, S['t'])) or 'Khác', zn=S['zn'], tw=re.sub(r'^([A-Z]{2})0(\d)$', r'\1\2', twr.replace('.', '')),
                     a=a, f=floor_of(cell(r, S['f']), code), d=dr, n=furn(cell(r, S['n'])),
                     l=legal(cell(r, S.get('lg')), note), v=loan(note),
                     vw=cell(r, S.get('vw')), p=p, pl='bao phí' if 'BP' in pl else 'giá thu về'), dt)
    elif tab in OLD:
        hdr = [h.replace('\n', ' ').strip() for h in v[0]]
        hi = {}
        for i, h in enumerate(hdr):
            if h and h not in hi: hi[h] = i
        g = lambda r, *ns: next((cell(r, hi[n]) for n in ns if n in hi and cell(r, hi[n])), '')
        for r in v[1:]:
            code = g(r, 'MÃ CĂN', 'Mã Căn').replace('\n', '').upper()
            if not re.match(r'^[A-Z]+\d*\.\w+', code): continue
            if 'đã' in g(r, 'TRẠNG THÁI').lower(): continue
            p = price(g(r, 'GIÁ BÁN', 'GIÁ'))
            if not p: continue
            note = g(r, 'MÔ TẢ', 'TÌNH TRẠNG', 'GHI CHÚ', 'a')
            pre = re.match(r'^([A-Z]+\d*)\.(\d*)', code); ds = pre.group(2)
            twr = pre.group(1) + (ds[:2] if len(ds) == 6 else '')
            a = re.match(r'^\s*(\d+(?:[.,]\d+)?)', g(r, 'DIỆN TICH TT', 'DIỆN TICH', 'DIỆN TÍCH', 'Diện tích'))
            a = float(a.group(1).replace(',', '.')) if a else None
            if a and not 15 <= a <= 300: a = None
            dr = (cell(r, 7) if tab == '1N+1' else g(r, 'HƯỚNG BC', 'HƯỚNG')).capitalize()
            vw = ''
            if len(ds) == 6 and (b := B.get(pre.group(1) + '.' + ds[:2] + ds[4:6])):
                if not a and b['a']:
                    try: a = float(b['a'].replace(',', '.'))
                    except ValueError: pass
                dr = dr or b['d'].capitalize(); vw = b['vw']
            if len(dr) > 15 or any(ch.isdigit() for ch in dr): dr = ''
            fee = g(r, 'NGƯỜI TRẢ PHÍ').lower()
            last = note.lower().strip().split('\n')[-1] if note else ''
            pl = 'giá thu về' if 'khách' in fee else 'bao phí' if 'chủ' in fee else \
                 'bao phí' if re.search(r'\d\s*(bp|bao phí)', last) else 'giá thu về'
            fl = [i for i, h in enumerate(hdr) if h == 'TẦNG' and i >= 15]
            ln = g(r, 'TÌNH TRẠNG VAY', 'CHỦ NHÀ VAY').lower()
            add(dict(_k=key(code), _c=code, _ph=g(r, 'SĐT', 'SĐT CHỦ NHÀ', 'SỐ ĐIỆN THOẠI'), _on=g(r, 'TÊN CHỦ NHÀ'),
                     _nt=note, t=OLD[tab], zn=zone_of(code), tw=re.sub(r'^([A-Z]{2})0(\d)$', r'\1\2', twr.replace('.', '')), a=a,
                     f=floor_of(cell(r, fl[0]) if fl else '', code), d=dr,
                     n=furn(g(r, 'TÌNH TRẠNG ĐỒ', 'NỘI THẤT', 'BÀN GIAO') if tab != 'STU' else g(r, 'TÌNH TRẠNG')),
                     l=legal(g(r, 'TÌNH TRẠNG PHÁP LÝ', 'Tình Trạng'), note),
                     v='Không vay' if re.search(r'\b(ko|k|không|khong)\b', ln) else 'Có vay' if 'vay' in ln else loan(note),
                     vw=vw, p=p, pl=pl), pdate(cell(r, 0)))

ids, out = set(), []
for k in sorted(recs):
    o = recs[k]
    h = int(hashlib.sha1(k.encode()).hexdigest(), 16)
    i = PFX.get(o['t'], 'C') + '.' + str(1000 + h % 9000)
    while i in ids: h //= 7; i = PFX.get(o['t'], 'C') + '.' + str(1000 + h % 9000)
    ids.add(i)
    dt = o.pop('_dt')
    x = dict(i=i, nw=PREV.get(i, TODAY.isoformat() if PREV else ''), u=dt.strftime('%d/%m/%Y') if dt else '')
    if FULL:
        nts = [s.strip() for s in o['_nt'].split('\n') if s.strip()]
        x.update(c=o['_c'], ph=re.sub(r'\s*\n\s*', ' / ', o['_ph']), on=o['_on'], nt=' | '.join(nts[-2:])[:240])
    x.update({kk: vv for kk, vv in o.items() if not kk.startswith('_')})
    if not FULL and x.get('f'):  # app CTV: chỉ hiện khoảng tầng, không lộ tầng chính xác
        n = int(x['f']); x['f'] = 'thấp' if n < 10 else 'trung' if n <= 25 else 'cao'
    out.append({kk: vv for kk, vv in x.items() if vv not in ('', None)})
from collections import Counter
print(len(out), Counter(o['t'] for o in out).most_common(), Counter(o['zn'] for o in out).most_common(), file=sys.stderr)
json.dump({'at': NOW.strftime('%H:%M %d/%m/%Y'), 'u': out}, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
