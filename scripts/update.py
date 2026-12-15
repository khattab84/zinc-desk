"""Daily refresh: LME zinc price/stocks (Westmetall) + news headlines (Google News RSS). Keeps old data on failure."""
import json,re,urllib.request,urllib.parse as up,datetime as dt,email.utils as eu,xml.etree.ElementTree as ET
H={"User-Agent":"Mozilla/5.0 (zinc-dashboard)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode("utf-8","ignore")
def load(p): return json.load(open(p,encoding="utf-8"))
def save(p,o): json.dump(o,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def num(x): return float(x.replace(",","")) if re.fullmatch(r"-?[\d,]+(\.\d+)?",x) else None

TODAY=dt.date.today().isoformat(); ST=load("data/status.json")["sources"]
def mark(k,ok,err=""):
    s=ST[k]; s["ok"]=ok; s["err"]=err
    if ok: s["updated"]=TODAY

def prices():
    html=get("https://www.westmetall.com/en/markdaten.php")
    d=re.search(r"(\d{1,2})\. (\w+) (\d{4})",html); date=dt.datetime.strptime(" ".join(d.groups()),"%d %B %Y").strftime("%Y-%m-%d")
    rec={"d":date}
    for r in re.findall(r"<tr.*?</tr>",html,re.S):
        c=[re.sub(r"<.*?>","",x).strip() for x in re.findall(r"<t[dh].*?</t[dh]>",r,re.S)]
        if not c or not c[0].startswith("Zinc"): continue
        n=[v for v in map(num,c[1:]) if v is not None]
        if len(n)>=2 and 1000<n[0]<20000 and "cash" not in rec: rec["cash"],rec["m3"]=n[0],n[1]
        elif n and n[0]>20000: rec["stock"]=n[0]
    assert "cash" in rec,"price row not found: page layout changed"
    p=load("data/prices.json"); h=[x for x in p["history"] if x["d"]!=date]+[rec]
    p["history"]=sorted(h,key=lambda x:x["d"])[-500:]; save("data/prices.json",p)
    mark("westmetall","stock" in rec,"" if "stock" in rec else "stock row not found: page layout changed")

Q=[("zinc price LME","en"),("zinc smelter concentrate treatment charges","en"),("zinc Africa OR Egypt OR Gamsberg OR Kipushi","en"),("الزنك الأسعار العالمية","ar")]
CAT=[("africa",("africa","egypt","gamsberg","kipushi","namibia")),("china",("china","chinese","smm")),("supply",("smelter","mine","output","concentrate","treatment","tc ","budel","supply")),("price",("price","lme","stocks","inventor"))]
def news():
    items,seen,cnt,err=[],set(),{"en":0,"ar":0},{}
    for q,l in Q:
        loc=("hl=en-US&gl=US&ceid=US:en" if l=="en" else "hl=ar&gl=EG&ceid=EG:ar")
        try: root=ET.fromstring(get(f"https://news.google.com/rss/search?q={up.quote(q+' when:14d')}&{loc}"))
        except Exception as e: err[l]=f"feed error: {e}"; continue
        for it in root.iter("item"):
            t=it.findtext("title","");s=it.findtext("source","") or ""
            if s and t.endswith(" - "+s): t=t[:-len(s)-3]
            if t in seen: continue
            seen.add(t); lo=t.lower(); cnt[l]+=1
            c=next((k for k,w in CAT if any(x in lo for x in w)),"price")
            d=eu.parsedate_to_datetime(it.findtext("pubDate")).strftime("%Y-%m-%d")
            items.append({"t":t,"u":it.findtext("link"),"s":s,"d":d,"l":l,"c":c})
    old=load("data/news.json")["items"]
    for l in ("en","ar"):
        ok=cnt[l]>0 and l not in err
        mark("news_"+l,ok,"" if ok else err.get(l,"0 items parsed: RSS format or query changed"))
        if not ok: items+=[x for x in old if x["l"]==l]
    items.sort(key=lambda x:x["d"],reverse=True)
    save("data/news.json",{"updated":dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),"items":items[:60]})

for f in (prices,news):
    try: f()
    except Exception as e:
        print("WARN",f.__name__,e)
        for k in (["westmetall"] if f is prices else ["news_en","news_ar"]): mark(k,False,str(e)[:140])
save("data/status.json",{"sources":ST})
