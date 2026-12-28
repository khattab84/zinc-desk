"""Rule-based news classifier: group (zinc/metals/egypt/shipping), tags (china/africa) and a bilingual relevance note.
Edit the word lists below to tune. Returns None for items that are not relevant (dropped)."""
import re
def _has(lo,ws): return any(w in lo for w in ws)

DROP=("sunscreen","warne","medication","supplement","nanotechnolog","lemongrass","stock price, news","north korea","blood pressure","sahpra","honey badger","zuma","skin care","hat-tip")
ZN=("zinc","زنك","nyrstar","gamsberg","kipushi","korea zinc","rosh pinah","budel","ilzsg","vedanta zinc")
SHIP=("suez","red sea","hormuz","houthi","bab el","mandeb","freight rate","container rate","container futures","container shipping","shipping lines","shipping costs","shipping crisis","port congestion","cape of good hope","rerout","maritime","السويس","البحر الأحمر","هرمز","الملاحة","الحوثي","أسعار الشحن","الحاويات","باب المندب")
EGY=("egypt","مصر","المصري","المصرية","الجنيه"," egp")
EGY_TOPIC=("duty","duties","customs","tariff","import","export","scrap","steel","metal","pound","egp","currency","ban","quota","port","aluminium","aluminum","copper","zinc","رسوم","جمارك","استيراد","تصدير","الجنيه","المعادن","الصلب","الحديد","ميناء","موانئ","الدولار","النحاس","الألومنيوم")
CH=("china","chinese","shfe","smm","الصين","الصيني")
AF=("africa","gamsberg","kipushi","namibia","congo","أفريقيا","افريقيا")
LEAD=re.compile(r"\blead (price|prices|market|smelter|stocks|output|production|ingot|benchmark)|الرصاص")

METALS=[
 (("steel","hrc","rebar","galvaniz","stainless","الصلب","الحديد","جلفن"),
  "الفولاذ المجلفن من أهم استخدامات الزنك، فتحرّك أسعار الصلب وإنتاجه الطلب على الزنك.",
  "Galvanized steel is one of zinc's main uses, so steel prices and output move zinc demand."),
 (("copper","النحاس"),
  "النحاس مؤشر للطلب الصناعي والصين، ويتحرك غالباً مع الزنك ضمن المعادن الأساسية في LME.",
  "Copper is a gauge of industrial and Chinese demand and often moves with zinc among LME base metals."),
 (("aluminium","aluminum","الألومنيوم","الالومنيوم"),
  "معدن أساسي في LME يتأثر بنفس عوامل الطاقة والدولار والصين، وقد ينعكس على معنويات سوق الزنك.",
  "An LME base metal driven by the same energy, dollar and China factors; it can colour zinc sentiment."),
 (("nickel","النيكل"),
  "النيكل مرتبط بالفولاذ المقاوم للصدأ، ومؤشر على اتجاه الطلب الصناعي للمعادن.",
  "Nickel tracks stainless steel and is a read on industrial metals demand."),
 (("base metal","industrial metal","london metal","المعادن الأساسية","المعادن الصناعية","بورصة لندن","lme "),
  "اتجاه المعادن الأساسية ككل يؤثر على شهية المستثمرين وسعر الزنك.",
  "The base-metals complex as a whole shapes investor appetite and the zinc price."),
]
LEADN=("الرصاص والزنك يُستخرجان غالباً من خامات مشتركة، فتؤثر أخبار مناجمه ومصاهره على الزنك.",
       "Lead and zinc are often mined from shared ores, so lead mine and smelter news affects zinc.")
ZNN=[
 (("treatment charge","smelter","nyrstar","budel","مصهر","المصاهر","tc/rc"),
  "المصاهر ورسوم المعالجة تعكس شح المركزات وتؤثر على المعروض من الزنك المكرر.",
  "Smelters and treatment charges reflect concentrate tightness and refined zinc supply."),
 (("mine","mining","concentrate","gamsberg","kipushi","rosh pinah","منجم","مناجم","المركزات"),
  "إنتاج المناجم يحدد توفر المركزات للمصاهر لاحقاً.",
  "Mine output decides how much concentrate smelters will have."),
 (("china","chinese","shfe","smm","الصين","الصيني"),
  "الصين أكبر مستهلك ومنتج للزنك، وسياساتها وصادراتها تحرك السوق العالمي.",
  "China is the largest zinc consumer and producer; its policy and exports move the global market."),
 (("stock","inventor","warehouse","مخزون"),
  "المخزونات مؤشر على وفرة المعروض الفوري أو شحّه.",
  "Inventories signal whether prompt supply is ample or tight."),
 (("price","lme","forecast","outlook","benchmark","أسعار","سعر"),
  "حركة السعر والتوقعات إشارة مباشرة للتسعير والتحوط.",
  "Price action and forecasts are a direct input for pricing and hedging."),
 (("demand","consumption","galvaniz","الطلب","الاستهلاك"),
  "الطلب (الجلفنة والبناء) هو ما يستهلك الزنك المكرر.",
  "Demand (galvanizing, construction) is what absorbs refined zinc."),
]
SHIPN=("الملاحة والشحن تغيّر تكلفة وصول الزنك إلى مصر (CIF) ومواعيد التسليم.",
       "Shipping and navigation change the CIF cost and delivery timing of zinc into Egypt.")
EGYN=("خبر مصري: يؤثر على تكلفة الاستيراد أو التصدير (جمارك، عملة، قيود).",
      "Egypt item: affects import or export cost (customs, currency, restrictions).")
DEF=("خبر مباشر عن سوق الزنك.","A direct zinc market item.")

def classify(title):
    lo=" "+title.lower()+" "
    if _has(lo,DROP): return None
    tg=[k for k,w in (("china",CH),("africa",AF)) if _has(lo,w)]
    if _has(lo,ZN):
        n=next(((a,e) for ws,a,e in ZNN if _has(lo,ws)),DEF)
        if _has(lo,SHIP): tg.append("shipping")
        return {"c":"zinc","tg":tg,"n":{"ar":n[0],"en":n[1]}}
    if _has(lo,SHIP): return {"c":"shipping","tg":tg,"n":{"ar":SHIPN[0],"en":SHIPN[1]}}
    if _has(lo,EGY) and _has(lo,EGY_TOPIC): return {"c":"egypt","tg":tg,"n":{"ar":EGYN[0],"en":EGYN[1]}}
    for ws,a,e in METALS:
        if _has(lo,ws): return {"c":"metals","tg":tg,"n":{"ar":a,"en":e}}
    if LEAD.search(lo): return {"c":"metals","tg":tg,"n":{"ar":LEADN[0],"en":LEADN[1]}}
    return None
