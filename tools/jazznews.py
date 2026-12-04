"""
Jazz headlines for the kitchen ticker -> jazz.json (rebuilt every night by GitHub Actions).

Keeps only recent items, drops gig listings / far-future announcements and items that are
not about jazz. Everything it saw is written to tools/jazznews-log.json with the reason it
was kept or dropped, so the filters can be checked.
"""
import datetime as dt, email.utils, html, json, os, re, urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    {"name": "JazzTimes",        "url": "https://jazztimes.com/feed/",                 "trusted": True},
    {"name": "Guardian Jazz",    "url": "https://www.theguardian.com/music/jazz/rss",  "trusted": False},
    {"name": "London Jazz News", "url": "https://londonjazznews.com/feed/",            "trusted": False},
]
MAX_AGE_DAYS = 5
PER_FEED = 3
TOTAL = 6
# words that make an item about jazz (needed for feeds not dedicated only to jazz)
JAZZ_WORDS = r"jazz|bebop|be-bop|hard bop|big band|saxophon|trumpet|trombon|pianist|bassist|drummer|quartet|quintet|trio|ECM|Blue Note|Impulse|Coltrane|Davis|Monk|Mingus|Ellington|improvis"
# gig listings, tickets, previews of future events, prizes/fundraising noise
DROP_WORDS = r"\b(tickets?|on sale|announce[sd]?|line-?up|tour dates|festival programme|preview|this week|what'?s on|gig guide|listings?|competition|win |giveaway|podcast|playlist|sponsored|advert)\b|\b20(2[7-9])\b"
UA = "kitchen-tv-page/1.0 (personal page; https://github.com/KidsOnApp/kitchen)"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def text(el, tag):
    x = el.find(tag)
    return html.unescape(re.sub(r"<[^>]+>", " ", x.text or "")).strip() if x is not None and x.text else ""


now = dt.datetime.now(dt.timezone.utc)
log, keep = [], []
for f in FEEDS:
    try:
        req = urllib.request.Request(f["url"], headers={"User-Agent": UA})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    except Exception as e:
        log.append({"feed": f["name"], "error": repr(e)[:200]})
        continue
    kept = 0
    for it in root.iter("item"):
        title = re.sub(r"\s+", " ", text(it, "title"))
        body = text(it, "description")[:600]
        cats = " ".join(c.text or "" for c in it.findall("category"))
        try:
            when = email.utils.parsedate_to_datetime(text(it, "pubDate"))
        except Exception:
            when = None
        age = (now - when).total_seconds() / 86400 if when else 99
        reason = None
        if age > MAX_AGE_DAYS:
            reason = f"old ({age:.0f} days)"
        elif re.search(DROP_WORDS, title, re.I):
            reason = "listing/announcement"
        elif not f["trusted"] and not re.search(JAZZ_WORDS, f"{title} {cats} {body}", re.I):
            reason = "not jazz"
        elif kept >= PER_FEED:
            reason = "feed quota"
        log.append({"feed": f["name"], "title": title, "date": when.isoformat() if when else None, "dropped": reason})
        if reason:
            continue
        kept += 1
        keep.append({"src": f["name"], "title": title, "date": when.isoformat() if when else None})

keep.sort(key=lambda x: x["date"] or "", reverse=True)
json.dump({"updated": now.isoformat(timespec="seconds"), "items": keep[:TOTAL]},
          open(os.path.join(ROOT, "jazz.json"), "w"), ensure_ascii=False, indent=1)
json.dump(log, open(os.path.join(HERE, "jazznews-log.json"), "w"), ensure_ascii=False, indent=1)
print(f"kept {len(keep[:TOTAL])}")
