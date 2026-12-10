"""Rebuild the generated parts of index.html.

Writes two blocks in place:
  <!-- chart:start --> ... <!-- chart:end -->    the Bitcoin chart with a pin per piece
  <!-- ld:start --> ... <!-- ld:end -->          the JSON-LD for the person and every piece

Run from the repo root:  python _tools/build.py
Data: _tools/btc-monthly.json (monthly candles) and _tools/pieces.json (the work).
"""
import datetime as dt
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BTC = json.loads((ROOT / "_tools/btc-monthly.json").read_text(encoding="utf-8"))
PIECES = json.loads((ROOT / "_tools/pieces.json").read_text(encoding="utf-8"))["pieces"]
EXACT = {"pot-bottom", "pot-robinhood", "inst-q4", "inst-q3", "wk-nov2"}
SITE = "https://ari-writing-library.netlify.app/"

# ---------- chart geometry ----------
W, H = 1200, 560
L, R, T, B = 18, 58, 40, 104
PW, PH = W - L - R, H - T - B
START = dt.date(2021, 8, 1)
END = dt.date(2027, 1, 1)
PMIN, PMAX = 15000, 140000
SNAPSHOT = dt.date.fromisoformat(BTC["fetched"])


def x_of(d):
    return L + (d - START).days / (END - START).days * PW


def y_of(p):
    return T + (math.log(PMAX) - math.log(p)) / (math.log(PMAX) - math.log(PMIN)) * PH


def month_start(m):
    y, mo = map(int, m.split("-"))
    return dt.date(y, mo, 1)


def next_month(d):
    return dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)


months = BTC["months"]
# close line: Aug 2021 open, then each close at the start of the next month (last close at the snapshot day)
pts = [(START, months[0]["o"])]
for m in months:
    end = next_month(month_start(m["m"]))
    pts.append((min(end, SNAPSHOT), m["c"]))


def price_at(d):
    for (d0, p0), (d1, p1) in zip(pts, pts[1:]):
        if d0 <= d <= d1:
            f = (d - d0).days / max((d1 - d0).days, 1)
            return math.exp(math.log(p0) + f * (math.log(p1) - math.log(p0)))
    return pts[-1][1]


def f1(v):
    return f"{v:.1f}"


out = []
a = out.append
a(f'<svg class="chart" viewBox="0 0 {W} {H}" role="group" aria-labelledby="chart-title chart-desc" xmlns="http://www.w3.org/2000/svg">')
a('<title id="chart-title">Bitcoin price since August 2021 with a pin for each piece of my writing</title>')
a('<desc id="chart-desc">Monthly Bitcoin closes and monthly ranges on a log scale, from August 2021 to December 2026. '
  f'Each pin marks the day a piece was published. {len(PIECES)} pins in total. Every pin links to its piece, '
  'and the same pieces are listed in text further down the page.</desc>')

# grid
for p in (20000, 30000, 50000, 70000, 100000):
    y = y_of(p)
    a(f'<line class="grid" x1="{L}" x2="{L + PW}" y1="{f1(y)}" y2="{f1(y)}"/>')
    a(f'<text class="axis" x="{L + PW + 10}" y="{f1(y + 4)}">${p // 1000}K</text>')
for yr in range(2022, 2027):
    x = x_of(dt.date(yr, 1, 1))
    a(f'<line class="grid yr" x1="{f1(x)}" x2="{f1(x)}" y1="{T}" y2="{T + PH}"/>')
    a(f'<text class="axis" x="{f1(x + 6)}" y="{T + PH - 8}">{yr}</text>')

# monthly ranges as wicks
a('<g class="wicks" aria-hidden="true">')
for m in months:
    s = month_start(m["m"])
    mid = s + dt.timedelta(days=14)
    x = x_of(min(mid, SNAPSHOT))
    a(f'<line x1="{f1(x)}" x2="{f1(x)}" y1="{f1(y_of(m["h"]))}" y2="{f1(y_of(m["l"]))}"/>')
a("</g>")

# close line
path = "M" + " L".join(f"{f1(x_of(d))},{f1(y_of(p))}" for d, p in pts)
a(f'<path class="price" d="{path}" pathLength="1" aria-hidden="true"/>')

# market notes
hi = max(months, key=lambda m: m["h"])
lo_2026 = min((m for m in months if m["m"].startswith("2026-0")), key=lambda m: m["l"])
for m, text, dy in ((hi, "Cycle high, Oct 2025", -10), (lo_2026, "Jul 2026 low", 20)):
    x = x_of(month_start(m["m"]) + dt.timedelta(days=14))
    y = y_of(m["h"] if dy < 0 else m["l"])
    a(f'<text class="note" x="{f1(x)}" y="{f1(y + dy)}" text-anchor="middle" aria-hidden="true">{text}</text>')
last = pts[-1]
a(f'<circle class="now" cx="{f1(x_of(last[0]))}" cy="{f1(y_of(last[1]))}" r="3.5" aria-hidden="true"/>')
a(f'<text class="note" x="{f1(x_of(last[0]) - 6)}" y="{f1(y_of(last[1]) + 22)}" text-anchor="end" aria-hidden="true">'
  f'${last[1] / 1000:.1f}K, {last[0].day} {last[0]:%b}</text>')

