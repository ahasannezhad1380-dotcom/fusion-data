import json, re, html, hashlib, os, requests
from datetime import datetime, timezone

SOURCES = [
    ("musicdel", "https://musicdel.ir"),
    ("rozmusic", "https://rozmusic.com"),
    ("pop-music", "https://pop-music.ir"),
    ("musics-fa", "https://musics-fa.com"),
    ("upmusics", "https://upmusics.com"),
    ("sevilmusics", "https://sevilmusics.com"),
    ("jenab", "https://www.jenab-music.com"),
    ("nicmusic", "https://nicmusic.net"),
]
H = {"User-Agent": "Mozilla/5.0 (compatible; FusionBot/1.0)"}
JUNK = re.compile(r"دانلود\s*(آهنگ|اهنگ|موزیک)?\s*(جدید)?|با کیفیت\s*\d+|\[.*?\]", re.I)

def norm(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    s = s.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", s).strip()

def split_title(raw):
    t = norm(JUNK.sub("", norm(raw))).strip(" -–|")
    if " از " in t:
        title, artist = t.rsplit(" از ", 1)
    elif " - " in t:
        artist, title = t.split(" - ", 1)
    else:
        title, artist = t, "نامشخص"
    return title.strip(), artist.strip()

def scan(name, base):
    out = []
    total_posts = 0
    for page in range(1, 6):
        r = requests.get(f"{base}/wp-json/wp/v2/posts",
                         params={"per_page": 50, "page": page, "_embed": 1},
                         headers=H, timeout=30)
        if r.status_code != 200:
            print(f"  {name} page {page}: HTTP {r.status_code} | {r.text[:80]!r}")
            break
        posts = r.json()
        if not posts:
            break
        total_posts += len(posts)
        for p in posts:
            body = p.get("content", {}).get("rendered", "")
            links = list(dict.fromkeys(
                re.findall(r'href=["\']([^"\']+\.mp3[^"\']*)', body)))
            if not links:
                continue
            links.sort(key=lambda u: "320" not in u)
            title, artist = split_title(p["title"]["rendered"])
            emb = p.get("_embedded", {})
            media = emb.get("wp:featuredmedia", [{}])[0]
            terms = [t["name"] for g in emb.get("wp:term", [])[:1] for t in g]
            out.append({
                "id": hashlib.md5(p["link"].encode()).hexdigest()[:12],
                "title": title, "artist": artist,
                "genres": [norm(t) for t in terms],
                "cover": media.get("source_url"),
                "audio": links, "page": p["link"],
                "source": name, "date": p.get("date"),
            })
    print(f"  {name}: posts={total_posts}, with_mp3={len(out)}")
    return out

tracks, seen = [], set()
for name, base in SOURCES:
    try:
        items = scan(name, base)
        print(f"{name}: {len(items)} tracks")
    except Exception as e:
        print(f"{name}: FAILED {e}")
        continue
    for t in items:
        key = (t["artist"], t["title"])
        if key not in seen:
            seen.add(key)
            tracks.append(t)

tracks.sort(key=lambda t: t["date"] or "", reverse=True)
os.makedirs("site", exist_ok=True)
with open("site/catalog.json", "w", encoding="utf-8") as f:
    json.dump({"updated": datetime.now(timezone.utc).isoformat(),
               "count": len(tracks), "tracks": tracks}, f, ensure_ascii=False)
open("site/index.html", "w").write("Fusion data")
print("TOTAL", len(tracks))
