#!/usr/bin/env python3
"""Builds one static page per spot from NOAA NDBC buoy 46224 + NWS forecast. Free public-domain data."""
import json, urllib.request, html, os, datetime, re
from zoneinfo import ZoneInfo

UA = {"User-Agent": "north-county-surf-pages (jjcreative@mail.grokbot.com)"}
H = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("SURF_OUT") or os.path.join(H, "..", "site")
BASE = os.environ.get("SURF_BASE_URL", "https://jj9900145-a11y.github.io/north-county-surf").rstrip("/")
os.makedirs(OUT, exist_ok=True)
PT = ZoneInfo("America/Los_Angeles")
FAVICON = f"{BASE}/favicon.svg"
OG_IMAGE = f"{BASE}/og.svg"

def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()

def buoy():
    rows = [l.split() for l in get("https://www.ndbc.noaa.gov/data/realtime2/46224.txt").splitlines() if not l.startswith("#")]
    hdr = "YY MM DD hh mm WDIR WSPD GST WVHT DPD APD MWD PRES ATMP WTMP DEWP VIS PTDY TIDE".split()
    for r in rows:
        d = dict(zip(hdr, r))
        if d.get("WVHT", "MM") != "MM":
            ft = float(d["WVHT"]) * 3.281
            wt = d.get("WTMP", "MM")
            return dict(
                time=f"{d['YY']}-{d['MM']}-{d['DD']} {d['hh']}:{d['mm']} UTC",
                wave=f"{ft:.1f} ft",
                period=f"{d['DPD']} s",
                dir=f"{d['MWD']}°",
                water=(f"{float(wt)*9/5+32:.0f}°F" if wt != "MM" else "n/a"),
            )
    raise SystemExit("no buoy wave reading")

def forecast(lat, lon):
    p = json.loads(get(f"https://api.weather.gov/points/{lat},{lon}"))
    f = json.loads(get(p["properties"]["forecast"]))["properties"]["periods"][:4]
    return [(x["name"], x["shortForecast"], f"{x['temperature']}°{x['temperatureUnit']}", x.get("windSpeed", "")) for x in f]

CSS = (
    "body{font:17px/1.6 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:1.2rem;color:#14213d}"
    "table{border-collapse:collapse;width:100%}"
    "td,th{border:1px solid #d0d6e2;padding:.35rem .5rem}"
    ".ad{display:none}"
    "footer{margin-top:2rem;font-size:.85rem;color:#5b667f}"
)

def page_url(filename):
    if filename in ("index.html", "", None):
        return BASE + "/"
    return f"{BASE}/{filename}"

def seo_head(title, description, filename):
    url = page_url(filename)
    esc_title = html.escape(title)
    esc_desc = html.escape(description)
    return (
        f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{esc_title}</title>"
        f"<meta name=\"description\" content=\"{esc_desc}\">"
        f"<link rel=\"canonical\" href=\"{url}\">"
        f"<link rel=\"icon\" href=\"{FAVICON}\" type=\"image/svg+xml\">"
        f"<meta property=\"og:type\" content=\"website\">"
        f"<meta property=\"og:title\" content=\"{esc_title}\">"
        f"<meta property=\"og:description\" content=\"{esc_desc}\">"
        f"<meta property=\"og:url\" content=\"{url}\">"
        f"<meta property=\"og:image\" content=\"{OG_IMAGE}\">"
        f"<meta name=\"twitter:card\" content=\"summary_large_image\">"
        f"<meta name=\"twitter:title\" content=\"{esc_title}\">"
        f"<meta name=\"twitter:description\" content=\"{esc_desc}\">"
        f"<meta name=\"twitter:image\" content=\"{OG_IMAGE}\">"
        f"<style>{CSS}</style></head>"
    )

def page(title, body, filename, description=None):
    desc = description or f"{title}: latest NOAA buoy reading and NWS forecast."
    return (
        seo_head(title, desc, filename)
        + "<body>"
        + "<nav><a href=\"index.html\">All spots</a> · <a href=\"privacy.html\">Privacy</a></nav>"
        + "<div class=\"ad\"><!-- AD SLOT: paste AdSense code here after approval --></div>"
        + f"<main>{body}</main>"
        + "<footer>Data: NOAA NDBC buoy 46224 and the National Weather Service (public domain). "
        + "Not a safety service: always check lifeguard flags and posted warnings. "
        + "Contact: jjcreative@mail.grokbot.com</footer></body></html>"
    )

def ensure_static_seo(path, title, description, filename):
    """Keep hand-maintained pages (privacy) but refresh canonical / OG / Twitter / favicon on each build."""
    if not os.path.exists(path):
        return
    text = open(path).read()
    # Replace the existing <head> opening through </style> or </head> start of body-safe section
    head = seo_head(title, description, filename)
    # If the file already has a head, swap from doctype/head through </head>
    new, n = re.subn(r"(?is)^.*?</head>", head, text, count=1)
    if n:
        open(path, "w").write(new)
    else:
        # unexpected shape; leave body alone
        pass

spots = json.load(open(os.path.join(H, "spots.json")))
b = buoy()
built = datetime.datetime.now(PT).strftime("%Y-%m-%d %H:%M PT")
links = []
written = ["index.html"]
for s in spots:
    fc = forecast(s["lat"], s["lon"])
    rows = "".join(
        f"<tr><td>{html.escape(n)}</td><td>{html.escape(t)}</td><td>{html.escape(tp)}</td><td>{html.escape(wd)}</td></tr>"
        for n, t, tp, wd in fc
    )
    body = (
        f"<h1>{html.escape(s['name'])} surf and weather</h1>"
        f"<p>Updated {built}.</p>"
        f"<h2>Latest buoy reading (46224, offshore)</h2>"
        f"<p>Waves <b>{b['wave']}</b> at <b>{b['period']}</b> from <b>{b['dir']}</b>; water <b>{b['water']}</b>. "
        f"Reading time: {b['time']}.</p>"
        f"<h2>Forecast (NWS)</h2>"
        f"<table><tr><th>Period</th><th>Forecast</th><th>Temp</th><th>Wind</th></tr>{rows}</table>"
        f"<h2>Spot guide</h2><p>{html.escape(s['guide'])}</p>"
    )
    slug_file = s["slug"] + ".html"
    open(os.path.join(OUT, slug_file), "w").write(
        page(s["name"] + " surf report", body, slug_file)
    )
    links.append(f"<li><a href=\"{slug_file}\">{html.escape(s['name'])}</a></li>")
    written.append(slug_file)

open(os.path.join(OUT, "index.html"), "w").write(
    page(
        "North County surf and weather by spot",
        f"<h1>North County surf and weather</h1><p>Updated {built}.</p><ul>{''.join(links)}</ul>",
        "index.html",
    )
)

# privacy.html is hand-maintained (contact email only; no mailing address). Do not overwrite the body.
privacy_path = os.path.join(OUT, "privacy.html")
if os.path.exists(privacy_path):
    ensure_static_seo(
        privacy_path,
        "Privacy policy",
        "Privacy policy for the North County surf and weather pages.",
        "privacy.html",
    )
    written.append("privacy.html")

# sitemap (and a matching robots.txt) so the listing does not 404
locs = [f"  <url><loc>{page_url(name)}</loc></url>" for name in written]
open(os.path.join(OUT, "sitemap.xml"), "w").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "\n".join(locs)
    + "\n</urlset>\n"
)
open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
print("built", len(spots), "spot pages;", built, ";", b)
