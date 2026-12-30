"""Email (SMTP) + WhatsApp (CallMeBot) delivery and message builders.
Phone numbers, addresses and keys come ONLY from environment variables (GitHub Secrets) - never from code or data files."""
import os,ssl,smtplib,html as H,urllib.request,urllib.parse as up
from email.message import EmailMessage
UA={"User-Agent":"Mozilla/5.0 (zinc-dashboard)"}
GL={"zinc":("الزنك","Zinc"),"metals":("معادن","Metals"),"egypt":("مصر","Egypt"),"shipping":("ملاحة","Shipping")}
fm=lambda v,d=0:f"{v:,.{d}f}"
def short(s,n): s=" ".join(str(s).split()); return s if len(s)<=n else s[:n-1]+"…"

def site_url():
    own=os.environ.get("GITHUB_REPOSITORY_OWNER",""); repo=os.environ.get("GITHUB_REPOSITORY","")
    return f"https://{own}.github.io/{repo.split('/')[1]}/" if own and "/" in repo else ""

def send_email(subject,text,html_body=None):
    to=os.environ.get("ALERT_EMAIL_TO","").strip(); host=os.environ.get("SMTP_HOST","").strip()
    if not(to and host): return None
    port=int(os.environ.get("SMTP_PORT") or 465); user=os.environ.get("SMTP_USER",""); pw=os.environ.get("SMTP_PASS","")
    m=EmailMessage(); m["Subject"]=subject; m["From"]=os.environ.get("MAIL_FROM") or user or to; m["To"]=to
    m.set_content(text)
    if html_body: m.add_alternative(html_body,subtype="html")
    ctx=ssl.create_default_context()
    if port==465: s=smtplib.SMTP_SSL(host,port,context=ctx,timeout=30)
    else:
        s=smtplib.SMTP(host,port,timeout=30)
        if os.environ.get("SMTP_TLS","1")!="0": s.starttls(context=ctx)
    with s:
        if user: s.login(user,pw)
        s.send_message(m)
    return True

def send_whatsapp(text):
    ph=os.environ.get("WA_TO","").strip(); key=os.environ.get("CALLMEBOT_APIKEY","").strip()
    if not(ph and key): return None
    if not ph.startswith("+"): ph="+"+ph
    base=os.environ.get("CALLMEBOT_URL","https://api.callmebot.com/whatsapp.php")
    q=up.urlencode({"phone":ph,"text":text[:1400],"apikey":key})
    body=urllib.request.urlopen(urllib.request.Request(base+"?"+q,headers=UA),timeout=30).read().decode("utf-8","ignore")
    clean=" ".join(up.unquote(body).split())
    if "error" in clean.lower(): raise RuntimeError("callmebot replied: "+clean[:120])
    return clean[:80] or "ok"

def _facts(P,FX):
    l=P[-1]; p=P[-2] if len(P)>1 else None
    ch=(l["cash"]/p["cash"]-1)*100 if p else None
    fx=FX[-1]["usdegp"] if FX else None
    fxc=(FX[-1]["usdegp"]/FX[-2]["usdegp"]-1)*100 if len(FX)>1 else None
    stock=next((x["stock"] for x in reversed(P) if x.get("stock")),None)
    return l,ch,fx,fxc,stock
arrow=lambda v:"" if v is None else ("▲" if v>=0 else "▼")

