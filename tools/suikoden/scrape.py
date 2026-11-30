import sys,re,html,json,os,urllib.request,urllib.parse
BASE='https://www.kuniyoshiproject.com/'
OUT=sys.argv[1]; CACHE=sys.argv[2]
os.makedirs(OUT,exist_ok=True); os.makedirs(CACHE,exist_ok=True)
def get(url):
    fn=os.path.join(CACHE,re.sub(r'[^A-Za-z0-9.]+','_',url)[-150:])
    if not os.path.exists(fn):
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
        open(fn,'wb').write(urllib.request.urlopen(req,timeout=60).read())
    return open(fn,'rb').read()
def clean(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
def fixsp(s): # word-export splits like "R yûtô", "Botsu -usen"
    return re.sub(r'\s+([-’])',r'\1',s)
rows=[]; page='The%20108%20Heroes%20of%20the%20Popular%20Suikoden,%20Part%20I.htm'; seen=set()
while page and page not in seen:
    seen.add(page)
    t=get(BASE+page).decode('cp1252',errors='replace')
    part=urllib.parse.unquote(page).split('Part ')[-1].replace('.htm','')
    t=re.sub(r'<(style|script|xml)[^>]*>.*?</\1>','',t,flags=re.S|re.I)
    t=re.sub(r'<!\[if gte vml.*?<!\[endif\]>','',t,flags=re.S)
    # split into chunks starting at each <img
    pieces=re.split(r'(?=<img\b)',t,flags=re.I)
    for p in pieces[1:]:
        src=re.search(r'src="([^"]+)"',p).group(1)
        w=int(re.search(r'width=(\d+)',p).group(1))
        # text until next image
        txt=fixsp(clean(re.sub(r'<img[^>]*>','',p)))
        rows.append(dict(part=part,src=src,w=w,text=txt))
    nxt=re.search(r'href="([^"]*Suikoden[^"]*Part%20[IVX]+\.htm)"[^>]*>(?:(?!</a>).)*?(?:CLICK HERE|NEXT|GO TO)',t,re.S|re.I)
    links=[h for h in re.findall(r'href="([^"]*Suikoden,%20Part%20[IVX]+\.htm)"',t) if h not in seen]
    page=links[-1] if links else None
json.dump(rows,open(os.path.join(CACHE,'rows.json'),'w'),ensure_ascii=False,indent=1)
print(len(rows),'rows; parts',sorted(seen))
