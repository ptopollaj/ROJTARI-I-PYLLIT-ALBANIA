import csv, io, json, os, re, urllib.request
from datetime import datetime, timezone
from pathlib import Path
key=os.environ['NASA_MAP_KEY'].strip()
if not re.fullmatch(r'[a-fA-F0-9]{32}',key): raise SystemExit('MAP_KEY invalid')
root=Path(__file__).resolve().parent
sources=['VIIRS_NOAA20_NRT','VIIRS_NOAA21_NRT']
def load(name,default):
 p=root/name
 return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
def save(name,obj):
 p=root/name; t=p.with_suffix('.tmp'); t.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8'); t.replace(p)
old=load('data.json',{}); archive=load('archive.json',[])
rows=[]; ok=[]; errors=[]
for source in sources:
 try:
  url=f'https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/19.2,39.6,21.1,42.7/2'
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'ForestGuardianLRE/1.0'}),timeout=60) as r: raw=r.read().decode('utf-8-sig')
  batch=[]
  if raw.strip().lower() not in ('no data','no data.','error in processing: no data.'):
   reader=csv.DictReader(io.StringIO(raw))
   if not {'latitude','longitude','acq_date','acq_time','frp'}.issubset(reader.fieldnames or []): raise ValueError('Invalid CSV')
   for r in reader:
    float(r['latitude']); float(r['longitude']); float(r['frp']); r['source']=source; batch.append(r)
  rows.extend(batch); ok.append(source)
 except Exception as e: errors.append(source+': '+type(e).__name__)
def ident(r): return tuple(r.get(k,'') for k in ('source','latitude','longitude','acq_date','acq_time'))
merged={ident(r):r for r in archive+rows}
save('archive.json',list(merged.values()))
save('data.json',dict(rows=rows+[r for r in old.get('rows',[]) if r.get('source') not in ok],updated=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC'),errors=errors,busy=False,ok_sources=ok,stale=len(ok)!=len(sources)))
print('NASA:',len(rows),'detections;',len(ok),'sources OK')
