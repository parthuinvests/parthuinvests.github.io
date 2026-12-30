"""Builds one page per IPO (ipo/<name>.html), ipo/index.html and sitemap.xml from ipos.json.
Videos come from _tools/videos.json (IPO name as in ipos.json -> YouTube id, upload date, length), kept apart so data updates never touch them.
Run from the repository root: python3 _tools/build_pages.py"""
import json, re, glob, os, html, statistics, datetime
B = 'https://parthuinvests.in/'
PUB = 'ca-pub-8376432671989028'
e = html.escape
D = json.load(open('ipos.json', encoding='utf-8'))
V = json.load(open('_tools/videos.json', encoding='utf-8'))
os.makedirs('ipo', exist_ok=True)
slug = lambda n: re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', n.lower())) + '-ipo'
dt = lambda s: datetime.date.fromisoformat(s)
day = lambda s: f'{dt(s).day} {dt(s):%B %Y}'
def num(n, d=2):
    s = f'{abs(n):.{d}f}'.rstrip('0').rstrip('.') if isinstance(n, float) else str(abs(n))
    i, _, f = s.partition('.')
    if len(i) > 3:
        h, t = i[:-3], i[-3:]
        i = re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', h) + ',' + t
    return ('−' if n < 0 else '') + i + ('.' + f if f else '')
rs = lambda n: ('−₹' + num(-n)) if n < 0 else '₹' + num(n)
band = lambda x: rs(x['hi']) if x.get('lo', x['hi']) == x['hi'] else f"{rs(x['lo'])} to {rs(x['hi'])}"
table = lambda rows, head=None: '<div class="tb"><table>' + ('<tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr>' if head else '') + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table></div>'
money = lambda s: s.replace('Rs ', '₹')