def build_digest(P,FX,N,A,today):
    A=[x for x in A if not x['k'].startswith('n')]  # news alerts already appear in the news sections
    l,ch,fx,fxc,stock=_facts(P,FX); site=site_url()
    eg=[i for i in N if i.get("c") in("egypt","shipping")][:3]
    zn=[i for i in N if i.get("c")=="zinc"][:3]; mt=[i for i in N if i.get("c")=="metals"][:2]
    px=f"{fm(l['cash'])} دولار/طن"+(f" ({arrow(ch)}{abs(ch):.1f}%)" if ch is not None else "")
    m3=f" | 3 أشهر: {fm(l['m3'])}" if l.get("m3") else ""
    egp=f"{fm(l['cash']*fx)} جنيه/طن" if fx else None
    head=f"📊 Zinc Desk — {today}"
    lines=[head,f"🔹 الزنك النقدي: {px}{m3} (LME {l['d']})"]
    if stock: lines.append(f"🔹 مخزونات LME: {fm(stock)} طن")
    if fx: lines.append(f"🔹 الدولار/الجنيه: {fx:.2f}"+(f" ({fxc:+.1f}%)" if fxc is not None else "")+f" ← الزنك ≈ {egp}")
    if A:
        lines.append("⚠️ تنبيهات:")
        lines+=[("🔴 " if a["lvl"]=="high" else "🟡 ")+short(a["ar"],110) for a in A[:5]]
    if eg: lines.append("🇪🇬 مصر والملاحة:"); lines+=["• "+short(i["t"],105) for i in eg]
    if zn: lines.append("🔩 أخبار الزنك:"); lines+=["• "+short(i["t"],105) for i in zn]
    if site: lines.append("🔗 "+site)
    wa="\n".join(lines)
    while len(wa)>1300 and len(lines)>4: lines.pop(-2 if site else -1); wa="\n".join(lines)

    # ---- plain text + HTML email ----
    def tl(i): return f"- {i['t']} ({i.get('s','')}, {i['d']})\n  الصلة: {(i.get('n') or {}).get('ar','')}\n  {i['u']}"
    txt=[head,"",lines[1]]+([lines[2]] if stock else [])+([ln for ln in lines if ln.startswith("🔹 الدولار")])
    if A: txt+=["","التنبيهات:"]+[("[هام] " if a["lvl"]=="high" else "[مراقبة] ")+a["ar"] for a in A]
    for title,items in (("مصر والملاحة",eg),("أخبار الزنك",zn),("معادن أخرى مؤثرة",mt)):
        if items: txt+=["",title+":"]+[tl(i) for i in items]
    if site: txt+=["","لوحة المتابعة: "+site]
    e=H.escape
    def row(i): return f'<tr><td style="padding:8px 0;border-bottom:1px solid #2B2618"><a href="{e(i["u"])}" style="color:#F3F0EB;text-decoration:none;font-weight:600">{e(i["t"])}</a><br><span style="color:#9796A3;font-size:12px">{e(i.get("s",""))} · {e(i["d"])}</span><br><span style="color:#B4A487;font-size:13px">الصلة بالزنك: {e((i.get("n") or {}).get("ar",""))}</span></td></tr>'
    def sec(t,items): return (f'<h3 style="color:#C9A55A;margin:22px 0 4px;font-size:15px">{e(t)}</h3><table width="100%" cellpadding="0" cellspacing="0">'+"".join(row(i) for i in items)+"</table>") if items else ""
    kp=[("الزنك النقدي",px),("عقد 3 أشهر",fm(l["m3"])+" دولار/طن" if l.get("m3") else "—"),("مخزونات LME",fm(stock)+" طن" if stock else "—"),("الدولار/الجنيه",f"{fx:.2f}" if fx else "—"),("الزنك بالجنيه",egp or "—")]
    kph="".join(f'<td style="padding:10px;border:1px solid #2B2618;background:#0E0D0A;text-align:center"><div style="color:#B4A487;font-size:12px">{e(k)}</div><div style="color:#C9A55A;font-size:16px;font-weight:700">{e(v)}</div></td>' for k,v in kp)
    al="".join(f'<div style="padding:8px 12px;margin:5px 0;background:#0E0D0A;border-right:4px solid {"#C97B66" if a["lvl"]=="high" else "#826837"}">{e(a["ar"])}</div>' for a in A)
    htm=f'''<!doctype html><html dir="rtl" lang="ar"><body style="margin:0;background:#000;color:#F3F0EB;font-family:Tahoma,Arial,sans-serif"><div style="max-width:680px;margin:0 auto;padding:22px">
<div style="border-bottom:3px solid #826837;padding-bottom:10px"><b style="font-size:20px">Zinc Desk</b> <span style="color:#B4A487">— CYPRO METAL · {e(today)}</span></div>
<table width="100%" cellspacing="6" style="margin-top:14px"><tr>{kph}</tr></table>
<p style="color:#B4A487;font-size:12px">آخر سعر رسمي منشور من LME بتاريخ {e(l["d"])}</p>
{('<h3 style="color:#C9A55A;margin:20px 0 4px;font-size:15px">تنبيهات اليوم</h3>'+al) if A else ""}
{sec("مصر والملاحة",eg)}{sec("أخبار الزنك",zn)}{sec("معادن أخرى مؤثرة على الزنك",mt)}
{f'<p style="margin-top:24px"><a href="{e(site)}" style="color:#C9A55A">فتح لوحة المتابعة ↗</a></p>' if site else ""}
<p style="color:#9796A3;font-size:11px;margin-top:20px">للاطلاع فقط وليست نصيحة استثمارية. ملاحظات الصلة بالزنك تُولَّد آلياً بقواعد كلمات مفتاحية.</p></div></body></html>'''
    chs=f"{ch:+.1f}%" if ch is not None else ""
    subject=f"Zinc Desk | {today} | زنك {fm(l['cash'])}$ {chs}".strip()
    return subject,wa,"\n".join(txt),htm

def build_instant(items):
    site=site_url(); first=short(items[0]["ar"],70)
    subject=f"🔴 تنبيه زنك ({len(items)}): {first}"
    wa="\n".join(["🔴 تنبيه Zinc Desk"]+[short(a["ar"],150) for a in items[:5]]+(["🔗 "+site] if site else []))
    txt="\n".join(["تنبيهات جديدة:",""]+[f"- {a['ar']}"+(f"\n  {a['u']}" if a.get("u") else "") for a in items]+(["","لوحة المتابعة: "+site] if site else []))
    e=H.escape
    htm='<html dir="rtl" lang="ar"><body style="background:#000;color:#F3F0EB;font-family:Tahoma,Arial,sans-serif;padding:20px"><h3 style="color:#C97B66">تنبيه Zinc Desk</h3>'+"".join(f'<div style="padding:8px 12px;margin:6px 0;background:#0E0D0A;border-right:4px solid #C97B66">{e(a["ar"])}'+(f' <a href="{e(a["u"])}" style="color:#C9A55A">↗</a>' if a.get("u") else "")+"</div>" for a in items)+(f'<p><a href="{e(site)}" style="color:#C9A55A">لوحة المتابعة ↗</a></p>' if site else "")+"</body></html>"
    return subject,wa,txt,htm

def send_telegram(text):
    import json
    t,c=os.environ.get("TG_TOKEN","").strip(),os.environ.get("TG_CHAT","").strip()
    if not(t and c): return None
    base=os.environ.get("TG_URL","https://api.telegram.org")
    r=urllib.request.Request(f"{base}/bot{t}/sendMessage",data=json.dumps({"chat_id":c,"text":text[:4000],"disable_web_page_preview":True}).encode(),headers={"Content-Type":"application/json",**UA})
    urllib.request.urlopen(r,timeout=30).read(); return True
