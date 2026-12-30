"""Daily refresh: LME zinc price/stocks (Westmetall) + news headlines (Google News RSS). Keeps old data on failure."""
import os,sys,hashlib,json,re,urllib.request,urllib.parse as up,datetime as dt,email.utils as eu,xml.etree.ElementTree as ET
H={"User-Agent":"Mozilla/5.0 (zinc-dashboard)"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode("utf-8","ignore")
def load(p): return json.load(open(p,encoding="utf-8"))
def save(p,o): json.dump(o,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def num(x): return float(x.replace(",","")) if re.fullmatch(r"-?[\d,]+(\.\d+)?",x) else None

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from classify import classify
import notifier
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

Q=[("zinc price LME","en"),("zinc smelter concentrate treatment charges","en"),("zinc Africa OR Gamsberg OR Kipushi OR Nyrstar","en"),("galvanized steel zinc demand","en"),("copper aluminium LME base metals price","en"),
   ("Egypt customs imports steel metals duty","en"),("Suez Canal Red Sea Hormuz shipping freight","en"),("الزنك الأسعار العالمية","ar"),("مصر الجمارك استيراد المعادن الدولار الجنيه","ar"),("قناة السويس البحر الأحمر الملاحة الشحن","ar")]
EGW=("egypt","suez","red sea","مصر","المصري","السويس","البحر الأحمر","الجنيه")
RK=("tariff","duty","duties","export ban","export tax","quota","anti-dumping","antidumping","sanction","strike","force majeure","shutdown","closure","halt","disruption","attack","reroute","customs","رسوم","حظر","جمارك","الجمارك","إغلاق","إضراب","عقوبات","تحويل مسار","هجوم","قيود")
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
            seen.add(t); cnt[l]+=1
            c=classify(t)
            if not c: continue
            d=eu.parsedate_to_datetime(it.findtext("pubDate")).strftime("%Y-%m-%d")
            items.append({"t":t,"u":it.findtext("link"),"s":s,"d":d,"l":l,**c})
    old=load("data/news.json")["items"]
    for l in ("en","ar"):
        ok=cnt[l]>0 and l not in err
        mark("news_"+l,ok,"" if ok else err.get(l,"0 items parsed: RSS format or query changed"))
        if not ok: items+=[x for x in old if x["l"]==l]
    items.sort(key=lambda x:x["d"],reverse=True)
    per,out={},[]
    for x in items:
        per[x["c"]]=per.get(x["c"],0)+1
        if per[x["c"]]<=20: out.append(x)
    save("data/news.json",{"updated":dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),"items":out})

ST.setdefault("fx",{"name":"USD/EGP (ExchangeRate-API)","url":"https://www.exchangerate-api.com/docs/free","ok":True,"err":"","updated":""})
def fx():
    j=json.loads(get("https://open.er-api.com/v6/latest/USD")); r=float(j["rates"]["EGP"])
    d=dt.datetime.fromtimestamp(j["time_last_update_unix"],dt.timezone.utc).strftime("%Y-%m-%d")
    q=load("data/fx.json"); q["history"]=([x for x in q["history"] if x["d"]!=d]+[{"d":d,"usdegp":r}])[-90:]; save("data/fx.json",q); mark("fx",True)

def post(u,o,h={}):
    urllib.request.urlopen(urllib.request.Request(u,json.dumps(o).encode(),{**H,"Content-Type":"application/json",**h}),timeout=30)
def notify(new):
    txt="\n".join(("🔴 " if a["lvl"]=="high" else "🟡 ")+a["ar"]+(" — "+a["u"] if a["u"] else "") for a in new)
    title=f"Zinc Desk — {len(new)} تنبيه · {TODAY}"
    repo,tok,own=os.environ.get("GITHUB_REPOSITORY"),os.environ.get("GITHUB_TOKEN"),os.environ.get("GITHUB_REPOSITORY_OWNER","")
    try:
        if repo and tok: post(f"https://api.github.com/repos/{repo}/issues",{"title":title,"body":f"@{own}\n\n{txt}\n\nhttps://{own}.github.io/{repo.split('/')[1]}/"},{"Authorization":"Bearer "+tok,"Accept":"application/vnd.github+json"})
    except Exception as e: print("WARN issue",e)
    try:
        t,c=os.environ.get("TG_TOKEN"),os.environ.get("TG_CHAT")
        if t and c: post(f"https://api.telegram.org/bot{t}/sendMessage",{"chat_id":c,"text":title+"\n"+txt,"disable_web_page_preview":True})
    except Exception as e: print("WARN telegram",e)
    try: instant(new)
    except Exception as e: print("WARN instant",e)

DIGEST_CRON="0 6 * * *"
def deliver(subject,wa,txt,html):
    for name,fn in (("email",lambda:notifier.send_email(subject,txt,html)),("whatsapp",lambda:notifier.send_whatsapp(wa))):
        try:
            r=fn(); print(name,"->","not configured (skipped)" if r is None else "sent: "+(r if isinstance(r,str) else "ok"))
        except Exception as e: print("WARN",name,type(e).__name__,str(e)[:140])
def instant(new):
    hi=[a for a in new if a["lvl"]=="high" and not a["k"].startswith("src")]
    if hi: deliver(*notifier.build_instant(hi))
def run_digest(A):
    test=os.environ.get("NOTIFY_TEST")=="true"
    if not(test or os.environ.get("EVENT_SCHEDULE")==DIGEST_CRON or os.environ.get("DIGEST")=="true"): return
    s,wa,txt,html=notifier.build_digest(load("data/prices.json")["history"],load("data/fx.json")["history"],load("data/news.json")["items"],A,TODAY)
    if test: s="[TEST] "+s; wa="[TEST]\n"+wa
    deliver(s,wa,txt,html)

def alerts():
    P=load("data/prices.json")["history"]; F=load("data/fx.json")["history"]; N=load("data/news.json")["items"]; A=[]
    def add(k,l,ar,en,u=""): A.append({"k":k,"lvl":l,"ar":ar,"en":en,"u":u})
    if len(P)>=2:
        a,b=P[-2],P[-1]; ch=(b["cash"]/a["cash"]-1)*100
        if abs(ch)>=2: add("mv"+b["d"],"high" if abs(ch)>=3 else "watch",f"الزنك النقدي {ch:+.1f}% في {b['d']} إلى {b['cash']:,.0f} دولار/طن",f"Zinc cash {ch:+.1f}% on {b['d']} to ${b['cash']:,.0f}/t")
        if a.get("m3") and b.get("m3") and (a["cash"]-a["m3"])*(b["cash"]-b["m3"])<0:
            add("sp"+b["d"],"watch","انقلاب هيكل الأجل بين النقدي وعقد 3 أشهر (Backwardation/Contango)","Cash/3M structure flipped (backwardation/contango)")
        s=[x for x in P if x.get("stock")]
        if len(s)>=2 and s[-2]["stock"]:
            sc=(s[-1]["stock"]/s[-2]["stock"]-1)*100
            if abs(sc)>=5: add("sk"+s[-1]["d"],"watch",f"مخزونات LME {sc:+.1f}% إلى {s[-1]['stock']:,.0f} طن",f"LME stocks {sc:+.1f}% to {s[-1]['stock']:,.0f} t")
    w=P[-30:]
    if len(w)>=10:
        if w[-1]["cash"]>=max(x["cash"] for x in w): add("hi"+w[-1]["d"],"watch","أعلى سعر نقدي في آخر 30 قراءة","Highest cash price of the last 30 readings")
        if w[-1]["cash"]<=min(x["cash"] for x in w): add("lo"+w[-1]["d"],"watch","أدنى سعر نقدي في آخر 30 قراءة","Lowest cash price of the last 30 readings")
    if len(F)>=2:
        fc=(F[-1]["usdegp"]/F[-2]["usdegp"]-1)*100
        if abs(fc)>=1: add("fx"+F[-1]["d"],"high",f"الدولار/الجنيه {fc:+.1f}% إلى {F[-1]['usdegp']:.2f}: يؤثر على تكلفة الاستيراد",f"USD/EGP {fc:+.1f}% to {F[-1]['usdegp']:.2f}: affects import cost")
    for k,s in ST.items():
        if not s.get("ok",True): add(f"src{k}{TODAY}","high",f"مصدر متوقف ويحتاج تحديثاً: {s['name']}",f"Source needs update: {s['name']}",s["url"])
    cut=(dt.date.today()-dt.timedelta(days=2)).isoformat(); n=0
    GLb={"egypt":"مصر","shipping":"ملاحة","zinc":"زنك","metals":"معادن"}
    for it in N:
        lo=it["t"].lower(); g=it.get("c"); rk=any(w in lo for w in RK)
        if it["d"]<cut or n>=6 or not(rk or g=="egypt"): continue
        lvl="high" if (g=="egypt" or (g in("shipping","zinc") and rk)) else "watch"
        n+=1; add("n"+hashlib.md5(it["t"].encode()).hexdigest()[:8],lvl,(f"[{GLb[g]}] " if g in GLb else "")+it["t"],it["t"],it["u"])
    old=load("data/alerts.json"); sent={k:v for k,v in old.get("sent",{}).items() if v>=(dt.date.today()-dt.timedelta(days=14)).isoformat()}
    new=[a for a in A if a["k"] not in sent]
    for a in new: sent[a["k"]]=TODAY
    save("data/alerts.json",{"date":TODAY,"items":A,"sent":sent})
    if new: notify(new)
    return A

def main():
    KEYS={"prices":["westmetall"],"news":["news_en","news_ar"],"fx":["fx"]}
    for f in (prices,news,fx):
        try: f()
        except Exception as e:
            print("WARN",f.__name__,e)
            for k in KEYS[f.__name__]: mark(k,False,str(e)[:140])
    save("data/status.json",{"sources":ST})
    A=[]
    try: A=alerts()
    except Exception as e: print("WARN alerts",e)
    try: run_digest(A)
    except Exception as e: print("WARN digest",e)

if __name__=="__main__": main()
