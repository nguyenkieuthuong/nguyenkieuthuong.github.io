import json,glob,re,sys
import hashlib,datetime,os
D=sys.argv[1] if len(sys.argv)>1 else '/tmp/claude-tool-results/83d5fc85-46d3-5e5e-9e08-85b01b7e63f3/'
OUT=sys.argv[2] if len(sys.argv)>2 else '/home/claude/app/data.json'
FULL=len(sys.argv)>3 and sys.argv[3]=='full'
PREV={}
try:
    for o in json.load(open(sys.argv[4] if len(sys.argv)>4 else OUT))['u']: PREV[o['i']]=o.get('nw','')
except Exception: pass
TODAY=(datetime.datetime.now(datetime.UTC).replace(tzinfo=None)+datetime.timedelta(hours=7)).strftime('%Y-%m-%d')
PFX={'Studio':'STU','1PN':'1N','1PN+1':'1N1','2PN':'2N','2PN+1':'2N1'}
ids=set()
def mkid(code,typ):
    h=int(hashlib.sha1(code.encode()).hexdigest(),16)
    k=PFX.get(typ,'C')+'.'+str(1000+h%9000)
    while k in ids: h//=7; k=PFX.get(typ,'C')+'.'+str(1000+h%9000)
    ids.add(k); return k
out=[];seen=set();B={}
try: B=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'b1.json')))
except Exception: pass
def g(r,hi,*names):
    for n in names:
        if n in hi and hi[n]<len(r) and r[hi[n]].strip(): return r[hi[n]].strip()
    return ''
