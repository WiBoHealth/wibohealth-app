"""Foods pilot (branch foods-pilot-20, 2026-12-09): 20 foods x 4 languages = 80 pages.

Decided by the user on 2026-12-09 after the food-pages audit:
- only these 20 foods change (generate_food_pages.py --only); a control group of 20 similar foods stays as it is
- review line = the WiBo Health medical team, at the top of the page (the review DATE stays exactly as it was)
- WiBo app card (no "boodi", no emoji) moved to the end, no emoji in headings or buttons
- a "what this means for blood sugar" section built only from the values in js/data.js (no invented numbers)
- FAQs for the 19 foods that had none; the generic third tip (carb / caffeine note) is replaced by that section
- <title> unchanged; meta descriptions over 160 characters shortened
- NO date changes at all: scripts/page_lastmod.json and the sitemaps are restored after the build

STATUS: DRAFT medical copy, awaiting the doctor's approval (Arabic review file in drafts/, git-ignored).
"""
import math

PILOT_IDS = (132, 140, 133, 138, 139, 390, 69, 70, 135, 297,     # drinks (10)
             1, 14, 3, 4, 7, 26, 27, 63, 51, 5)                    # starches and fruit (10)
CONTROL_IDS = (765, 757, 595, 137, 770, 772, 79, 136, 303, 294,    # unchanged drinks
               2, 13, 344, 663, 773, 29, 6, 62, 18, 630)           # unchanged starches, fruit, legumes

REVIEW = {
    'ar': 'تمت مراجعته من قبل فريق ويبو هيلث الطبي · آخر مراجعة {date}',
    'en': 'Medically reviewed by the WiBo Health Medical Team · Last reviewed {date}',
    'nl': 'Medisch beoordeeld door het medisch team van WiBo Health · Laatst beoordeeld {date}',
    'sv': 'Medicinskt granskad av WiBo Healths medicinska team · Senast granskad {date}',
}
UI = {
    'ar': dict(tips='الإرشاد الغذائي الذكي', title='ماذا يعني هذا لسكر الدم؟',
               app_title='امسح الباركود في السوبرماركت مع تطبيق ويبو',
               app_text='يحلل تطبيق ويبو المنتجات المعلّبة فوراً، ويفحص المكونات، ويقترح بدائل أقل سكراً من نفس الرف.',
               app_btn='اكتشف تطبيق ويبو'),
    'en': dict(tips='Smart Nutritional Guidance', title='What this means for blood sugar',
               app_title='Scan supermarket barcodes with the WiBo App',
               app_text='The WiBo App analyses packaged products instantly, checks the ingredients and suggests lower-sugar alternatives from the same shelf.',
               app_btn='Discover the WiBo App'),
    'nl': dict(tips='Slimme voedingsbegeleiding', title='Wat dit betekent voor je bloedsuiker',
               app_title='Scan barcodes in de supermarkt met de WiBo-app',
               app_text='De WiBo-app analyseert verpakte producten direct, controleert de ingrediënten en stelt suikerarmere alternatieven uit hetzelfde schap voor.',
               app_btn='Ontdek de WiBo-app'),
    'sv': dict(tips='Smarta kostråd', title='Vad det betyder för blodsockret',
               app_title='Skanna streckkoder i butiken med WiBo-appen',
               app_text='WiBo-appen analyserar förpackade produkter direkt, granskar ingredienserna och föreslår alternativ med mindre socker från samma hylla.',
               app_btn='Upptäck WiBo-appen'),
}
TEAM_NAME = {'ar': 'فريق ويبو هيلث الطبي', 'en': 'WiBo Health Medical Team',
             'nl': 'Medisch team van WiBo Health', 'sv': 'WiBo Healths medicinska team'}
# reading text darker than --text-muted (user, 2026-12-09): light #334155 / headings #1E293B, dark #E2E8F0
CSS_READ = ('.fp{--fp-read:#e2e8f0;--fp-head:#f8fafc}html[data-theme="light"] .fp{--fp-read:#334155;--fp-head:#1e293b}'
            '.fp-read{margin:4px 0 22px}.about-card .fp-read p{margin:0 0 12px;font-size:1rem;line-height:1.9;color:var(--fp-read)}'
            '.about-card .acc p,.insight-list li,.about-card>p:not(.reviewed):not(.table-note):not(.disclaimer-box),.alt-list a,.facts-block td,.facts-block th,'
            '.nutrition-table td,.about-card .boodi-card p{color:var(--fp-read)}'
            '.about-card .acc h3,.insight-list strong{color:var(--fp-head)}'
            'html[data-theme="light"] .table-note,html[data-theme="light"] .reviewed{color:#475569}'
            '.about-card .reviewed.reviewed-top,html[data-theme="light"] .about-card .reviewed.reviewed-top{color:var(--fp-head);font-weight:700}')
CSS = CSS_READ + ('.fp-insight{margin:6px 0 24px}.insight-list{list-style:none;padding:0;margin:0;display:grid;gap:10px}'
       '.insight-list li{background:var(--bg-card);border:1px solid var(--border-color);border-radius:var(--radius-md);'
       'padding:12px 14px;line-height:1.8}.insight-list strong{display:block;margin-bottom:2px;color:var(--text-main)}'
       '.reviewed.reviewed-top{margin:4px 0 14px}')

REF_EFSA = ('EFSA NDA Panel. Scientific Opinion on the safety of caffeine. EFSA Journal 2015;13(5):4102.',
            'https://doi.org/10.2903/j.efsa.2015.4102')
REF_BAILEY = ('Bailey DG, Dresser G, Arnold JMO. Grapefruit–medication interactions: forbidden fruit or avoidable '
              'consequences? CMAJ 2013;185(4):309–316.', 'https://doi.org/10.1503/cmaj.120951')
REF_LABEL = {'ar': ('الكافيين: ', 'تداخل الجريب فروت مع الأدوية: '), 'en': ('Caffeine: ', 'Grapefruit and medicines: '),
             'nl': ('Cafeïne: ', 'Grapefruit en geneesmiddelen: '), 'sv': ('Koffein: ', 'Grapefrukt och läkemedel: ')}

CAFFEINE = {132, 133, 140}
GRAPEFRUIT = {390}
COMPARE = {140: (133,), 297: (133,), 69: (70, 135), 70: (69, 135), 135: (69,)}     # same amount, linked
WHOLE = {138: 50, 139: 61}                                                          # juice -> the whole fruit
II_NOTE = {69: 'dairy', 70: 'dairy', 3: 'ref', 4: 'ww', 26: 'potato'}               # insulin index >= GI + 20
LOW_CARB_DRINKS = {132, 133}                                                        # < 1 g per cup: additions
MILK_ID = 69