# career milestones under the axis
a('<g class="career">')
a(f'<line class="axisline" x1="{L}" x2="{L + PW}" y1="{T + PH}" y2="{T + PH}"/>')
miles = [
    (dt.date(2021, 8, 1), "Joins Pintu as Content Writer", 0),
    (dt.date(2023, 2, 1), "Content Writer Specialist", 0),
    (dt.date(2025, 3, 1), "Content Strategist", 0),
    (dt.date(2026, 2, 1), "Leads Pintu VIP analysis", 1),
    (dt.date(2026, 10, 1), "Signal series ships in the app", 2),
]
for d, text, row in miles:
    x = x_of(d)
    ty = T + PH + 26 + row * 22
    anchor = "end" if row == 2 else "start"
    tx = x + 7 if anchor == "start" else x + 6
    a(f'<line class="tick" x1="{f1(x)}" x2="{f1(x)}" y1="{T + PH}" y2="{ty - 4}"/>')
    a(f'<circle class="milestone" cx="{f1(x)}" cy="{T + PH}" r="3"/>')
    a(f'<text class="mile" x="{f1(tx)}" y="{ty}" text-anchor="{anchor}">{html.escape(text)}</text>')
a("</g>")

# pins
a('<g class="pins">')
for p in sorted(PIECES, key=lambda p: p["date"]):
    d = dt.date.fromisoformat(p["date"])
    x, y = x_of(d), y_of(price_at(d))
    r = 6.5 if p["kind"] == "report" else 5.5
    when = d.strftime("%d %b %Y") if p["id"] in EXACT else d.strftime("%b %Y")
    t = html.escape(p["title"])
    a(f'<a class="pin k-{p["kind"]}" href="{html.escape(p["url"])}" target="_blank" rel="noopener" '
      f'data-id="{p["id"]}" data-title="{t}" data-meta="{html.escape(p["format"])}, {when}">')
    a(f'<title>{t} ({html.escape(p["format"])}, {when})</title>')
    a(f'<circle cx="{f1(x)}" cy="{f1(y)}" r="{r}"/>')
    a("</a>")
    if p.get("label"):
        lx, ly = x, y - 22 if p["id"] != "mc-bottom" else y + 34
        a(f'<line class="leader" x1="{f1(x)}" x2="{f1(lx)}" y1="{f1(y + (-8 if ly < y else 8))}" y2="{f1(ly + (4 if ly < y else -12))}" aria-hidden="true"/>')
        anchor = "end" if x > L + PW * 0.85 else "middle"
        a(f'<text class="pinlabel" x="{f1(lx + (6 if anchor == "end" else 0))}" y="{f1(ly - 4 if ly < y else ly)}" text-anchor="{anchor}" aria-hidden="true">{html.escape(p["label"])}</text>')
a("</g>")
a("</svg>")
chart = "\n".join(out)

# ---------- JSON-LD ----------
person = {
    "@type": "Person",
    "@id": SITE + "#ari",
    "name": "Ari Budi Santosa",
    "jobTitle": "Content Strategist",
    "description": "Crypto content strategist at Pintu, an OJK-regulated crypto exchange in Indonesia. Writes market analysis, "
                   "VIP macro and on-chain reports, Pintu's quarterly institutional report and protocol deep dives, in English and Bahasa Indonesia.",
    "worksFor": {"@type": "Organization", "name": "Pintu (PT Pintu Kemana Saja)", "url": "https://pintu.co.id/"},
    "workLocation": {"@type": "Place", "name": "Jakarta, Indonesia"},
    "alumniOf": {"@type": "CollegeOrUniversity", "name": "Parahyangan Catholic University"},
    "knowsLanguage": ["en", "id"],
    "knowsAbout": ["Crypto market analysis", "On-chain analysis", "Macro and liquidity", "Stablecoins", "Real-world asset tokenization",
                   "DeFi", "Layer 1 and Layer 2 blockchains", "Technical analysis", "Editorial strategy", "Bilingual content (English, Bahasa Indonesia)"],
    "email": "mailto:aribudi.santosaa@gmail.com",
    "url": SITE,
    "sameAs": [
        "https://www.linkedin.com/in/ari-budi-santosa-58217b102/",
        "https://proofofthoughts.substack.com/",
        "https://pintu.co.id/en/academy/author/ari-budi-santosa",
        "https://pintu.co.id/academy/author/ari-budi-santosa",
    ],
}
items = []
for i, p in enumerate(sorted(PIECES, key=lambda p: p["date"], reverse=True), 1):
    pub = {"@type": "Organization", "name": "Proof of Thoughts" if p["kind"] == "pot" else "Pintu Academy"}
    items.append({
        "@type": "ListItem", "position": i,
        "item": {
            "@type": "Report" if p["kind"] == "report" else "Article",
            "headline": p["title"], "url": p["url"],
            "datePublished": p["date"] if p["id"] in EXACT else p["date"][:7],
            "genre": p["format"], "inLanguage": "en",
            "author": {"@id": SITE + "#ari"}, "publisher": pub,
        },
    })
ld = {
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "ProfilePage", "@id": SITE, "url": SITE, "name": "Ari Budi Santosa, Writing Portfolio",
         "dateModified": BTC["fetched"], "mainEntity": {"@id": SITE + "#ari"}},
        person,
        {"@type": "ItemList", "name": "Selected writing by Ari Budi Santosa", "numberOfItems": len(items), "itemListElement": items},
    ],
}
ld_block = '<script type="application/ld+json">\n' + json.dumps(ld, indent=1, ensure_ascii=False) + "\n</script>"

# ---------- write ----------
page = (ROOT / "index.html").read_text(encoding="utf-8")
for name, block in (("chart", chart), ("ld", ld_block)):
    page, n = re.subn(rf"(<!-- {name}:start -->).*?(<!-- {name}:end -->)", lambda m: m.group(1) + "\n" + block + "\n" + m.group(2), page, flags=re.S)
    assert n == 1, f"marker {name} not found"
(ROOT / "index.html").write_text(page, encoding="utf-8", newline="\n")
print(f"chart: {len(PIECES)} pins, {len(months)} months. json-ld: {len(items)} items.")
