import re, base64, html, urllib.request, concurrent.futures as cf

PROTO = r"(?:vless|hysteria2|hy2|tuic)://"
PER_SOURCE = 1500   # макс. конфигов с одной подписки
TOTAL = 3000        # макс. конфигов в итоговом файле

def fetch(u):
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=40).read(30_000_000).decode("utf8", "ignore")
    except Exception as e:
        print("fail", u, e); return ""

def decode(t):
    if re.search(PROTO, t): return t
    s = re.sub(r"\s+", "", t)
    try:
        return base64.b64decode(s + "=" * (-len(s) % 4)).decode("utf8", "ignore")
    except Exception:
        return t

def build(name):
    urls = [l.strip() for l in open(f"urls_{name}.txt") if l.strip()]
    with cf.ThreadPoolExecutor(6) as ex:
        texts = list(ex.map(fetch, urls))
    lists = []
    for u, t in zip(urls, texts):
        links = re.findall(PROTO + r"[^\s<>\"'|]+", html.unescape(decode(t)))
        print(name, len(links), u.split("/", 3)[-1][:70])
        lists.append(links[:PER_SOURCE])
    seen, i = {}, 0
    # по кругу из каждого источника, чтобы один большой не вытеснил остальные
    while len(seen) < TOTAL and any(i < len(l) for l in lists):
        for l in lists:
            if i < len(l):
                seen.setdefault(l[i].split("#")[0], l[i])
        i += 1
    out = "\n".join(list(seen.values())[:TOTAL])
    open(f"{name}.txt", "w").write(out + "\n")
    open(f"{name}_base64.txt", "w").write(base64.b64encode(out.encode()).decode())
    print("==", name, len(seen))

build("white")
build("black")