T = {
    'ar': dict(
        glass_l='في كوب واحد',
        glass='كوب واحد ({p} غ) فيه نحو {c} غ كربوهيدرات متاحة، أي ما يعادل {tsp} من السكر (4 غ للملعقة).{gl} '
              'هذا حساب لكل الكربوهيدرات المتاحة في المشروب، وليس للسكر المضاف وحده، لأن قاعدة بياناتنا لا تفصل السكر المضاف.',
        glass_gl=' والحمل الجلايسيمي للكوب {gl} ({lvl}).',
        add_l='ما يُضاف إلى الكوب',
        add='كوب واحد ({p} غ) فيه أقل من 1 غ كربوهيدرات، فلا يرفع سكر الدم بحد ذاته. ما يُضاف إليه هو ما يغيّر الحساب: '
            'كل ملعقة صغيرة سكر تضيف 4 غ، و30 غ من {milk} تضيف {m} غ.',
        almond='كوب واحد ({p} غ) فيه {c} غ كربوهيدرات متاحة فقط لأنه غير محلّى. النسخ المحلّاة تختلف كثيراً، فراجع الملصق.',
        cmp_l='مقارنة في الكمية نفسها',
        cmp='{link}: {c2} غ كربوهيدرات متاحة و{k2} سعرة{pr2} في {p} غ، مقابل {c} غ و{k} سعرة{pr} هنا.',
        cmp_pr=' و{v} غ بروتين',
        whole_l='الفاكهة الكاملة أم العصير؟',
        whole='{link} ({p2} غ) فيها {c2} غ كربوهيدرات متاحة و{f2} غ ألياف، أما كوب العصير ({p} غ) ففيه {c} غ كربوهيدرات متاحة و{f} غ ألياف. '
              'الفاكهة الكاملة تعطي أليافاً أكثر وكربوهيدرات أقل في الحصة المعتادة.',
        caf_l='الكافيين',
        caf='يحتوي على الكافيين. تعتبر الهيئة الأوروبية لسلامة الأغذية (EFSA) أن ما يصل إلى 400 ملغ يومياً لا يثير مخاوف لدى البالغين الأصحاء، '
            'وما يصل إلى 200 ملغ يومياً أثناء الحمل والرضاعة. لا نعرض كمية الكافيين في الكوب لأنها تختلف كثيراً حسب طريقة التحضير.',
        ii_l='المؤشر الجلايسيمي ومؤشر الإنسولين',
        ii='مؤشر الإنسولين ({ii}) أعلى بوضوح من المؤشر الجلايسيمي ({gi}): استجابة الإنسولين أكبر مما يوحي به أثره على سكر الدم. '
           'هذا الفرق مهم لمن لديهم مقاومة الإنسولين، ولا يعني تجنّب الصنف.',
        ii_dairy=' في الألبان يُعزى جزء من هذه الاستجابة إلى البروتين.',
        ii_ref=' الخبز الأبيض هو الطعام المرجعي في جدول مؤشر الإنسولين (100).',
        ii_ww=' ومؤشر الإنسولين هنا (96) قريب من الخبز الأبيض (100) رغم أن المؤشر الجلايسيمي أقل.',
        ii_potato=' وهي من أعلى القيم في جدول مؤشر الإنسولين، أعلى من الخبز الأبيض (100).',
        por_l='الحصة والحمل الجلايسيمي',
        por_hi='الحصة المعتادة ({p} غ) حملها الجلايسيمي {gl} ({lvl}). ليبقى الحمل 10 أو أقل (منخفض)، تكون الحصة نحو {g10} غ.',
        por_lo='الحصة المعتادة ({p} غ) حملها الجلايسيمي {gl}، أي ضمن الحمل المنخفض (10 أو أقل).',
        st_l='ماذا تقول الدراسات؟',
        st='قيس المؤشر الجلايسيمي لهذا الصنف في {studies}، وتراوحت النتائج بين {lo} و{hi}. القيمة المعروضة هنا ({gi}) من الجداول الدولية (<bdi dir="ltr">{src}</bdi>).',
        st_wide=' فرق بهذا الحجم يعني أن النوع وطريقة التحضير يغيّران الأثر الفعلي على سكر الدم.',
        st_close=' النتائج متقاربة بين الدراسات.',
        gf_l='تنبيه مع الأدوية',
        gf='يحتوي الجريب فروت وعصيره على مركبات تثبّط إنزيم CYP3A4 في الأمعاء، فقد ترتفع مستويات بعض الأدوية في الدم، '
           'ومنها بعض أدوية الكوليسترول (الستاتينات) وبعض أدوية الضغط. إذا كنت تتناول دواءً بانتظام، فاسأل طبيبك أو الصيدلي قبل تناوله.',
        milk='الحليب كامل الدسم'),
    'en': dict(
        glass_l='In one glass',
        glass='One glass ({p} g) has about {c} g of available carbohydrate, roughly {tsp} of sugar (4 g per teaspoon).{gl} '
              'This counts all the available carbohydrate in the drink, not only added sugar, because our database does not list added sugar separately.',
        glass_gl=' The glycemic load of one glass is {gl} ({lvl}).',
        add_l='What you add to the cup',
        add='One cup ({p} g) has less than 1 g of carbohydrate, so on its own it does not raise blood sugar. What you add changes that: '
            'each teaspoon of sugar adds 4 g, and 30 g of {milk} adds {m} g.',
        almond='One glass ({p} g) has only {c} g of available carbohydrate because it is unsweetened. Sweetened versions differ a lot, so check the label.',
        cmp_l='Compared with the same amount',
        cmp='{link}: {c2} g of available carbohydrate, {k2} kcal{pr2} in {p} g, versus {c} g, {k} kcal{pr} here.',
        cmp_pr=' and {v} g of protein',
        whole_l='Whole fruit or juice?',
        whole='{link} ({p2} g) has {c2} g of available carbohydrate and {f2} g of fibre; a glass of juice ({p} g) has {c} g of available carbohydrate and {f} g of fibre. '
              'The whole fruit gives more fibre and less carbohydrate per usual portion.',
        caf_l='Caffeine',
        caf='Contains caffeine. The European Food Safety Authority (EFSA) considers up to 400 mg a day of no concern for healthy adults, '
            'and up to 200 mg a day during pregnancy and breastfeeding. We do not give the caffeine per cup because it varies a lot with how the drink is made.',
        ii_l='Glycemic index and insulin index',
        ii='The insulin index ({ii}) is clearly higher than the glycemic index ({gi}): the insulin response is larger than the blood-sugar effect suggests. '
           'This difference matters for insulin resistance and is not a reason to avoid the food.',
        ii_dairy=' In dairy, part of this response is attributed to the protein.',
        ii_ref=' White bread is the reference food of the insulin index table (100).',
        ii_ww=' Its insulin index (96) is close to white bread (100) even though its glycemic index is lower.',
        ii_potato=' This is one of the highest values in the insulin index table, higher than white bread (100).',
        por_l='Portion and glycemic load',
        por_hi='The usual portion ({p} g) has a glycemic load of {gl} ({lvl}). To keep the load at 10 or below (low), the portion is about {g10} g.',
        por_lo='The usual portion ({p} g) has a glycemic load of {gl}, within the low range (10 or below).',
        st_l='What the studies show',
        st='The glycemic index of this food was measured in {studies}, with results from {lo} to {hi}. The value shown here ({gi}) comes from the international tables ({src}).',
        st_wide=' A spread this wide means that variety and preparation change the real effect on blood sugar.',
        st_close=' The results are close across studies.',
        gf_l='Medicines',
        gf='Grapefruit and its juice contain compounds that block the enzyme CYP3A4 in the gut, which can raise blood levels of some medicines, '
           'including some cholesterol medicines (statins) and some blood pressure medicines. If you take a medicine regularly, ask your doctor or pharmacist first.',
        milk='whole milk'),
    'nl': dict(
        glass_l='In één glas',
        glass='Eén glas ({p} g) bevat ongeveer {c} g beschikbare koolhydraten, zo’n {tsp} suiker (4 g per theelepel).{gl} '
              'Dit telt alle beschikbare koolhydraten in de drank, niet alleen toegevoegde suiker, omdat onze database toegevoegde suiker niet apart vermeldt.',
        glass_gl=' De glykemische lading van één glas is {gl} ({lvl}).',
        add_l='Wat je aan het kopje toevoegt',
        add='Eén kopje ({p} g) bevat minder dan 1 g koolhydraten en verhoogt de bloedsuiker op zichzelf dus niet. Wat je toevoegt, verandert dat: '
            'elke theelepel suiker voegt 4 g toe, en 30 g {milk} voegt {m} g toe.',
        almond='Eén glas ({p} g) bevat maar {c} g beschikbare koolhydraten, omdat het ongezoet is. Gezoete varianten verschillen sterk, dus kijk op het etiket.',
        cmp_l='Vergeleken met dezelfde hoeveelheid',
        cmp='{link}: {c2} g beschikbare koolhydraten, {k2} kcal{pr2} in {p} g, tegenover {c} g, {k} kcal{pr} hier.',
        cmp_pr=' en {v} g eiwit',
        whole_l='Hele vrucht of sap?',
        whole='{link} ({p2} g) bevat {c2} g beschikbare koolhydraten en {f2} g vezels; een glas sap ({p} g) bevat {c} g beschikbare koolhydraten en {f} g vezels. '
              'De hele vrucht geeft meer vezels en minder koolhydraten per gebruikelijke portie.',
        caf_l='Cafeïne',
        caf='Bevat cafeïne. De Europese Autoriteit voor voedselveiligheid (EFSA) acht tot 400 mg per dag geen probleem voor gezonde volwassenen, '
            'en tot 200 mg per dag tijdens zwangerschap en borstvoeding. We geven de cafeïne per kopje niet, omdat die sterk afhangt van de bereiding.',
        ii_l='Glykemische index en insuline-index',
        ii='De insuline-index ({ii}) ligt duidelijk hoger dan de glykemische index ({gi}): de insulinereactie is groter dan het effect op de bloedsuiker doet vermoeden. '
           'Dit verschil is belangrijk bij insulineresistentie en is geen reden om het product te vermijden.',
        ii_dairy=' Bij zuivel wordt een deel van deze reactie toegeschreven aan het eiwit.',
        ii_ref=' Wit brood is het referentievoedingsmiddel van de insuline-indextabel (100).',
        ii_ww=' De insuline-index (96) ligt dicht bij wit brood (100), hoewel de glykemische index lager is.',
        ii_potato=' Dit is een van de hoogste waarden in de insuline-indextabel, hoger dan wit brood (100).',
        por_l='Portie en glykemische lading',
        por_hi='De gebruikelijke portie ({p} g) heeft een glykemische lading van {gl} ({lvl}). Om de lading op 10 of lager (laag) te houden, is de portie ongeveer {g10} g.',
        por_lo='De gebruikelijke portie ({p} g) heeft een glykemische lading van {gl}, binnen het lage bereik (10 of lager).',
        st_l='Wat de studies laten zien',
        st='De glykemische index van dit product is gemeten in {studies}, met uitkomsten van {lo} tot {hi}. De waarde hier ({gi}) komt uit de internationale tabellen ({src}).',
        st_wide=' Zo’n grote spreiding betekent dat soort en bereiding het werkelijke effect op de bloedsuiker veranderen.',
        st_close=' De uitkomsten liggen dicht bij elkaar.',
        gf_l='Geneesmiddelen',
        gf='Grapefruit en grapefruitsap bevatten stoffen die het enzym CYP3A4 in de darm remmen, waardoor de bloedspiegel van sommige geneesmiddelen kan stijgen, '
           'waaronder sommige cholesterolverlagers (statines) en sommige bloeddrukmiddelen. Gebruik je vast een geneesmiddel, vraag het dan eerst aan je arts of apotheker.',
        milk='volle melk'),
    'sv': dict(
        glass_l='I ett glas',
        glass='Ett glas ({p} g) innehåller cirka {c} g tillgängliga kolhydrater, ungefär {tsp} socker (4 g per tesked).{gl} '
              'Siffran räknar alla tillgängliga kolhydrater i drycken, inte bara tillsatt socker, eftersom vår databas inte anger tillsatt socker separat.',
        glass_gl=' Den glykemiska belastningen för ett glas är {gl} ({lvl}).',
        add_l='Det du tillsätter i koppen',
        add='En kopp ({p} g) innehåller mindre än 1 g kolhydrater och höjer alltså inte blodsockret i sig. Det du tillsätter ändrar det: '
            'varje tesked socker ger 4 g, och 30 g {milk} ger {m} g.',
        almond='Ett glas ({p} g) innehåller bara {c} g tillgängliga kolhydrater eftersom drycken är osötad. Sötade varianter skiljer sig mycket, så läs etiketten.',
        cmp_l='Jämfört med samma mängd',
        cmp='{link}: {c2} g tillgängliga kolhydrater, {k2} kcal{pr2} i {p} g, jämfört med {c} g, {k} kcal{pr} här.',
        cmp_pr=' och {v} g protein',
        whole_l='Hel frukt eller juice?',
        whole='{link} ({p2} g) innehåller {c2} g tillgängliga kolhydrater och {f2} g fibrer; ett glas juice ({p} g) innehåller {c} g tillgängliga kolhydrater och {f} g fibrer. '
              'Den hela frukten ger mer fibrer och mindre kolhydrater per vanlig portion.',
        caf_l='Koffein',
        caf='Innehåller koffein. Europeiska livsmedelssäkerhetsmyndigheten (Efsa) bedömer att upp till 400 mg per dag inte ger anledning till oro för friska vuxna, '
            'och upp till 200 mg per dag under graviditet och amning. Vi anger inte koffeinet per kopp eftersom det varierar mycket med tillagningen.',
        ii_l='Glykemiskt index och insulinindex',
        ii='Insulinindex ({ii}) är tydligt högre än det glykemiska indexet ({gi}): insulinsvaret är större än effekten på blodsockret antyder. '
           'Skillnaden är viktig vid insulinresistens och är inget skäl att undvika livsmedlet.',
        ii_dairy=' För mejeriprodukter tillskrivs en del av svaret proteinet.',
        ii_ref=' Vitt bröd är referenslivsmedlet i insulinindextabellen (100).',
        ii_ww=' Insulinindex (96) ligger nära vitt bröd (100) trots att det glykemiska indexet är lägre.',
        ii_potato=' Det är ett av de högsta värdena i insulinindextabellen, högre än vitt bröd (100).',
        por_l='Portion och glykemisk belastning',
        por_hi='Den vanliga portionen ({p} g) har en glykemisk belastning på {gl} ({lvl}). För att hålla belastningen på 10 eller lägre (låg) är portionen cirka {g10} g.',
        por_lo='Den vanliga portionen ({p} g) har en glykemisk belastning på {gl}, inom det låga intervallet (10 eller lägre).',
        st_l='Vad studierna visar',
        st='Livsmedlets glykemiska index har mätts i {studies}, med resultat från {lo} till {hi}. Värdet här ({gi}) kommer från de internationella tabellerna ({src}).',
        st_wide=' En så stor spridning betyder att sort och tillagning ändrar den faktiska effekten på blodsockret.',
        st_close=' Resultaten ligger nära varandra.',
        gf_l='Läkemedel',
        gf='Grapefrukt och grapefruktjuice innehåller ämnen som hämmar enzymet CYP3A4 i tarmen, vilket kan höja halten av vissa läkemedel i blodet, '
           'bland annat vissa kolesterolsänkande läkemedel (statiner) och vissa blodtrycksläkemedel. Tar du ett läkemedel regelbundet, fråga din läkare eller farmaceut först.',
        milk='mellanmjölk'),
}
T['sv']['milk'] = 'standardmjölk'


