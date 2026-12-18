import re, base64, html, urllib.request, concurrent.futures as cf

PROTO = r"(?:vless|hysteria2|hy2|tuic)://"
PER_SOURCE = 700        # макс. конфигов с одной подписки
TOTAL_WHITE = 2000      # макс. конфигов в white
TOTAL_BLACK = 4000      # макс. конфигов в black
# источники, в URL которых есть эти фрагменты, идут в white, остальные в black
WHITE_MARKERS = ["White-Lists", "-wl-", "ru-sni"]

def fetch(u):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=40).read(20_000_000).decode("utf8", "ignore")
    except Exception as e:
        print("fail", u, e); return ""

def decode(t):
    if re.search(PROTO, t): return t
    s = re.sub(r"\s+", "", t)
    try:
        return base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf8", "ignore")
    except Exception:
        return t

def build(name, texts, total):
    # берём конфиги по кругу из каждого источника, чтобы один не забил остальные
    lists = []
    for t in texts:
        links = re.findall(PROTO + r"[^\s<>\"'|]+", html.unescape(decode(t)))
        lists.append(links[:PER_SOURCE])
    seen = {}
    i = 0
    while len(seen) < total and any(i < len(l) for l in lists):
        for l in lists:
            if i < len(l):
                seen.setdefault(l[i].split("#")[0], l[i])
        i += 1
    out = "\n".join(list(seen.values())[:total])
    open(f"{name}.txt", "w").write(out + "\n")
    open(f"{name}_base64.txt", "w").write(base64.b64encode(out.encode()).decode())
    print(name, len(seen))

urls = [l.strip() for l in open("urls.txt") if l.strip()]
with cf.ThreadPoolExecutor(8) as ex:
    texts = list(ex.map(fetch, urls))

white = [t for u, t in zip(urls, texts) if any(m in u for m in WHITE_MARKERS)]
black = [t for u, t in zip(urls, texts) if not any(m in u for m in WHITE_MARKERS)]
build("white", white, TOTAL_WHITE)
build("black", black, TOTAL_BLACK)