def norm(s): return s.lower().strip()
for f in sorted(glob.glob(D+'*.txt')):
    d=json.load(open(f));v=d['values'];rng=d['range']
    hdr=[h.replace('\n',' ').strip() for h in v[0]]
    hi={}
    for i,h in enumerate(hdr):
        if h and h not in hi: hi[h]=i
    sheet=rng.split('!')[0].strip("' ").strip()
    for r in v[1:]:
        code=g(r,hi,'MÃ CĂN','Mã Căn').replace('\n','').strip().upper()
        if not re.match(r'^[A-Z]+\d*\.\w+',code): continue
        st=norm(g(r,hi,'TRẠNG THÁI'))
        if 'đã' in st: continue
        pr=g(r,hi,'GIÁ BÁN','GIÁ').replace(',','.')
        m=re.match(r'^\s*([\d.]+)',pr)
        if not m: continue
        p=m.group(1)
        if p.count('.')==1 and len(p.split('.')[1])==3: p=p.replace('.','')
        try: p=float(p)
        except: continue
        if p<50: p*=1000  # tỷ -> triệu
        if p<800 or p>30000: continue
        key=code
        if key in seen: continue
        seen.add(key)
        typ={'STU':'Studio','1N':'1PN',' 1N+1':'1PN+1','1N+1':'1PN+1','2N2VS':'2PN','2PN+1':'2PN+1'}.get(sheet,sheet)
        lt=g(r,hi,'LOẠI CĂN')
        if sheet=='2N2VS' and lt and '1' in lt and '+' in lt: typ='2PN+1'
        tower=g(r,hi,'TÒA','TOÀ').upper().replace(' ','') or code.split('.')[0]
        m2=re.match(r'^([A-Z]+\d*)\.(\w+)',code); suf=m2.group(2)
        floor=g(r,hi,'TẦNG') if 'TẦNG' in hi and hi['TẦNG']>=17 else ''
        # use the later TẦNG column (index>=17)
        idxs=[i for i,h in enumerate(hdr) if h=='TẦNG' and i>=15]
        floor=r[idxs[0]].strip() if idxs and idxs[0]<len(r) else ''
        if not floor.isdigit():
            dg=re.match(r'^(\d+)',suf)
            s=dg.group(1) if dg else ''
            if len(s)==6: floor=s[2:4]
            elif len(s)==4: floor=s[:2]
            elif len(s)>=4 and re.match(r'^\d{4}A',suf): floor=s[2:4] if len(s)>=4 else ''
            else: floor=''
        floor=str(int(floor)) if floor.isdigit() and 0<int(floor)<60 else ''
        area=g(r,hi,'DIỆN TICH TT','DIỆN TICH','DIỆN TÍCH','Diện tích')
        am=re.match(r'^\s*([\d]+(?:[.,]\d+)?)',area); area=float(am.group(1).replace(',','.')) if am else None
        if area and (area<15 or area>200): area=None
        dr=g(r,hi,'HƯỚNG BC','HƯỚNG')
        if sheet==' 1N+1': dr=r[7].strip() if len(r)>7 else ''
        dr=dr.strip().capitalize()
        if len(dr)>15 or any(c.isdigit() for c in dr): dr=''
        furn=g(r,hi,'TÌNH TRẠNG ĐỒ','NỘI THẤT','BÀN GIAO') if sheet!='STU' else g(r,hi,'TÌNH TRẠNG')
        fl=furn.lower()
        furn='Full đồ' if 'full' in fl else 'Đồ cơ bản' if 'cơ bản' in fl else 'Nguyên bản' if 'nguyên' in fl else ''
        legal=norm(g(r,hi,'TÌNH TRẠNG PHÁP LÝ','Tình Trạng'))
        legal='Sẵn sổ' if 'có sổ' in legal else 'Chờ sổ' if 'chờ sổ' in legal else 'Chưa làm sổ' if 'chưa nộp' in legal else 'HĐMB' if 'bàn giao' in legal else ''
        loan=norm(g(r,hi,'TÌNH TRẠNG VAY','CHỦ NHÀ VAY'))
        loan='Không vay' if re.search(r'\b(ko|k|không|khong)\b',loan) else 'Có vay' if 'vay' in loan else ''
        fee=norm(g(r,hi,'NGƯỜI TRẢ PHÍ'))
        note=g(r,hi,'MÔ TẢ','TÌNH TRẠNG','GHI CHÚ','a').lower()
        last=note.strip().split('\n')[-1] if note else ''
        if 'khách' in fee: pl='giá thu về'
        elif 'chủ' in fee: pl='bao phí'
        elif 'thương' in fee: pl='thương lượng'
        elif re.search(r'\d\s*(bp|bao phí)',last): pl='bao phí'
        else: pl='giá thu về'
        zone=g(r,hi,'PHÂN KHU','P.KHU').upper().replace(' ','')
        if not zone or len(zone)>6: zone=re.match(r'^[A-Z]+\d?',tower).group(0) if re.match(r'^[A-Z]+\d?',tower) else ''
        pre=m2.group(1); ds=re.match(r'^(\d+)',suf); ds=ds.group(1) if ds else ''
        twf=pre+'.'+ds[:2] if len(ds)==6 else pre
        zone=pre if pre in('SA','GS') or pre.startswith('S') and len(pre)==2 else re.sub(r'\d','',pre)
        vw=''
        if len(ds)==6:
            b=B.get(pre+'.'+ds[:2]+ds[4:6])
            if b:
                if not area and b['a']:
                    try: area=float(b['a'].replace(',','.'))
                    except: pass
                if not dr: dr=b['d'].capitalize()
                vw=b['vw']
        tower=twf
        i=mkid(code,typ); dt=r[0].strip() if r and re.match(r'^\d{1,2}/\d{1,2}$',r[0].strip()) else ''
        X={}
        if FULL:
            nt=[x.strip() for x in note.split('\n') if x.strip()] if note else []
            X=dict(c=code,ph=re.sub(r'\s*\n\s*',' / ',g(r,hi,'SĐT','SĐT CHỦ NHÀ','SỐ ĐIỆN THOẠI')),on=g(r,hi,'TÊN CHỦ NHÀ'),nt=' | '.join(g(r,hi,'MÔ TẢ','TÌNH TRẠNG','GHI CHÚ','a').split('\n')[-2:])[:220])
        out.append(dict(**X,i=i,nw=PREV.get(i,TODAY if PREV else ''),u=dt,vw=vw,t=typ,tw=tower,z=zone,a=area,f=floor,d=dr,n=furn,l=legal,v=loan,p=round(p),pl=pl))
from collections import Counter
print(len(out),Counter(o['t'] for o in out),Counter(o['z'] for o in out).most_common(20),Counter(o['tw'] for o in out).most_common(40),file=sys.stderr)
json.dump({'at':(datetime.datetime.now(datetime.UTC).replace(tzinfo=None)+datetime.timedelta(hours=7)).strftime('%H:%M %d/%m/%Y'),'u':out},open(OUT,'w'),ensure_ascii=False,separators=(',',':'))