def tsp_text(x, lang, fmt):
    """Carbohydrate in teaspoons of sugar (4 g), rounded to half a teaspoon."""
    h = round(x * 2) / 2
    if lang == 'ar':
        if h < 1:
            return 'أقل من ملعقة صغيرة'
        whole, half = int(h), h != int(h)
        base = {1: 'ملعقة صغيرة', 2: 'ملعقتين صغيرتين'}.get(whole) or (f'{whole} ملاعق صغيرة' if whole <= 10 else f'{whole} ملعقة صغيرة')
        return base + (' ونصف' if half else '')
    word = {'en': ('teaspoon', 'teaspoons'), 'nl': ('theelepel', 'theelepels'), 'sv': ('tesked', 'teskedar')}[lang]
    if h < 1:
        return {'en': 'less than a teaspoon', 'nl': 'minder dan een theelepel', 'sv': 'mindre än en tesked'}[lang]
    return f'{fmt(h)} {word[0] if h == 1 else word[1]}'


def floor5(x):
    return int(math.floor(x / 5.0) * 5)


def insights(food, lang, foods, portions, fmt, link, levels, gi=None, gl=None, measured=False, studies=None, src=''):
    """[(label, html)] for the pilot section, each item only where the food's own values support it."""
    t, out = T[lang], []
    fid, p, a = food['id'], portions[food['id']], food['avail']
    lvl = lambda v: levels[0 if v <= 10 else (1 if v < 20 else 2)]
    is_drink = fid in (132, 140, 133, 138, 139, 69, 70, 135, 297)
    if is_drink:
        c = a * p / 100
        if fid in LOW_CARB_DRINKS:
            milk = foods[MILK_ID]
            out.append((t['add_l'], t['add'].format(p=p, milk=link(milk, t['milk']), m=fmt(round(milk['avail'] * 0.3, 1)))))
        elif fid == 135:
            out.append((t['glass_l'], t['almond'].format(p=p, c=fmt(round(c, 1)))))
        else:
            out.append((t['glass_l'], t['glass'].format(
                p=p, c=fmt(round(c, 1)), tsp=tsp_text(c / 4, lang, fmt),
                gl=t['glass_gl'].format(gl=fmt(gl), lvl=lvl(gl)) if gl is not None else '')))
    if fid in WHOLE:
        w = foods[WHOLE[fid]]
        p2 = portions[w['id']]
        out.append((t['whole_l'], t['whole'].format(
            link=link(w), p2=p2, c2=fmt(round(w['avail'] * p2 / 100, 1)), f2=fmt(round(w['fiber'] * p2 / 100, 1)),
            p=p, c=fmt(round(a * p / 100, 1)), f=fmt(round(food['fiber'] * p / 100, 1)))))
    for oid in COMPARE.get(fid, ()):
        o = foods[oid]
        dairy = fid in (69, 70, 135)
        pr = lambda f: t['cmp_pr'].format(v=fmt(round(f['protein'] * p / 100, 1))) if dairy else ''
        out.append((t['cmp_l'], t['cmp'].format(
            link=link(o), p=p, c2=fmt(round(o['avail'] * p / 100, 1)), k2=round(o['kcal'] * p / 100), pr2=pr(o),
            c=fmt(round(a * p / 100, 1)), k=round(food['kcal'] * p / 100), pr=pr(food))))
    if gi is not None and not is_drink:
        if gl > 10:
            out.append((t['por_l'], t['por_hi'].format(p=p, gl=fmt(gl), lvl=lvl(gl), g10=floor5(100000 / (gi * a)))))
        else:
            out.append((t['por_l'], t['por_lo'].format(p=p, gl=fmt(gl))))
    if measured and (food['gi_n'] or 0) >= 2 and food['gi_range']:
        lo, hi = int(food['gi_range'][0]), int(food['gi_range'][-1])
        src = {'nl': src.replace('Tables', 'tabellen').replace('Table', 'tabel'),
               'sv': src.replace('Tables', 'tabellerna').replace('Table', 'tabell')}.get(lang, src)
        out.append((t['st_l'], t['st'].format(studies=studies, lo=lo, hi=hi, gi=int(gi), src=src)
                    + (t['st_wide'] if hi - lo >= 20 else t['st_close'])))
    if fid in II_NOTE and food['ii'] is not None:
        out.append((t['ii_l'], t['ii'].format(ii=int(food['ii']), gi=int(gi)) + t['ii_' + II_NOTE[fid]]))
    if fid in CAFFEINE:
        out.append((t['caf_l'], t['caf']))
    # grapefruit: the approved third tip already carries the medicines warning; only its reference is added (extra_refs)
    return out


def extra_refs(fid, lang, cite):
    labels = REF_LABEL[lang]
    return ([labels[0] + cite(REF_EFSA)] if fid in CAFFEINE else []) + ([labels[1] + cite(REF_BAILEY)] if fid in GRAPEFRUIT else [])


# meta descriptions over 160 characters: the computed ones lose their closing sentence; approved ones are shortened by hand
DESC_TAIL = {'ar': ' قيم غذائية كاملة ونصائح وبدائل.', 'en': ' Full nutrition facts, tips and alternatives.',
             'nl': ' Volledige voedingswaarden, tips en alternatieven.', 'sv': ' Fullständigt näringsvärde, tips och alternativ.'}
DESC_SHORT = {
    (7, 'sv'): 'En skål kokt havregrynsgröt (250 g) ger 170 kcal och har ett lågt glykemiskt index (55). Läs om skillnaden mellan torra och kokta havregryn.',
}


def short_desc(desc, fid, lang):
    if (fid, lang) in DESC_SHORT:
        return DESC_SHORT[fid, lang]
    if len(desc) > 160 and desc.endswith(DESC_TAIL[lang]):
        desc = desc[:-len(DESC_TAIL[lang])]
    return desc


# FAQs for the 19 pilot foods that had none (draft, numbers from js/data.js and the approved portions)
def _f(*rows):
    return {lang: [(q, a) for q, a in (r[i] for r in rows)] for i, lang in enumerate(('ar', 'en', 'nl', 'sv'))}


