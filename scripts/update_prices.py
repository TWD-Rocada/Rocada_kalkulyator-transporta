import ssl, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (compatible; price-updater/1.0)"}
CTX = ssl._create_unverified_context()
HOSTS = [
    "https://rosstat.gov.ru",
    "http://ssl.rosstat.gov.ru",
    "https://ssl.rosstat.gov.ru",
    "http://rosstat.gov.ru",
]


def fetch(url, timeout=8):
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, r.read(3000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return type(e).__name__ + ": " + str(e)[:80], ""


known = "/storage/mediabank/22_18-02-2026.html"
good = None
for h in HOSTS:
    t = time.time()
    st, body = fetch(h + known)
    print("TEST", h, "->", st, "%.1fs" % (time.time() - t))
    sys.stdout.flush()
    if st == 200 and good is None:
        good = h
print("WORKING HOST:", good)
sys.stdout.flush()

if good:
    dates = ["09-12-2026", "16-12-2026"]
    jobs = [(n, d) for d in dates for n in range(120, 300)]

    def one(j):
        n, d = j
        url = "%s/storage/mediabank/%d_%s.html" % (good, n, d)
        st, body = fetch(url, 6)
        return url, st, body

    with ThreadPoolExecutor(30) as ex:
        res = list(ex.map(one, jobs))
    hits = [r for r in res if r[1] == 200]
    codes = {}
    for r in res:
        codes[str(r[1])] = codes.get(str(r[1]), 0) + 1
    print("STATUS COUNTS:", codes)
    for url, st, body in hits:
        print("FOUND", url)
        print("   ", body[:200].replace("\n", " "))
