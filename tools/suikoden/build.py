import sys,re,json,os,csv,unicodedata,urllib.request,html
rows=json.load(open(sys.argv[1])); OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
BASE='https://www.kuniyoshiproject.com/'
CN_FIX={'S2.70':['Ruan Xiaowu'],'S2.55':['Zhang Qing (gardener)'],'S2.5':['Sun Erniang'],'S2.3':['Gu Dasao','An Daoquan'],'S2.39':['Lu Zhishen'],'Li Qui':'Li Kui','Hán Tāo':'Han Tao','Z hu Wu':'Zhu Wu'}
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode()
    s=re.sub(r'^The goodwife ','',s)
    return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def parse(text):
    text=re.sub(r'nam\s+e\b','name',text)
    ents=[]
    segs=re.split(r'Japanese names?\s*:',text)[1:]
    for seg in segs:
        jp=seg.split('Chinese name')[0]
        kanji=re.findall(r'\(([^)]*)\)',jp)
        jpn=re.sub(r'\([^)]*\)','',jp).strip(' ,')
        m=re.search(r'Chinese names?\s*:\s*(.*?)\s*Scene\s*:',seg)
        cn=m.group(1).strip() if m else ''
        sc=re.search(r'Scene\s*:\s*(.*?)\s*(Robinson\s*:|NOTE|I am grateful|“Robinson”|$)',seg)
        rob=re.search(r'Robinson\s*:\s*(S2\.\d+)',seg); kl=re.search(r'Klompmakers\s*:\s*(\w+)',seg)
        note=re.search(r'NOTE\s*:\s*(.*?)(“Robinson”|$)',seg)
        rob=rob and rob.group(1)
        jps=[x.strip() for x in re.split(r'\s+and\s+',jpn)]
        cns=CN_FIX.get(rob) or [CN_FIX.get(x.strip(),x.strip()) for x in re.split(r'\s+and\s+',cn)]
        heroes=[dict(chinese=c,japanese=j) for j,c in zip(jps,cns)]
        ents.append(dict(heroes=heroes,kanji=[k.strip() for k in kanji],robinson=rob,klompmakers=kl and kl.group(1),
                         scene=sc and sc.group(1).strip(),note=note and note.group(1).strip()))
    return ents
def num(r): return r.replace('S2.','')
out=[]; last=None; by_rob={}; part4n=0
for r in rows:
    if r['w']<200: continue
    ents=parse(r['text'])
    if ents:
        kind='primary'; last=ents
        for e in ents:
            if e['robinson']: by_rob[e['robinson']]=e
        if r['part']=='IV':
            for e in ents: part4n+=1; e['robinson']=e['robinson'] or f'IV.{part4n}'
        alt_of=None; desc=''
    else:
        ref=re.search(r'\b(S2\.\d+)',r['text'])
        ents=[by_rob[ref.group(1)]] if ref and ref.group(1) in by_rob else last
        kind='alternate'; desc=re.sub(r'\s*“Robinson”.*','',r['text']).strip()
    # repeated single-sheet that's also shown in a diptych/triptych elsewhere also counts as an alternate
    heroes=[h for e in ents for h in e['heroes']]
    robs=[e['robinson'] for e in ents]
    out.append(dict(part=r['part'],source=BASE+r['src'],kind=kind,alt_description=desc,
        layout={1:'single',2:'diptych'}.get(len(ents),'triptych') if len(ents)>1 or True else '',
        sheets=len(ents),heroes=heroes,entries=ents,robinson=robs))
# multi-hero single sheets: layout by sheet count, heroes may be >1 on a sheet
for o in out:
    o['layout']={1:'single sheet',2:'diptych (2 sheets)',3:'triptych (3 sheets)'}[o['sheets']]
# filenames
used={}
for o in out:
    hs='+'.join(slug(h['chinese']) for h in o['heroes'])
    rb='S2-'+'+'.join(num(x) for x in o['robinson']) if o['robinson'][0].startswith('S2') else o['robinson'][0].replace('.','-')
    base=f'{hs}__{rb}'
    used[base]=used.get(base,0)+1
    o['file']=base+('' if used[base]==1 else f'__alt{used[base]-1}')+'.jpg'
# download
for o in out:
    p=os.path.join(OUT,o['file'])
    if not os.path.exists(p):
        req=urllib.request.Request(o['source'],headers={'User-Agent':'Mozilla/5.0'})
        open(p,'wb').write(urllib.request.urlopen(req,timeout=60).read())
json.dump(out,open(os.path.join(OUT,'manifest.json'),'w'),ensure_ascii=False,indent=1)
with open(os.path.join(OUT,'manifest.csv'),'w',newline='') as f:
    w=csv.writer(f); w.writerow(['file','heroes_chinese','heroes_japanese','robinson','layout','kind','alt_description','part','source'])
    for o in out: w.writerow([o['file'],' + '.join(h['chinese'] for h in o['heroes']),' + '.join(h['japanese'] for h in o['heroes']),' '.join(o['robinson']),o['layout'],o['kind'],o['alt_description'],o['part'],o['source']])
# per-hero index
idx={}
for o in out:
    for h in o['heroes']:
        k=slug(h['chinese']); idx.setdefault(k,dict(chinese=h['chinese'],japanese=h['japanese'],files=[]))['files'].append(o['file'])
json.dump(idx,open(os.path.join(OUT,'heroes.json'),'w'),ensure_ascii=False,indent=1)
print(len(out),'images;',len(idx),'heroes')
for k,v in sorted(idx.items()): print(f"{v['chinese']:18} {len(v['files'])}  {', '.join(v['files'])}")