FAQ = {
    132: _f(
        (('هل ترفع القهوة السوداء سكر الدم؟', 'كوب القهوة السوداء (240 غ) فيه أقل من 1 غ كربوهيدرات ونحو 5 سعرات، فلا يرفع سكر الدم بحد ذاته. السكر والشراب المحلّى والحليب هي التي تضيف الكربوهيدرات.'),
         ('Does black coffee raise blood sugar?', 'A cup of black coffee (240 g) has less than 1 g of carbohydrate and about 5 kcal, so it does not raise blood sugar by itself. Sugar, syrups and milk are what add carbohydrate.'),
         ('Verhoogt zwarte koffie de bloedsuiker?', 'Een kopje zwarte koffie (240 g) bevat minder dan 1 g koolhydraten en ongeveer 5 kcal, en verhoogt de bloedsuiker op zichzelf dus niet. Suiker, siroop en melk voegen de koolhydraten toe.'),
         ('Höjer svart kaffe blodsockret?', 'En kopp svart kaffe (240 g) innehåller mindre än 1 g kolhydrater och cirka 5 kcal och höjer alltså inte blodsockret i sig. Det är socker, sirap och mjölk som tillför kolhydrater.')),
        (('ما الكمية الآمنة من الكافيين يومياً؟', 'تعتبر الهيئة الأوروبية لسلامة الأغذية (EFSA) أن ما يصل إلى 400 ملغ يومياً لا يثير مخاوف لدى البالغين الأصحاء، وما يصل إلى 200 ملغ يومياً أثناء الحمل والرضاعة. كمية الكافيين في الكوب تختلف حسب نوع البن وطريقة التحضير.'),
         ('How much caffeine a day is safe?', 'EFSA considers up to 400 mg of caffeine a day of no concern for healthy adults, and up to 200 mg a day during pregnancy and breastfeeding. The caffeine in a cup varies with the coffee and how it is brewed.'),
         ('Hoeveel cafeïne per dag is veilig?', 'De EFSA acht tot 400 mg cafeïne per dag geen probleem voor gezonde volwassenen, en tot 200 mg per dag tijdens zwangerschap en borstvoeding. De cafeïne in een kopje hangt af van de koffie en de bereiding.'),
         ('Hur mycket koffein per dag är säkert?', 'Efsa bedömer att upp till 400 mg koffein per dag inte ger anledning till oro för friska vuxna, och upp till 200 mg per dag under graviditet och amning. Koffeinet i en kopp beror på kaffet och hur det bryggs.')),
        (('كم يضيف الحليب والسكر إلى القهوة؟', 'تضيف 30 غ من الحليب كامل الدسم نحو 1.4 غ كربوهيدرات و18 سعرة، وتضيف كل ملعقة صغيرة سكر 4 غ كربوهيدرات.'),
         ('How much do milk and sugar add to coffee?', '30 g of whole milk adds about 1.4 g of carbohydrate and 18 kcal, and each teaspoon of sugar adds 4 g of carbohydrate.'),
         ('Hoeveel voegen melk en suiker toe aan koffie?', '30 g volle melk voegt ongeveer 1,4 g koolhydraten en 18 kcal toe, en elke theelepel suiker 4 g koolhydraten.'),
         ('Hur mycket tillför mjölk och socker i kaffet?', '30 g standardmjölk tillför cirka 1,4 g kolhydrater och 18 kcal, och varje tesked socker 4 g kolhydrater.'))),
    133: _f(
        (('هل يرفع الشاي الأخضر سكر الدم؟', 'كوب الشاي الأخضر (240 غ) فيه أقل من 1 غ كربوهيدرات ونحو 5 سعرات، فلا يرفع سكر الدم بحد ذاته. العسل أو السكر يغيّران ذلك: كل ملعقة صغيرة سكر تضيف نحو 4 غ.'),
         ('Does green tea raise blood sugar?', 'A cup of green tea (240 g) has less than 1 g of carbohydrate and about 5 kcal, so on its own it does not raise blood sugar. Honey or sugar changes that: each teaspoon of sugar adds about 4 g.'),
         ('Verhoogt groene thee de bloedsuiker?', 'Een kopje groene thee (240 g) bevat minder dan 1 g koolhydraten en ongeveer 5 kcal, en verhoogt de bloedsuiker op zichzelf dus niet. Honing of suiker verandert dat: elke theelepel suiker voegt ongeveer 4 g toe.'),
         ('Höjer grönt te blodsockret?', 'En kopp grönt te (240 g) innehåller mindre än 1 g kolhydrater och cirka 5 kcal och höjer alltså inte blodsockret i sig. Honung eller socker ändrar det: varje tesked socker ger cirka 4 g.')),
        (('هل يحتوي الشاي الأخضر على الكافيين؟', 'نعم، يحتوي على الكافيين، وتختلف كميته حسب الأوراق ومدة النقع. حدود الهيئة الأوروبية لسلامة الأغذية (400 ملغ يومياً للبالغين الأصحاء و200 ملغ أثناء الحمل) تشمل كل المصادر معاً.'),
         ('Does green tea contain caffeine?', 'Yes. The amount depends on the leaves and how long the tea steeps. EFSA’s limits (400 mg a day for healthy adults, 200 mg during pregnancy) apply to all sources together.'),
         ('Bevat groene thee cafeïne?', 'Ja. De hoeveelheid hangt af van de bladeren en hoe lang de thee trekt. De grenzen van de EFSA (400 mg per dag voor gezonde volwassenen, 200 mg tijdens de zwangerschap) gelden voor alle bronnen samen.'),
         ('Innehåller grönt te koffein?', 'Ja. Mängden beror på bladen och hur länge teet drar. Efsas gränser (400 mg per dag för friska vuxna, 200 mg under graviditet) gäller alla källor tillsammans.')),
        (('هل الشاي الأخضر المثلّج مثله؟', 'إذا حُضّر في البيت وبُرّد بلا سكر، فالأرقام نفسها. أما الشاي المثلّج الجاهز في العبوات فكثيراً ما يكون محلّى، فراجع الكربوهيدرات على الملصق.'),
         ('Is iced green tea the same?', 'Brewed at home and chilled without sugar, yes: the numbers stay the same. Bottled ready-to-drink iced teas are often sweetened, so check the carbohydrate on the label.'),
         ('Is ijsthee van groene thee hetzelfde?', 'Thuis gezet en zonder suiker gekoeld wel: de cijfers blijven gelijk. Kant-en-klare ijsthee in flessen is vaak gezoet, dus kijk naar de koolhydraten op het etiket.'),
         ('Är iste av grönt te samma sak?', 'Hemgjort och kylt utan socker, ja: siffrorna är desamma. Färdigt iste på flaska är ofta sötat, så läs kolhydraterna på etiketten.'))),
    140: _f(
        (('كم ملعقة سكر في علبة الكولا؟', 'علبة 330 غ فيها نحو 36.3 غ كربوهيدرات متاحة، أي نحو 9 ملاعق صغيرة (4 غ للملعقة). في الكولا العادية هذه الكربوهيدرات كلها تقريباً سكر.'),
         ('How many teaspoons of sugar are in a can of cola?', 'A 330 g can has about 36.3 g of available carbohydrate, roughly 9 teaspoons (4 g each). In regular cola practically all of it is sugar.'),
         ('Hoeveel theelepels suiker zitten er in een blikje cola?', 'Een blikje van 330 g bevat ongeveer 36,3 g beschikbare koolhydraten, zo’n 9 theelepels (4 g per stuk). In gewone cola is dat vrijwel allemaal suiker.'),
         ('Hur många teskedar socker finns i en burk cola?', 'En burk på 330 g innehåller cirka 36,3 g tillgängliga kolhydrater, ungefär 9 teskedar (4 g styck). I vanlig cola är nästan allt socker.')),
        (('ما الحمل الجلايسيمي لعلبة كولا؟', 'نحو 22.9 (مرتفع)، بناءً على مؤشر جلايسيمي تقديري 63. ليبقى الحمل 10 أو أقل تكون الكمية نحو 140 غ، أي أقل من نصف علبة.'),
         ('What is the glycemic load of a can?', 'About 22.9 (high), based on an estimated glycemic index of 63. To keep the load at 10 or below, the amount is about 140 g, less than half a can.'),
         ('Wat is de glykemische lading van een blikje?', 'Ongeveer 22,9 (hoog), op basis van een geschatte glykemische index van 63. Om de lading op 10 of lager te houden, is de hoeveelheid ongeveer 140 g, minder dan een half blikje.'),
         ('Vilken glykemisk belastning har en burk?', 'Cirka 22,9 (hög), utifrån ett uppskattat glykemiskt index på 63. För att hålla belastningen på 10 eller lägre är mängden cirka 140 g, mindre än en halv burk.')),
        (('لماذا يختلف السكر في المشروبات عن السكر في الطعام؟', 'السكر في المشروب يُمتص بسرعة ولا يعطي شعوراً بالشبع كالطعام، لذلك يسهل شرب كمية كبيرة منه دون الانتباه.'),
         ('Why is sugar in drinks different from sugar in food?', 'Sugar in a drink is absorbed quickly and does not fill you up the way food does, so it is easy to drink a large amount without noticing.'),
         ('Waarom is suiker in dranken anders dan suiker in eten?', 'Suiker in een drank wordt snel opgenomen en geeft minder een vol gevoel dan eten, waardoor je er gemakkelijk veel van drinkt zonder het te merken.'),
         ('Varför skiljer sig socker i drycker från socker i mat?', 'Socker i en dryck tas upp snabbt och mättar inte som mat, så det är lätt att dricka mycket utan att märka det.'))),
    138: _f(
        (('هل عصير البرتقال مثل أكل البرتقالة؟', 'برتقالة كاملة (130 غ) فيها نحو 12.5 غ كربوهيدرات متاحة و3.1 غ ألياف، أما كوب العصير (200 غ) ففيه نحو 19.6 غ كربوهيدرات متاحة و0.4 غ ألياف فقط.'),
         ('Is orange juice the same as eating an orange?', 'A whole orange (130 g) has about 12.5 g of available carbohydrate and 3.1 g of fibre; a glass of juice (200 g) has about 19.6 g of available carbohydrate and only 0.4 g of fibre.'),
         ('Is sinaasappelsap hetzelfde als een sinaasappel eten?', 'Een hele sinaasappel (130 g) bevat ongeveer 12,5 g beschikbare koolhydraten en 3,1 g vezels; een glas sap (200 g) ongeveer 19,6 g beschikbare koolhydraten en maar 0,4 g vezels.'),
         ('Är apelsinjuice samma sak som att äta en apelsin?', 'En hel apelsin (130 g) innehåller cirka 12,5 g tillgängliga kolhydrater och 3,1 g fibrer; ett glas juice (200 g) cirka 19,6 g tillgängliga kolhydrater och bara 0,4 g fibrer.')),
        (('هل يرفع عصير البرتقال الطازج سكر الدم؟', 'مؤشره الجلايسيمي التقديري 50 (منخفض)، والحمل الجلايسيمي للكوب نحو 9.8، أي على حد الحمل المنخفض. كوبان يضاعفان الحمل.'),
         ('Does fresh orange juice raise blood sugar?', 'Its estimated glycemic index is 50 (low), and one glass has a glycemic load of about 9.8, at the edge of the low range. Two glasses double the load.'),
         ('Verhoogt vers sinaasappelsap de bloedsuiker?', 'De geschatte glykemische index is 50 (laag) en één glas heeft een glykemische lading van ongeveer 9,8, op de grens van laag. Twee glazen verdubbelen de lading.'),
         ('Höjer färskpressad apelsinjuice blodsockret?', 'Det uppskattade glykemiska indexet är 50 (lågt) och ett glas har en glykemisk belastning på cirka 9,8, i gränsen för låg. Två glas fördubblar belastningen.')),
        (('كم ملعقة سكر في كوب عصير البرتقال؟', 'نحو 19.6 غ كربوهيدرات متاحة، أي قرابة 5 ملاعق صغيرة. العصير الطازج بلا سكر مضاف، لكن سكر الفاكهة نفسها يُحسب أيضاً.'),
         ('How much sugar is in a glass of orange juice?', 'About 19.6 g of available carbohydrate, close to 5 teaspoons. Fresh juice has no added sugar, but the fruit’s own sugar still counts.'),
         ('Hoeveel suiker zit er in een glas sinaasappelsap?', 'Ongeveer 19,6 g beschikbare koolhydraten, bijna 5 theelepels. Vers sap bevat geen toegevoegde suiker, maar de eigen suiker van de vrucht telt ook mee.'),
         ('Hur mycket socker finns i ett glas apelsinjuice?', 'Cirka 19,6 g tillgängliga kolhydrater, nästan 5 teskedar. Färskpressad juice har inget tillsatt socker, men fruktens eget socker räknas också.'))),
    139: _f(
        (('هل عصير الرمان أفضل من حبات الرمان؟', '100 غ من حبات الرمان فيها نحو 15 غ كربوهيدرات متاحة و4 غ ألياف، أما كوب العصير (200 غ) ففيه نحو 25.8 غ كربوهيدرات متاحة وألياف شبه معدومة (0.2 غ).'),
         ('Is pomegranate juice better than the seeds?', '100 g of pomegranate seeds have about 15 g of available carbohydrate and 4 g of fibre; a glass of juice (200 g) has about 25.8 g of available carbohydrate and almost no fibre (0.2 g).'),
         ('Is granaatappelsap beter dan de pitjes?', '100 g granaatappelpitjes bevat ongeveer 15 g beschikbare koolhydraten en 4 g vezels; een glas sap (200 g) ongeveer 25,8 g beschikbare koolhydraten en bijna geen vezels (0,2 g).'),
         ('Är granatäppeljuice bättre än kärnorna?', '100 g granatäppelkärnor innehåller cirka 15 g tillgängliga kolhydrater och 4 g fibrer; ett glas juice (200 g) cirka 25,8 g tillgängliga kolhydrater och nästan inga fibrer (0,2 g).')),
        (('ما الحمل الجلايسيمي لكوب عصير الرمان؟', 'نحو 13.7 (متوسط)، بناءً على مؤشر جلايسيمي تقديري 53. ليبقى الحمل 10 أو أقل تكون الكمية نحو 145 غ، أي قرابة ثلاثة أرباع الكوب.'),
         ('What is the glycemic load of a glass?', 'About 13.7 (medium), based on an estimated glycemic index of 53. To keep the load at 10 or below, the amount is about 145 g, roughly three quarters of a glass.'),
         ('Wat is de glykemische lading van een glas?', 'Ongeveer 13,7 (gemiddeld), op basis van een geschatte glykemische index van 53. Om de lading op 10 of lager te houden, is de hoeveelheid ongeveer 145 g, zo’n driekwart glas.'),
         ('Vilken glykemisk belastning har ett glas?', 'Cirka 13,7 (medelhög), utifrån ett uppskattat glykemiskt index på 53. För att hålla belastningen på 10 eller lägre är mängden cirka 145 g, ungefär tre fjärdedels glas.')),
        (('كم ملعقة سكر في كوب عصير الرمان؟', 'نحو 25.8 غ كربوهيدرات متاحة، أي قرابة 6.5 ملاعق صغيرة.'),
         ('How many teaspoons of sugar are in a glass?', 'About 25.8 g of available carbohydrate, roughly 6.5 teaspoons.'),
         ('Hoeveel theelepels suiker zitten er in een glas?', 'Ongeveer 25,8 g beschikbare koolhydraten, zo’n 6,5 theelepels.'),
         ('Hur många teskedar socker finns i ett glas?', 'Cirka 25,8 g tillgängliga kolhydrater, ungefär 6,5 teskedar.'))),
    390: _f(
        (('هل يتداخل الجريب فروت مع الأدوية؟', 'نعم. مركبات في الجريب فروت وعصيره تثبّط إنزيم CYP3A4 في الأمعاء، فقد ترتفع مستويات بعض الأدوية في الدم، ومنها بعض الستاتينات وبعض أدوية الضغط. اسأل طبيبك أو الصيدلي إذا كنت تتناول دواءً بانتظام.'),
         ('Can grapefruit interact with medicines?', 'Yes. Compounds in grapefruit and its juice block the enzyme CYP3A4 in the gut and can raise blood levels of some medicines, including some statins and some blood pressure medicines. Ask your doctor or pharmacist if you take a medicine regularly.'),
         ('Kan grapefruit een wisselwerking hebben met geneesmiddelen?', 'Ja. Stoffen in grapefruit en grapefruitsap remmen het enzym CYP3A4 in de darm en kunnen de bloedspiegel van sommige geneesmiddelen verhogen, waaronder sommige statines en bloeddrukmiddelen. Vraag het je arts of apotheker als je vast een geneesmiddel gebruikt.'),
         ('Kan grapefrukt påverka läkemedel?', 'Ja. Ämnen i grapefrukt och grapefruktjuice hämmar enzymet CYP3A4 i tarmen och kan höja halten av vissa läkemedel i blodet, bland annat vissa statiner och blodtrycksläkemedel. Fråga din läkare eller farmaceut om du tar ett läkemedel regelbundet.')),
        (('هل يرفع الجريب فروت سكر الدم؟', 'مؤشره الجلايسيمي التقديري 25 (منخفض)، وحصة 150 غ حملها الجلايسيمي نحو 3.5 (منخفض) وفيها 2.4 غ ألياف.'),
         ('Does grapefruit raise blood sugar?', 'Its estimated glycemic index is 25 (low), and a 150 g portion has a glycemic load of about 3.5 (low) with 2.4 g of fibre.'),
         ('Verhoogt grapefruit de bloedsuiker?', 'De geschatte glykemische index is 25 (laag) en een portie van 150 g heeft een glykemische lading van ongeveer 3,5 (laag), met 2,4 g vezels.'),
         ('Höjer grapefrukt blodsockret?', 'Det uppskattade glykemiska indexet är 25 (lågt) och en portion på 150 g har en glykemisk belastning på cirka 3,5 (låg), med 2,4 g fibrer.')),
        (('كم سعرة في حصة الجريب فروت؟', 'حصة 150 غ فيها نحو 63 سعرة و14.1 غ كربوهيدرات متاحة.'),
         ('How many calories are in a portion?', 'A 150 g portion has about 63 kcal and 14.1 g of available carbohydrate.'),
         ('Hoeveel calorieën zitten er in een portie?', 'Een portie van 150 g bevat ongeveer 63 kcal en 14,1 g beschikbare koolhydraten.'),
         ('Hur många kalorier finns i en portion?', 'En portion på 150 g innehåller cirka 63 kcal och 14,1 g tillgängliga kolhydrater.'))),
    69: _f(
        (('هل يرفع الحليب سكر الدم؟', 'مؤشره الجلايسيمي المقيس 32 (منخفض)، وكوب 250 غ فيه نحو 12 غ كربوهيدرات (سكر الحليب، اللاكتوز) وحمله الجلايسيمي 3.8 (منخفض).'),
         ('Does milk raise blood sugar?', 'Its measured glycemic index is 32 (low), and a 250 g glass has about 12 g of carbohydrate (milk sugar, lactose) with a glycemic load of 3.8 (low).'),
         ('Verhoogt melk de bloedsuiker?', 'De gemeten glykemische index is 32 (laag) en een glas van 250 g bevat ongeveer 12 g koolhydraten (melksuiker, lactose) met een glykemische lading van 3,8 (laag).'),
         ('Höjer mjölk blodsockret?', 'Det uppmätta glykemiska indexet är 32 (lågt) och ett glas på 250 g innehåller cirka 12 g kolhydrater (mjölksocker, laktos) med en glykemisk belastning på 3,8 (låg).')),
        (('لماذا مؤشر الإنسولين للحليب مرتفع؟', 'مؤشر الإنسولين للحليب (65) نحو ضعف مؤشره الجلايسيمي (32): يستدعي إفراز إنسولين أكبر مما يوحي به أثره على السكر، ويُعزى جزء من ذلك إلى بروتيناته. هذا مهم لمن لديهم مقاومة الإنسولين، ولا يعني تجنّب الحليب.'),
         ('Why is the insulin index of milk high?', 'Milk’s insulin index (65) is about twice its glycemic index (32): it prompts more insulin than its blood-sugar effect suggests, partly because of its proteins. This matters for insulin resistance but is not a reason to avoid milk.'),
         ('Waarom is de insuline-index van melk hoog?', 'De insuline-index van melk (65) is ongeveer het dubbele van de glykemische index (32): melk vraagt meer insuline dan het effect op de bloedsuiker doet vermoeden, deels door de eiwitten. Dat is belangrijk bij insulineresistentie, maar geen reden om melk te vermijden.'),
         ('Varför är mjölkens insulinindex högt?', 'Mjölkens insulinindex (65) är ungefär dubbelt så högt som det glykemiska indexet (32): mjölk ger ett större insulinsvar än effekten på blodsockret antyder, delvis på grund av proteinerna. Det är viktigt vid insulinresistens men inget skäl att undvika mjölk.')),
        (('كامل الدسم أم خالي الدسم؟', 'في كوب 250 غ: الحليب كامل الدسم 152 سعرة و8 غ بروتين، والخالي الدسم 85 سعرة و8.5 غ بروتين. الكربوهيدرات متقاربة تقريباً (12 مقابل 12.5 غ).'),
         ('Whole or skim milk?', 'Per 250 g glass: whole milk has 152 kcal and 8 g of protein, skim milk 85 kcal and 8.5 g of protein. Carbohydrate is almost the same (12 vs 12.5 g).'),
         ('Volle of magere melk?', 'Per glas van 250 g: volle melk heeft 152 kcal en 8 g eiwit, magere melk 85 kcal en 8,5 g eiwit. De koolhydraten zijn vrijwel gelijk (12 tegenover 12,5 g).'),
         ('Standardmjölk eller skummjölk?', 'Per glas på 250 g: standardmjölk har 152 kcal och 8 g protein, skummjölk 85 kcal och 8,5 g protein. Kolhydraterna är nästan desamma (12 jämfört med 12,5 g).'))),
    70: _f(
        (('هل في الحليب خالي الدسم سكر أقل؟', 'لا. الكربوهيدرات متقاربة (12.5 غ مقابل 12 غ في كوب 250 غ). نزع الدهون يخفض الطاقة (85 مقابل 152 سعرة)، لا سكر الحليب.'),
         ('Does skim milk have less sugar than whole milk?', 'No. Carbohydrate is almost the same (12.5 g vs 12 g per 250 g glass). Removing the fat lowers the energy (85 vs 152 kcal), not the milk sugar.'),
         ('Bevat magere melk minder suiker dan volle melk?', 'Nee. De koolhydraten zijn vrijwel gelijk (12,5 g tegenover 12 g per glas van 250 g). Het weghalen van vet verlaagt de energie (85 tegenover 152 kcal), niet de melksuiker.'),
         ('Har skummjölk mindre socker än standardmjölk?', 'Nej. Kolhydraterna är nästan desamma (12,5 g jämfört med 12 g per glas på 250 g). Att ta bort fettet sänker energin (85 jämfört med 152 kcal), inte mjölksockret.')),
        (('ما المؤشر الجلايسيمي للحليب خالي الدسم؟', 'قيس في 5 دراسات وتراوحت النتائج بين 32 و48، والقيمة المعروضة 38 (منخفض). الحمل الجلايسيمي لكوب 250 غ نحو 4.8 (منخفض).'),
         ('What is the glycemic index of skim milk?', 'It was measured in 5 studies with results from 32 to 48; the value shown is 38 (low). The glycemic load of a 250 g glass is about 4.8 (low).'),
         ('Wat is de glykemische index van magere melk?', 'Gemeten in 5 studies met uitkomsten van 32 tot 48; de getoonde waarde is 38 (laag). De glykemische lading van een glas van 250 g is ongeveer 4,8 (laag).'),
         ('Vilket glykemiskt index har skummjölk?', 'Det har mätts i 5 studier med resultat från 32 till 48; värdet här är 38 (lågt). Den glykemiska belastningen för ett glas på 250 g är cirka 4,8 (låg).')),
        (('لماذا مؤشر الإنسولين له أعلى من الحليب كامل الدسم؟', 'في الجداول المستخدمة هنا، مؤشر الإنسولين للحليب خالي الدسم 90 مقابل 65 للحليب كامل الدسم، وكلاهما أعلى بكثير من المؤشر الجلايسيمي. لا نملك قياساً يفسّر الفرق بينهما بدقة.'),
         ('Why is its insulin index higher than whole milk?', 'In the tables used here, the insulin index of skim milk is 90 versus 65 for whole milk, and both are far above their glycemic index. We have no measurement that explains the difference between them precisely.'),
         ('Waarom is de insuline-index hoger dan bij volle melk?', 'In de gebruikte tabellen is de insuline-index van magere melk 90 tegenover 65 voor volle melk, en beide liggen ver boven hun glykemische index. We hebben geen meting die het verschil precies verklaart.'),
         ('Varför är insulinindex högre än för standardmjölk?', 'I tabellerna som används här är insulinindex för skummjölk 90 jämfört med 65 för standardmjölk, och båda ligger långt över sitt glykemiska index. Vi har ingen mätning som förklarar skillnaden exakt.'))),
    135: _f(
        (('هل يرفع حليب اللوز غير المحلّى سكر الدم؟', 'كوب 250 غ فيه نحو 0.2 غ كربوهيدرات متاحة و38 سعرة، فأثره على سكر الدم ضئيل. النسخ المحلّاة تختلف كثيراً، فراجع الملصق.'),
         ('Does unsweetened almond milk raise blood sugar?', 'A 250 g glass has about 0.2 g of available carbohydrate and 38 kcal, so its effect on blood sugar is minimal. Sweetened versions differ a lot, so check the label.'),
         ('Verhoogt ongezoete amandelmelk de bloedsuiker?', 'Een glas van 250 g bevat ongeveer 0,2 g beschikbare koolhydraten en 38 kcal, dus het effect op de bloedsuiker is minimaal. Gezoete varianten verschillen sterk, dus kijk op het etiket.'),
         ('Höjer osötad mandeldryck blodsockret?', 'Ett glas på 250 g innehåller cirka 0,2 g tillgängliga kolhydrater och 38 kcal, så effekten på blodsockret är liten. Sötade varianter skiljer sig mycket, så läs etiketten.')),
        (('هل يعوّض حليب اللوز بروتين حليب البقر؟', 'لا. الكوب فيه نحو 1.5 غ بروتين، مقابل نحو 8 غ في الكوب نفسه من حليب البقر كامل الدسم.'),
         ('Does almond milk replace the protein of cow’s milk?', 'No. A glass has about 1.5 g of protein, versus about 8 g in the same glass of whole cow’s milk.'),
         ('Vervangt amandelmelk het eiwit van koemelk?', 'Nee. Een glas bevat ongeveer 1,5 g eiwit, tegenover ongeveer 8 g in hetzelfde glas volle koemelk.'),
         ('Ersätter mandeldryck proteinet i komjölk?', 'Nej. Ett glas innehåller cirka 1,5 g protein, jämfört med cirka 8 g i samma glas standardmjölk.')),
        (('لماذا لا ينطبق عليه المؤشر الجلايسيمي؟', 'لأنه يحتوي على أقل من 5 غ كربوهيدرات متاحة لكل 100 غ، واختبار المؤشر الجلايسيمي يتطلب 25 إلى 50 غ كربوهيدرات متاحة.'),
         ('Why does the glycemic index not apply?', 'Because it has less than 5 g of available carbohydrate per 100 g, and a glycemic index test needs 25 to 50 g of available carbohydrate.'),
         ('Waarom is de glykemische index niet van toepassing?', 'Omdat het minder dan 5 g beschikbare koolhydraten per 100 g bevat, en een GI-test 25 tot 50 g beschikbare koolhydraten vereist.'),
         ('Varför gäller inte det glykemiska indexet?', 'Eftersom drycken innehåller mindre än 5 g tillgängliga kolhydrater per 100 g, och ett GI-test kräver 25 till 50 g tillgängliga kolhydrater.'))),
    297: _f(
        (('هل في شاي الكركديه المثلّج سكر؟', 'في بياناتنا، كوب 300 غ فيه نحو 9.9 غ كربوهيدرات متاحة، أي قرابة 2.5 ملعقة صغيرة. المنقوع المحضّر في البيت بلا سكر فيه كربوهيدرات أقل بكثير، والنسخ الجاهزة تختلف، فراجع الملصق.'),
         ('Does hibiscus iced tea contain sugar?', 'In our data, a 300 g glass has about 9.9 g of available carbohydrate, roughly 2.5 teaspoons. Home-made tea without sugar has far less, and ready-made versions vary, so check the label.'),
         ('Bevat ijsthee van hibiscus suiker?', 'Volgens onze gegevens bevat een glas van 300 g ongeveer 9,9 g beschikbare koolhydraten, zo’n 2,5 theelepel. Zelfgemaakte thee zonder suiker bevat veel minder en kant-en-klare varianten verschillen, dus kijk op het etiket.'),
         ('Innehåller iste på hibiskus socker?', 'Enligt våra uppgifter innehåller ett glas på 300 g cirka 9,9 g tillgängliga kolhydrater, ungefär 2,5 teskedar. Hemgjort te utan socker innehåller mycket mindre och färdiga varianter varierar, så läs etiketten.')),
        (('هل هو بديل عن المشروبات الغازية؟', 'مقارنة بالكمية نفسها (300 غ) من الكولا العادية، التي فيها 33 غ كربوهيدرات و126 سعرة، الكوب هنا فيه 9.9 غ و45 سعرة.'),
         ('Is it a swap for soft drinks?', 'Compared with the same amount (300 g) of regular cola, which has 33 g of carbohydrate and 126 kcal, a glass here has 9.9 g and 45 kcal.'),
         ('Is het een alternatief voor frisdrank?', 'Vergeleken met dezelfde hoeveelheid (300 g) gewone cola, met 33 g koolhydraten en 126 kcal, bevat een glas hier 9,9 g en 45 kcal.'),
         ('Kan det ersätta läsk?', 'Jämfört med samma mängd (300 g) vanlig cola, som har 33 g kolhydrater och 126 kcal, innehåller ett glas här 9,9 g och 45 kcal.')),
        (('لماذا لا يوجد له مؤشر جلايسيمي؟', 'لأنه يحتوي على أقل من 5 غ كربوهيدرات متاحة لكل 100 غ، واختبار المؤشر الجلايسيمي يتطلب 25 إلى 50 غ كربوهيدرات متاحة.'),
         ('Why is there no glycemic index?', 'Because it has less than 5 g of available carbohydrate per 100 g, and a glycemic index test needs 25 to 50 g of available carbohydrate.'),
         ('Waarom is er geen glykemische index?', 'Omdat het minder dan 5 g beschikbare koolhydraten per 100 g bevat, en een GI-test 25 tot 50 g beschikbare koolhydraten vereist.'),
         ('Varför finns inget glykemiskt index?', 'Eftersom drycken innehåller mindre än 5 g tillgängliga kolhydrater per 100 g, och ett GI-test kräver 25 till 50 g tillgängliga kolhydrater.'))),
    1: _f(
        (('ما كمية الأرز الأبيض التي تبقي الحمل الجلايسيمي منخفضاً؟', 'الحصة المعتادة (150 غ) حملها 26.9 (مرتفع). نحو 55 غ من الأرز المطبوخ تبقي الحمل 10 أو أقل، وتناوله مع الخضار والبروتين يخفّف أثر الوجبة.'),
         ('How much white rice keeps the glycemic load low?', 'The usual portion (150 g) has a glycemic load of 26.9 (high). About 55 g of cooked rice keeps it at 10 or below, and eating it with vegetables and protein softens the meal’s effect.'),
         ('Hoeveel witte rijst houdt de glykemische lading laag?', 'De gebruikelijke portie (150 g) heeft een glykemische lading van 26,9 (hoog). Ongeveer 55 g gekookte rijst houdt die op 10 of lager, en samen met groenten en eiwit eten verzacht het effect van de maaltijd.'),
         ('Hur mycket vitt ris håller den glykemiska belastningen låg?', 'Den vanliga portionen (150 g) har en glykemisk belastning på 26,9 (hög). Cirka 55 g kokt ris håller den på 10 eller lägre, och att äta riset med grönsaker och protein dämpar måltidens effekt.')),
        (('لماذا تختلف قيم المؤشر الجلايسيمي للأرز كثيراً؟', 'قيس الأرز الأبيض في 11 دراسة وتراوحت النتائج بين 45 و86. نوع الأرز (مثل البسمتي أو الأرز اللزج) وطريقة الطهي يغيّران النتيجة.'),
         ('Why do GI values for rice vary so much?', 'White rice was measured in 11 studies, with results from 45 to 86. The rice variety (such as basmati or sticky rice) and the cooking method change the result.'),
         ('Waarom verschillen de GI-waarden van rijst zo sterk?', 'Witte rijst is gemeten in 11 studies, met uitkomsten van 45 tot 86. De rijstsoort (zoals basmati of kleefrijst) en de bereiding veranderen de uitkomst.'),
         ('Varför varierar GI-värdena för ris så mycket?', 'Vitt ris har mätts i 11 studier, med resultat från 45 till 86. Rissorten (till exempel basmati eller klibbris) och tillagningen ändrar resultatet.')),
        (('هل البسمتي أفضل من الأرز الأبيض العادي؟', 'المؤشر الجلايسيمي للبسمتي هنا 61 مقابل 65، وحصة 150 غ حملها 22.3 مقابل 26.9. الفرق محدود، وحجم الحصة أهم.'),
         ('Is basmati better than ordinary white rice?', 'Basmati’s glycemic index here is 61 versus 65, and a 150 g portion has a load of 22.3 versus 26.9. The difference is modest; portion size matters more.'),
         ('Is basmati beter dan gewone witte rijst?', 'De glykemische index van basmati is hier 61 tegenover 65, en een portie van 150 g heeft een lading van 22,3 tegenover 26,9. Het verschil is klein; de portiegrootte telt meer.'),
         ('Är basmatiris bättre än vanligt vitt ris?', 'Basmatirisets glykemiska index är här 61 jämfört med 65, och en portion på 150 g har en belastning på 22,3 jämfört med 26,9. Skillnaden är liten; portionsstorleken spelar större roll.'))),
    14: _f(
        (('هل الأرز البسمتي منخفض المؤشر الجلايسيمي؟', 'مؤشره المقيس 61 (متوسط)، من 6 دراسات تراوحت نتائجها بين 50 و80.'),
         ('Is basmati rice low GI?', 'Its measured glycemic index is 61 (medium), from 6 studies with results from 50 to 80.'),
         ('Heeft basmatirijst een lage GI?', 'De gemeten glykemische index is 61 (gemiddeld), uit 6 studies met uitkomsten van 50 tot 80.'),
         ('Har basmatiris lågt GI?', 'Det uppmätta glykemiska indexet är 61 (medelhögt), från 6 studier med resultat från 50 till 80.')),
        (('ما الحصة المناسبة من البسمتي؟', 'حصة 150 غ حملها الجلايسيمي 22.3 (مرتفع). نحو 65 غ من الأرز المطبوخ تبقي الحمل 10 أو أقل.'),
         ('What is a suitable portion of basmati?', 'A 150 g portion has a glycemic load of 22.3 (high). About 65 g of cooked rice keeps the load at 10 or below.'),
         ('Wat is een geschikte portie basmati?', 'Een portie van 150 g heeft een glykemische lading van 22,3 (hoog). Ongeveer 65 g gekookte rijst houdt de lading op 10 of lager.'),
         ('Vilken portion basmatiris passar?', 'En portion på 150 g har en glykemisk belastning på 22,3 (hög). Cirka 65 g kokt ris håller belastningen på 10 eller lägre.')),
        (('ما الفرق بين البسمتي والأرز الأبيض العادي؟', 'المؤشر 61 مقابل 65، والحمل لحصة 150 غ 22.3 مقابل 26.9، والسعرات 182 مقابل 195. الفرق موجود لكنه محدود.'),
         ('How does basmati compare with ordinary white rice?', 'Glycemic index 61 versus 65, glycemic load per 150 g 22.3 versus 26.9, and 182 versus 195 kcal. There is a difference, but it is modest.'),
         ('Hoe verhoudt basmati zich tot gewone witte rijst?', 'Glykemische index 61 tegenover 65, glykemische lading per 150 g 22,3 tegenover 26,9, en 182 tegenover 195 kcal. Er is een verschil, maar het is klein.'),
         ('Hur står sig basmatiris mot vanligt vitt ris?', 'Glykemiskt index 61 jämfört med 65, glykemisk belastning per 150 g 22,3 jämfört med 26,9, och 182 jämfört med 195 kcal. Det finns en skillnad, men den är liten.'))),
    3: _f(
        (('كم يرفع الخبز الأبيض سكر الدم؟', 'مؤشره المقيس 70 (مرتفع)، من 24 دراسة تراوحت نتائجها بين 40 و88. حصة 50 غ حملها 16.2 (متوسط)، ونحو 30 غ تبقي الحمل 10 أو أقل.'),
         ('How much does white bread raise blood sugar?', 'Its measured glycemic index is 70 (high), from 24 studies with results from 40 to 88. A 50 g portion has a load of 16.2 (medium); about 30 g keeps the load at 10 or below.'),
         ('Hoeveel verhoogt wit brood de bloedsuiker?', 'De gemeten glykemische index is 70 (hoog), uit 24 studies met uitkomsten van 40 tot 88. Een portie van 50 g heeft een lading van 16,2 (gemiddeld); ongeveer 30 g houdt de lading op 10 of lager.'),
         ('Hur mycket höjer vitt bröd blodsockret?', 'Det uppmätta glykemiska indexet är 70 (högt), från 24 studier med resultat från 40 till 88. En portion på 50 g har en belastning på 16,2 (medelhög); cirka 30 g håller belastningen på 10 eller lägre.')),
        (('ما معنى أن مؤشر الإنسولين للخبز الأبيض 100؟', 'الخبز الأبيض هو الطعام المرجعي في جدول مؤشر الإنسولين، فتُقاس الأطعمة الأخرى مقارنة به.'),
         ('What does an insulin index of 100 for white bread mean?', 'White bread is the reference food of the insulin index table, so other foods are measured against it.'),
         ('Wat betekent een insuline-index van 100 voor wit brood?', 'Wit brood is het referentievoedingsmiddel van de insuline-indextabel; andere producten worden ermee vergeleken.'),
         ('Vad betyder insulinindex 100 för vitt bröd?', 'Vitt bröd är referenslivsmedlet i insulinindextabellen, och andra livsmedel jämförs med det.')),
        (('الخبز الأبيض أم الأسمر؟', 'لكل 50 غ: المؤشر 70 مقابل 54، والحمل 16.2 مقابل 9.2، والألياف 1.4 مقابل 3.5 غ. أما مؤشر الإنسولين فمتقارب (100 مقابل 96).'),
         ('White or whole wheat bread?', 'Per 50 g: glycemic index 70 versus 54, load 16.2 versus 9.2, fibre 1.4 versus 3.5 g. The insulin index is similar (100 versus 96).'),
         ('Wit of volkorenbrood?', 'Per 50 g: glykemische index 70 tegenover 54, lading 16,2 tegenover 9,2, vezels 1,4 tegenover 3,5 g. De insuline-index is vergelijkbaar (100 tegenover 96).'),
         ('Vitt bröd eller fullkornsbröd?', 'Per 50 g: glykemiskt index 70 jämfört med 54, belastning 16,2 jämfört med 9,2, fibrer 1,4 jämfört med 3,5 g. Insulinindex är likartat (100 jämfört med 96).'))),
    4: _f(
        (('هل خبز القمح الكامل منخفض المؤشر الجلايسيمي؟', 'مؤشره المقيس 54 (منخفض)، من 3 دراسات تراوحت نتائجها بين 45 و70. حصة 50 غ حملها 9.2 (منخفض).'),
         ('Is whole wheat bread low GI?', 'Its measured glycemic index is 54 (low), from 3 studies with results from 45 to 70. A 50 g portion has a load of 9.2 (low).'),
         ('Heeft volkorenbrood een lage GI?', 'De gemeten glykemische index is 54 (laag), uit 3 studies met uitkomsten van 45 tot 70. Een portie van 50 g heeft een lading van 9,2 (laag).'),
         ('Har fullkornsbröd lågt GI?', 'Det uppmätta glykemiska indexet är 54 (lågt), från 3 studier med resultat från 45 till 70. En portion på 50 g har en belastning på 9,2 (låg).')),
        (('لماذا مؤشر الإنسولين له قريب من الخبز الأبيض؟', 'مؤشر الإنسولين هنا 96 مقابل 100 للخبز الأبيض، رغم أن المؤشر الجلايسيمي أقل بوضوح (54 مقابل 70). أي أن أثره على السكر أقل، لكن استجابة الإنسولين متقاربة.'),
         ('Why is its insulin index close to white bread?', 'Its insulin index is 96 versus 100 for white bread, even though its glycemic index is clearly lower (54 versus 70). Its effect on blood sugar is smaller, but the insulin response is similar.'),
         ('Waarom ligt de insuline-index dicht bij wit brood?', 'De insuline-index is 96 tegenover 100 voor wit brood, hoewel de glykemische index duidelijk lager is (54 tegenover 70). Het effect op de bloedsuiker is kleiner, maar de insulinereactie is vergelijkbaar.'),
         ('Varför ligger insulinindex nära vitt bröd?', 'Insulinindex är 96 jämfört med 100 för vitt bröd, trots att det glykemiska indexet är tydligt lägre (54 jämfört med 70). Effekten på blodsockret är mindre, men insulinsvaret är likartat.')),
        (('كم فيه من الألياف؟', 'حصة 50 غ فيها نحو 3.5 غ ألياف، مقابل 1.4 غ في الكمية نفسها من الخبز الأبيض.'),
         ('How much fibre does it have?', 'A 50 g portion has about 3.5 g of fibre, versus 1.4 g in the same amount of white bread.'),
         ('Hoeveel vezels bevat het?', 'Een portie van 50 g bevat ongeveer 3,5 g vezels, tegenover 1,4 g in dezelfde hoeveelheid wit brood.'),
         ('Hur mycket fibrer innehåller det?', 'En portion på 50 g innehåller cirka 3,5 g fibrer, jämfört med 1,4 g i samma mängd vitt bröd.'))),
    26: _f(
        (('هل ترفع البطاطا المسلوقة سكر الدم كثيراً؟', 'مؤشرها المقيس 69 (متوسط)، وحصة 150 غ حملها 18.8 (متوسط). نحو 75 غ تبقي الحمل 10 أو أقل.'),
         ('Does boiled potato raise blood sugar a lot?', 'Its measured glycemic index is 69 (medium), and a 150 g portion has a load of 18.8 (medium). About 75 g keeps the load at 10 or below.'),
         ('Verhoogt gekookte aardappel de bloedsuiker sterk?', 'De gemeten glykemische index is 69 (gemiddeld) en een portie van 150 g heeft een lading van 18,8 (gemiddeld). Ongeveer 75 g houdt de lading op 10 of lager.'),
         ('Höjer kokt potatis blodsockret mycket?', 'Det uppmätta glykemiska indexet är 69 (medelhögt) och en portion på 150 g har en belastning på 18,8 (medelhög). Cirka 75 g håller belastningen på 10 eller lägre.')),
        (('لماذا تختلف القيم بين 38 و103؟', 'قيست البطاطا المسلوقة في 13 دراسة. النوع ومدة السلق وتناولها ساخنة أو بعد التبريد تغيّر النتيجة.'),
         ('Why do the values range from 38 to 103?', 'Boiled potato was measured in 13 studies. The variety, the boiling time and eating it hot or cooled change the result.'),
         ('Waarom lopen de waarden van 38 tot 103?', 'Gekookte aardappel is gemeten in 13 studies. Het ras, de kooktijd en of je hem warm of afgekoeld eet, veranderen de uitkomst.'),
         ('Varför varierar värdena från 38 till 103?', 'Kokt potatis har mätts i 13 studier. Sorten, koktiden och om potatisen äts varm eller avsvalnad ändrar resultatet.')),
        (('لماذا مؤشر الإنسولين للبطاطا مرتفع؟', 'مؤشر الإنسولين للبطاطا المسلوقة 121، وهو من أعلى القيم في الجدول وأعلى من الخبز الأبيض (100)، مع أن مؤشرها الجلايسيمي 69.'),
         ('Why is the insulin index of potato high?', 'The insulin index of boiled potato is 121, one of the highest values in the table and higher than white bread (100), while its glycemic index is 69.'),
         ('Waarom is de insuline-index van aardappel hoog?', 'De insuline-index van gekookte aardappel is 121, een van de hoogste waarden in de tabel en hoger dan wit brood (100), terwijl de glykemische index 69 is.'),
         ('Varför är potatisens insulinindex högt?', 'Insulinindex för kokt potatis är 121, ett av de högsta värdena i tabellen och högre än vitt bröd (100), medan det glykemiska indexet är 69.'))),
    27: _f(
        (('هل البطاطا الحلوة أفضل من البطاطا العادية لسكر الدم؟', 'المؤشر متقارب (67 مقابل 69 للبطاطا المسلوقة). حصة 130 غ من البطاطا الحلوة حملها 15.4 وفيها 4.3 غ ألياف، مقابل 18.8 و2.7 غ لحصة 150 غ من البطاطا المسلوقة.'),
         ('Is sweet potato better than potato for blood sugar?', 'The glycemic index is similar (67 versus 69 for boiled potato). A 130 g portion of sweet potato has a load of 15.4 and 4.3 g of fibre, versus 18.8 and 2.7 g for a 150 g portion of boiled potato.'),
         ('Is zoete aardappel beter dan aardappel voor de bloedsuiker?', 'De glykemische index is vergelijkbaar (67 tegenover 69 voor gekookte aardappel). Een portie zoete aardappel van 130 g heeft een lading van 15,4 en 4,3 g vezels, tegenover 18,8 en 2,7 g voor 150 g gekookte aardappel.'),
         ('Är sötpotatis bättre än potatis för blodsockret?', 'Det glykemiska indexet är likartat (67 jämfört med 69 för kokt potatis). En portion sötpotatis på 130 g har en belastning på 15,4 och 4,3 g fibrer, jämfört med 18,8 och 2,7 g för 150 g kokt potatis.')),
        (('لماذا تتراوح النتائج بين 37 و94؟', 'قيست البطاطا الحلوة في 10 دراسات. الصنف وطريقة الطهي (سلق أو شوي) يغيّران النتيجة كثيراً.'),
         ('Why do the results range from 37 to 94?', 'Sweet potato was measured in 10 studies. The variety and the cooking method (boiled or roasted) change the result a lot.'),
         ('Waarom lopen de uitkomsten van 37 tot 94?', 'Zoete aardappel is gemeten in 10 studies. Het ras en de bereiding (gekookt of geroosterd) veranderen de uitkomst sterk.'),
         ('Varför varierar resultaten från 37 till 94?', 'Sötpotatis har mätts i 10 studier. Sorten och tillagningen (kokt eller ugnsrostad) ändrar resultatet mycket.')),
        (('ما الحصة التي تبقي الحمل منخفضاً؟', 'نحو 80 غ من البطاطا الحلوة المشوية تبقي الحمل الجلايسيمي 10 أو أقل.'),
         ('What portion keeps the load low?', 'About 80 g of roasted sweet potato keeps the glycemic load at 10 or below.'),
         ('Welke portie houdt de lading laag?', 'Ongeveer 80 g geroosterde zoete aardappel houdt de glykemische lading op 10 of lager.'),
         ('Vilken portion håller belastningen låg?', 'Cirka 80 g ugnsrostad sötpotatis håller den glykemiska belastningen på 10 eller lägre.'))),
    63: _f(
        (('كم من التمر يبقي الحمل الجلايسيمي منخفضاً؟', 'حصة 40 غ حملها 13.9 (متوسط). نحو 25 غ من التمر المجفف تبقي الحمل 10 أو أقل.'),
         ('How many dates keep the glycemic load low?', 'A 40 g portion has a load of 13.9 (medium). About 25 g of dried dates keeps the load at 10 or below.'),
         ('Hoeveel dadels houden de glykemische lading laag?', 'Een portie van 40 g heeft een lading van 13,9 (gemiddeld). Ongeveer 25 g gedroogde dadels houdt de lading op 10 of lager.'),
         ('Hur många dadlar håller den glykemiska belastningen låg?', 'En portion på 40 g har en belastning på 13,9 (medelhög). Cirka 25 g torkade dadlar håller belastningen på 10 eller lägre.')),
        (('ما المؤشر الجلايسيمي للتمر؟', 'القيمة المعروضة 52 (منخفض)، من 9 دراسات تراوحت نتائجها بين 36 و75. نوع التمر ودرجة نضجه يغيّران النتيجة.'),
         ('What is the glycemic index of dates?', 'The value shown is 52 (low), from 9 studies with results from 36 to 75. The date variety and ripeness change the result.'),
         ('Wat is de glykemische index van dadels?', 'De getoonde waarde is 52 (laag), uit 9 studies met uitkomsten van 36 tot 75. De dadelsoort en de rijpheid veranderen de uitkomst.'),
         ('Vilket glykemiskt index har dadlar?', 'Värdet här är 52 (lågt), från 9 studier med resultat från 36 till 75. Sorten och mognadsgraden ändrar resultatet.')),
        (('كم من الكربوهيدرات في حصة التمر؟', 'حصة 40 غ فيها نحو 26.8 غ كربوهيدرات متاحة (قرابة 6.5 ملاعق صغيرة) و3.2 غ ألياف.'),
         ('How much carbohydrate is in a portion of dates?', 'A 40 g portion has about 26.8 g of available carbohydrate (roughly 6.5 teaspoons) and 3.2 g of fibre.'),
         ('Hoeveel koolhydraten zitten er in een portie dadels?', 'Een portie van 40 g bevat ongeveer 26,8 g beschikbare koolhydraten (zo’n 6,5 theelepel) en 3,2 g vezels.'),
         ('Hur mycket kolhydrater finns i en portion dadlar?', 'En portion på 40 g innehåller cirka 26,8 g tillgängliga kolhydrater (ungefär 6,5 teskedar) och 3,2 g fibrer.'))),
    51: _f(
        (('هل البطيخ مرتفع المؤشر الجلايسيمي؟', 'في الجداول الدولية المستخدمة هنا، مؤشره المقيس 50 (منخفض)، من 3 دراسات بنتائج متقاربة (47 إلى 55).'),
         ('Is watermelon high GI?', 'In the international tables used here, its measured glycemic index is 50 (low), from 3 studies with close results (47 to 55).'),
         ('Heeft watermeloen een hoge GI?', 'In de gebruikte internationale tabellen is de gemeten glykemische index 50 (laag), uit 3 studies met vergelijkbare uitkomsten (47 tot 55).'),
         ('Har vattenmelon högt GI?', 'I de internationella tabellerna som används här är det uppmätta glykemiska indexet 50 (lågt), från 3 studier med närliggande resultat (47 till 55).')),
        (('ما الحصة المناسبة من البطيخ؟', 'حصة 280 غ حملها 10.6، فوق حد الحمل المنخفض بقليل. نحو 260 غ تبقي الحمل 10 أو أقل.'),
         ('What is a suitable portion of watermelon?', 'A 280 g portion has a load of 10.6, just above the low range. About 260 g keeps the load at 10 or below.'),
         ('Wat is een geschikte portie watermeloen?', 'Een portie van 280 g heeft een lading van 10,6, net boven het lage bereik. Ongeveer 260 g houdt de lading op 10 of lager.'),
         ('Vilken portion vattenmelon passar?', 'En portion på 280 g har en belastning på 10,6, strax över det låga intervallet. Cirka 260 g håller belastningen på 10 eller lägre.')),
        (('كم سعرة في حصة البطيخ؟', 'حصة 280 غ فيها نحو 84 سعرة و21.3 غ كربوهيدرات متاحة.'),
         ('How many calories are in a portion?', 'A 280 g portion has about 84 kcal and 21.3 g of available carbohydrate.'),
         ('Hoeveel calorieën zitten er in een portie?', 'Een portie van 280 g bevat ongeveer 84 kcal en 21,3 g beschikbare koolhydraten.'),
         ('Hur många kalorier finns i en portion?', 'En portion på 280 g innehåller cirka 84 kcal och 21,3 g tillgängliga kolhydrater.'))),
    5: _f(
        (('هل المعكرونة أقل في المؤشر الجلايسيمي من الأرز؟', 'المؤشر المقيس للمعكرونة البيضاء 49 (منخفض) مقابل 65 للأرز الأبيض، والحمل لحصة 150 غ 17.1 مقابل 26.9.'),
         ('Is pasta lower GI than rice?', 'The measured glycemic index of white pasta is 49 (low) versus 65 for white rice, and the load per 150 g is 17.1 versus 26.9.'),
         ('Heeft pasta een lagere GI dan rijst?', 'De gemeten glykemische index van witte pasta is 49 (laag) tegenover 65 voor witte rijst, en de lading per 150 g is 17,1 tegenover 26,9.'),
         ('Har pasta lägre GI än ris?', 'Det uppmätta glykemiska indexet för vit pasta är 49 (lågt) jämfört med 65 för vitt ris, och belastningen per 150 g är 17,1 jämfört med 26,9.')),
        (('لماذا تختلف النتائج بين 33 و64؟', 'قيست المعكرونة في 10 دراسات. الشكل ومدة الطهي يغيّران النتيجة.'),
         ('Why do the results range from 33 to 64?', 'Pasta was measured in 10 studies. The shape and the cooking time change the result.'),
         ('Waarom lopen de uitkomsten van 33 tot 64?', 'Pasta is gemeten in 10 studies. De vorm en de kooktijd veranderen de uitkomst.'),
         ('Varför varierar resultaten från 33 till 64?', 'Pasta har mätts i 10 studier. Formen och koktiden ändrar resultatet.')),
        (('ما الحصة التي تبقي الحمل منخفضاً؟', 'حصة 150 غ حملها 17.1 (متوسط). نحو 85 غ من المعكرونة المطبوخة تبقي الحمل 10 أو أقل.'),
         ('What portion keeps the load low?', 'A 150 g portion has a load of 17.1 (medium). About 85 g of cooked pasta keeps the load at 10 or below.'),
         ('Welke portie houdt de lading laag?', 'Een portie van 150 g heeft een lading van 17,1 (gemiddeld). Ongeveer 85 g gekookte pasta houdt de lading op 10 of lager.'),
         ('Vilken portion håller belastningen låg?', 'En portion på 150 g har en belastning på 17,1 (medelhög). Cirka 85 g kokt pasta håller belastningen på 10 eller lägre.'))),
}


