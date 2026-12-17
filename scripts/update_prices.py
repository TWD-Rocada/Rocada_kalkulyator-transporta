import ssl, sys, time, urllib.request, urllib.error

UA = {"User-Agent": "Mozilla/5.0 (compatible; price-updater/1.0)"}
URLS = [
    "https://ipinfo.io/json",
    "https://rosstat.gov.ru/",
    "https://rosstat.gov.ru/statistics/price",
    "https://rosstat.gov.ru/storage/mediabank/",
    "https://www.gks.ru/",
]


def probe(url):
    t = time.time()
    ctx = ssl.create_default_context()
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=12, context=ctx) as r:
            body = r.read(400).decode("utf-8", "ignore").replace("\n", " ")
            print("OK", r.status, url, "%.1fs" % (time.time() - t))
            print("   ", body[:200])
    except urllib.error.HTTPError as e:
        print("HTTP-ERROR", e.code, url, "%.1fs" % (time.time() - t))
    except Exception as e:
        print("FAIL", type(e).__name__, str(e)[:120], url, "%.1fs" % (time.time() - t))
    sys.stdout.flush()


for u in URLS:
    probe(u)