def lots(x):
    '''Minimum application per group at the top price; same rules as lots() in index.html. "min" is one lot for mainboard, two for SME.'''
    lot = x['min'] // 2 if x['sme'] else x['min']
    one = lot * x['hi']
    a = 2 if x['sme'] else 1
    b = max(a + 1, int(200000 // one) + 1)
    c = max(b, int(1000000 // one) + 1)
    rows = [('Retail', a, 2 if x['sme'] else b - 1), ('Small HNI', b, c - 1), ('Big HNI', c, 0)]
    return lot, one, [(n, f, t, f * lot, f * one) for n, f, t in rows if not t or t >= f]

def shell(path, title, h1, desc, body, up='../', extra=''):
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{B}{path}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{B}banner.png"><meta property="og:type" content="article"><meta name="theme-color" content="#0b5239"><link rel="icon" href="{up}icon-192.png"><link rel="stylesheet" href="{up}guides/style.css">{extra}<script data-goatcounter="https://parthuinvests.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script><meta name="google-adsense-account" content="{PUB}"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={PUB}" crossorigin="anonymous"></script></head><body>
<header><a href="{up}"><img src="{up}icon-192.png" alt="" width="44" height="44">Parthu’s IPO Diary</a><nav aria-label="Menu"><a href="{up}">IPO list</a><a href="{up}guides/">Guides</a><a href="{up}about.html">About Us</a><a href="{up}contact.html">Contact Us</a></nav></header><main><h1>{e(h1)}</h1>
{body}</main><footer><a href="{up}">IPO list</a><a href="{up}ipo/">IPO pages</a><a href="{up}guides/">Guides</a><a href="{up}about.html">About Us</a><a href="{up}contact.html">Contact Us</a><a href="{up}disclaimer.html">Disclaimer</a><a href="{up}privacy.html">Privacy policy</a><br>For information only, not investment advice.</footer></body></html>
'''

def video(n):
    v = V.get(n)
    if not v: return ''
    t = f'{n} IPO analysis in Hindi'
    m, s = v['len'].split(':')
    ld = {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': t, 'description': f'{n} IPO explained in Hindi: company, issue size, profit, debt, P/E and peers.', 'thumbnailUrl': f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg', 'uploadDate': v['date'], 'duration': f'PT{m}M{s}S', 'embedUrl': f'https://www.youtube.com/embed/{v["id"]}'}
    return f'<h2>Watch the analysis in Hindi</h2><iframe src="https://www.youtube-nocookie.com/embed/{v["id"]}" title="{e(t)}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" style="display:block;width:100%;max-width:300px;aspect-ratio:9/16;border:0;border-radius:16px;background:#0b5239"></iframe><p class="by">{v["len"]} minutes, made {day(v["date"])}. Figures on this page may be newer. <a href="https://www.youtube.com/watch?v={v["id"]}">Open it on YouTube</a></p><script type="application/ld+json">{json.dumps(ld).replace("<", chr(92) + "u003c")}</script>'

def page(x):
    n, L = x['name'], 'lp' in x
    kind = 'SME' if x['sme'] else 'mainboard'
    o = [f'<p class="by">Updated {day(x["checked"])}</p><p class="lead">{e(money(x["biz"]))}</p>']
    if L:
        p = (x['lp'] / x['hi'] - 1) * 100
        w = 'above' if p > 0.05 else 'below' if p < -0.05 else 'at'
        o.append(f'<p>{e(n)} listed on {day(x["list"])} at {rs(x["lp"])}, ' + (f'{abs(p):.1f}% {w} its issue price of {rs(x["hi"])}.' if w != 'at' else f'the same as its issue price of {rs(x["hi"])}.') + f' It was {"an SME" if x["sme"] else "a mainboard"} IPO.</p>')
        o.append('<h2>Listing result</h2>' + table([['Issue price', rs(x['hi'])], ['Listing price', rs(x['lp'])], ['Change on listing', f'{"+" if p > 0 else "−" if p < 0 else ""}{abs(p):.1f}%'], ['Listing date', day(x['list'])]]))
    else:
        o.append(f'<p>{e(n)} is {"an SME" if x["sme"] else "a mainboard"} IPO. Bidding runs from {day(x["open"])} to {day(x["close"])} in the price band of {band(x)} per share. The smallest retail application is {num(x["min"])} shares, which needs {rs(x["min"] * x["hi"])} at the top price.</p>')
        r = [['Bidding opens', day(x['open'])], ['Bidding closes', day(x['close'])]]
        if x.get('allot'): r.append(['Allotment (expected)', day(x['allot'])])
        if x.get('list'): r.append(['Listing (expected)', day(x['list'])])
        o.append(f'<h2>{e(n)} IPO dates</h2>' + table(r))
        r = [['Price band', band(x)], ['1 lot', num(lots(x)[0]) + ' shares'], ['Price of 1 lot', rs(lots(x)[1])]]
        if x.get('fv'): r.append(['Face value', rs(x['fv'])])
        t = '<h2>Price and lot size</h2>' + table(r) + '<h2>Minimum investment for retail, small HNI and big HNI</h2>'
        t += table([[n_, (f'{f}' if f == to else f'{f}–{to}') if to else f'{f}+', num(sh), rs(amt)] for n_, f, to, sh, amt in lots(x)[2]], ['Group', 'Lots', 'Shares', 'Amount'])
        t += '<p>' + ('In an SME IPO, a retail investor applies for exactly 2 lots. ' if x['sme'] else '') + f'Amounts are at the top price of {rs(x["hi"])}. Retail is up to ₹2 lakh{", except in SME IPOs" if x["sme"] else ""}, small HNI is above ₹2 lakh and up to ₹10 lakh, and big HNI is above ₹10 lakh. <a href="../guides/retail-shni-bhni.html">Which category are you in?</a></p>'
        o.append(t)
        if x.get('sub') is not None:
            c = x.get('cat')
            t = f'<h2>Subscription</h2><p>The issue was subscribed <b>{x["sub"]:.2f} times</b> ({"final figure" if x.get("at") == "final" else "as of " + e(x.get("at", day(x["checked"])))}).</p>'
            if c: t += table([[k, f'{v:.2f} times'] for k, v in zip(['QIB (institutions)', 'NII (large investors)', 'Retail'], c) if v is not None], ['Group', 'Subscribed'])
            o.append(t + '<p><a href="../guides/subscription-numbers.html">What subscription numbers tell you</a></p>')
        if x.get('gmp') is not None:
            g = x['gmp']; pc = g / x['hi'] * 100; rg = x.get('gmpRange')
            o.append(f'<section id="gmp" data-c="{x["checked"]}"><h2>{e(n)} IPO GMP (Buzz)</h2><p><b>{rs(g)} per share ({"+" if pc > 0 else "−" if pc < 0 else ""}{abs(pc):.1f}%), unverified.</b> Quoted {e(x.get("gmpAt", "without a time"))}.{f" Other quotes ranged from {rs(rg[0])} to {rs(rg[1])}." if rg and rg[0] != rg[1] else ""}</p><p>We call grey market premium (GMP) “Buzz”. It comes from unofficial trades, can be manipulated, and is not a forecast of the listing price. <a href="../guides/what-is-gmp.html">Why GMP can mislead you</a></p></section><script>(s=>{{if(Date.now()-Date.parse(s.dataset.c)>2*864e5)s.innerHTML="<h2>GMP (Buzz)</h2><p>No current quote. The last one is too old to show.</p>"}})(document.getElementById("gmp"))</script>')
    o.append(video(n))
    if x.get('size'):
        r = [['Issue size', rs(x['size']) + ' crore']]
        if x.get('fresh') is not None: r.append(['Fresh issue (money to the company)', rs(x['fresh']) + ' crore'])
        if x.get('ofs') is not None: r.append(['Offer for sale (money to sellers)', rs(x['ofs']) + ' crore'])
        t = '<h2>Where the money goes</h2>' + table(r)
        if x.get('ofs') is not None and x['size']:
            s = x['ofs'] / x['size'] * 100
            t += '<p>' + ('The whole issue is an offer for sale, so the company itself receives nothing.' if s > 99.5 else 'There is no offer for sale. All the money goes to the company.' if s < .5 else f'About {s:.0f}% of the issue is an offer for sale. That part goes to existing shareholders, not to the company.') + '</p>'
        if x.get('use') and not (x.get('ofs') and x['ofs'] / x['size'] > .995): t += f'<p><b>Planned use:</b> {e(money(x["use"]))}</p>'
        o.append(t)
    F = x.get('fin') or []
    if F:
        lab = x.get('finLabel', 'Revenue')
        t = '<h2>Company financials</h2>' + table([[f[0]] + ['Not found' if v is None else rs(v) for v in f[1:3]] for f in F], ['Year', lab + ', ₹ crore', 'Profit after tax, ₹ crore'])
        a, b = F[-2:] if len(F) > 1 else (None, None)
        if a and None not in a[1:3] + b[1:3] and a[1] > 0:
            g = (b[1] / a[1] - 1) * 100
            q = 'stayed about the same' if abs(g) < .5 else f'{"rose" if g > 0 else "fell"} {abs(g):.0f}%'
            t += f'<p>{e(lab)} {q} in {b[0]} compared with {a[0]}. Profit after tax went from {rs(a[2])} crore to {rs(b[2])} crore.'
            if b[2] < 0: t += f' It made a loss in {b[0]}.'
            elif b[1] > 0: t += f' The company kept about {b[2] / b[1] * 100:.1f}% of its {e(lab.lower())} as profit in {b[0]}.'
            t += '</p>'
        o.append(t)
    r = [[a, e(x[k])] for a, k in (('Lead manager', 'lead'), ('Registrar', 'reg'), ('Exchange', 'exch')) if x.get(k)]
    if r: o.append('<h2>Who runs the issue</h2>' + table(r))
    pe = ''
    if not L and x.get('pe'):
        t = f'<h2>Is the price high? P/E and peers</h2><p>At the top price the P/E is <b>{x["pe"]:g}</b> ({e(x.get("peNote", ""))}).</p>'
        P = x.get('peers')
        if P:
            t += table([[e(q[0]), 'Loss or not found' if q[1] is None else f'{q[1]:g}'] for q in P], ['Listed peer', 'P/E'])
            v = [q[1] for q in P if q[1]]
            if len(v) > 1:
                m = statistics.median(v)
                t += f'<p>The middle P/E of these peers is {m:.1f}, so this IPO is priced {"above" if x["pe"] > m * 1.03 else "below" if x["pe"] < m * .97 else "close to"} it. A higher or lower P/E alone does not make an IPO good or bad.</p>'
            if x.get('peersAt'): t += f'<p class="by">Peer prices as of {e(x["peersAt"])}.</p>'
            if x.get('peersNote'): t += f'<p>{e(x["peersNote"])}</p>'
        elif P == []: t += '<p>The prospectus says there are no comparable listed companies.</p>'
        pe = (t + '<p><a href="../guides/is-the-ipo-price-high.html">How to judge an IPO price</a></p>')
    s = re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', n.lower()))
    if not L: o.append(f'<h2>Check allotment</h2><p>Results usually appear late in the evening of the allotment date, on the registrar’s own website. <a href="../#allotment">Open the allotment checker</a></p>')
    o.append(pe)
    o.append(f'<div class="box"><p>See the live numbers for every open IPO in <a href="../">Parthu’s IPO Diary</a>, or <a href="../#get">get the free Android app</a>.</p></div><p class="by">Compiled from public sources. Dates and figures can change, so check the RHP and the NSE or BSE website before you apply.</p>')
    p = f'ipo/{slug(n)}.html'
    title = f'{n} IPO: listing price, result and financials' if L else f'{n} IPO: date, price, GMP, allotment, P/E'
    desc = f'{n} IPO listed at {rs(x["lp"])} against an issue price of {rs(x["hi"])}. Issue size, use of money and company financials.' if L else f'{n} IPO opens {day(x["open"])} and closes {day(x["close"])}. Price {band(x)}, minimum {rs(x["min"] * x["hi"])}. Dates, subscription, unverified GMP, P/E and peers.'
    open(p, 'w', encoding='utf-8').write(shell(p, title, f'{n} IPO', desc, ''.join(o)))
    return p

made = {page(x): x for x in D if x.get('biz') and x.get('fin')}
live = [(p, x) for p, x in made.items() if 'lp' not in x]; done = [(p, x) for p, x in made.items() if 'lp' in x]
li = lambda p, x: f'<li><a href="{p[4:]}">{e(x["name"])} IPO</a>' + (f'Listed {day(x["list"])} at {rs(x["lp"])}, issue price {rs(x["hi"])}' if 'lp' in x else f'{"SME" if x["sme"] else "Mainboard"}. Bidding {day(x["open"])} to {day(x["close"])}, {band(x)}') + '</li>'
old = [p for p in sorted(glob.glob('ipo/*-ipo.html')) if p not in made]
name = lambda p: html.unescape(re.search(r'<h1>(.*?)</h1>', open(p, encoding='utf-8').read()).group(1))
body = '<p class="lead">One page for each IPO: dates, price, minimum investment, subscription, financials and peers.</p><h2>Current and upcoming IPOs</h2><ul class="gl">' + ''.join(li(*q) for q in sorted(live, key=lambda q: q[1]['open'], reverse=True)) + '</ul><h2>Recently listed</h2><ul class="gl">' + ''.join(li(*q) for q in sorted(done, key=lambda q: q[1]['list'], reverse=True)) + '</ul>'
if old: body += '<h2>Earlier IPOs</h2><ul class="gl">' + ''.join(f'<li><a href="{p[4:]}">{e(name(p))}</a></li>' for p in old) + '</ul>'
open('ipo/index.html', 'w', encoding='utf-8').write(shell('ipo/', 'IPO list: dates, price and details | Parthu’s IPO Diary', 'All IPO pages', 'Indian IPO pages with dates, price band, minimum investment, subscription, financials and peer P/E.', body))
s = open('sitemap.xml', encoding='utf-8').read()
s = re.sub(r'<url><loc>[^<]*/ipo/[^<]*</loc>(<lastmod>[^<]*</lastmod>)?</url>\n?', '', s)
new = [(B + 'ipo/', max(x['checked'] for x in D))] + [(B + p, x['checked']) for p, x in made.items()] + [(B + p, None) for p in old]
s = s.replace('</urlset>', ''.join(f'<url><loc>{u}</loc>' + (f'<lastmod>{m}</lastmod>' if m else '') + '</url>\n' for u, m in new) + '</urlset>')
open('sitemap.xml', 'w', encoding='utf-8').write(s)
print(len(made), 'IPO pages,', len(old), 'kept from before')