# the key numbers, woven into the end of the food's opening paragraph (user, 2026-12-09): values from js/data.js only
NUM = {
    'ar': dict(open_d='وبالأرقام، في الكوب الواحد ({p} غ) ', open_c='وبالأرقام، في الفنجان الواحد ({p} غ) ', open_n='وبالأرقام، في العلبة الواحدة ({p} غ) ', open_f='وبالأرقام، في الحصة المعتادة ({p} غ) ',
               kcal='{v} سعرة', carb='{v} غ كربوهيدرات متاحة', carb_lt='أقل من 1 غ كربوهيدرات', prot='{v} غ بروتين',
               fib='{v} غ ألياف', gi='، ومؤشره الجلايسيمي {gi} ({lvl}{est}) وحمله الجلايسيمي {gl} ({lvl2}).', est='، تقديري',
               na='، ولا ينطبق عليه المؤشر الجلايسيمي لأن كربوهيدراته المتاحة أقل من 5 غ لكل 100 غ.'),
    'en': dict(open_d='In numbers, one glass ({p} g) has about ', open_c='In numbers, one cup ({p} g) has about ', open_n='In numbers, one can ({p} g) has about ', open_f='In numbers, a usual portion ({p} g) has about ',
               kcal='{v} kcal', carb='{v} g of available carbohydrate', carb_lt='less than 1 g of carbohydrate',
               prot='{v} g of protein', fib='{v} g of fibre',
               gi='; its glycemic index is {gi} ({lvl}{est}) and its glycemic load {gl} ({lvl2}).', est=', estimated',
               na='; the glycemic index does not apply because it has less than 5 g of available carbohydrate per 100 g.'),
    'nl': dict(open_d='In cijfers: één glas ({p} g) bevat ongeveer ', open_c='In cijfers: één kopje ({p} g) bevat ongeveer ', open_n='In cijfers: één blikje ({p} g) bevat ongeveer ', open_f='In cijfers: een gebruikelijke portie ({p} g) bevat ongeveer ',
               kcal='{v} kcal', carb='{v} g beschikbare koolhydraten', carb_lt='minder dan 1 g koolhydraten',
               prot='{v} g eiwit', fib='{v} g vezels',
               gi='; de glykemische index is {gi} ({lvl}{est}) en de glykemische lading {gl} ({lvl2}).', est=', geschat',
               na='; de glykemische index is niet van toepassing, omdat het minder dan 5 g beschikbare koolhydraten per 100 g bevat.'),
    'sv': dict(open_d='I siffror: ett glas ({p} g) innehåller cirka ', open_c='I siffror: en kopp ({p} g) innehåller cirka ', open_n='I siffror: en burk ({p} g) innehåller cirka ', open_f='I siffror: en vanlig portion ({p} g) innehåller cirka ',
               kcal='{v} kcal', carb='{v} g tillgängliga kolhydrater', carb_lt='mindre än 1 g kolhydrater',
               prot='{v} g protein', fib='{v} g fibrer',
               gi='; det glykemiska indexet är {gi} ({lvl}{est}) och den glykemiska belastningen {gl} ({lvl2}).', est=', uppskattat',
               na='; det glykemiska indexet gäller inte eftersom livsmedlet innehåller mindre än 5 g tillgängliga kolhydrater per 100 g.'),
}
DRINKS = {132, 140, 133, 138, 139, 69, 70, 135, 297}


