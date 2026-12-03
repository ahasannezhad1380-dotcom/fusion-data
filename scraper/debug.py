import re, requests
H = {"User-Agent": "Mozilla/5.0 (compatible; FusionBot/1.0)"}
SITES = ["https://musicdel.ir", "https://rozmusic.com",
         "https://www.jenab-music.com", "https://nicmusic.net"]

for base in SITES:
    print("=" * 50, base)
    r = requests.get(f"{base}/wp-json/wp/v2/posts",
                     params={"per_page": 3}, headers=H, timeout=30)
    for p in r.json()[:2]:
        body = p["content"]["rendered"]
        print("POST:", p["link"])
        print(" content length:", len(body))
        print(" hrefs in content:",
              re.findall(r'href=["\']([^"\']+)', body)[:6])
        print(" audio tags:", re.findall(r'<(?:audio|source)[^>]+', body)[:2])
        print(" shortcodes:", re.findall(r'\[[a-z_]+[^\]]*\]', body)[:3])
        try:
            h = requests.get(p["link"], headers=H, timeout=30).text
            print(" page mp3:", list(dict.fromkeys(
                re.findall(r'https?://[^"\'\s<>]+\.mp3', h)))[:4])
            print(" page audio ext:", list(dict.fromkeys(
                re.findall(r'https?://[^"\'\s<>]+\.(?:m4a|ogg|wav|aac)', h)))[:3])
        except Exception as e:
            print(" page fetch failed:", e)