def numbers_sentence(food, lang, p, fmt, gi=None, gl=None, gi_word='', gl_word='', measured=True):
    t, k = NUM[lang], p / 100
    carb = food['avail'] * k
    items = [t['kcal'].format(v=round(food['kcal'] * k)),
             t['carb'].format(v=fmt(round(carb, 1))) if carb >= 1 else t['carb_lt']]
    if (food['protein'] or 0) * k >= 1:
        items.append(t['prot'].format(v=fmt(round(food['protein'] * k, 1))))
    if (food['fiber'] or 0) * k >= 0.5:
        items.append(t['fib'].format(v=fmt(round(food['fiber'] * k, 1))))
    if lang == 'ar':
        listed = ' و'.join(items)
    else:
        listed = ', '.join(items[:-1]) + {'en': ' and ', 'nl': ' en ', 'sv': ' och '}[lang] + items[-1]
    tail = (t['gi'].format(gi=int(gi), lvl=gi_word, est='' if measured else t['est'], gl=fmt(gl), lvl2=gl_word)
            if gi is not None else t['na'])
    key = 'open_c' if food['id'] in (132, 133) else 'open_n' if food['id'] == 140 else 'open_d' if food['id'] in DRINKS else 'open_f'
    return t[key].format(p=p) + listed + tail
