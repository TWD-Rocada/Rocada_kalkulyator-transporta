#!/usr/bin/env python3
import concurrent.futures as cf, datetime as dt, json, re, ssl, sys, urllib.request, urllib.error

BASE = "https://rosstat.gov.ru/storage/mediabank/{n}_{d}.html"
PRICES = "prices.json"
REGION = {
    "Иваново": "Ивановская область", "Ижевск": "Удмуртская Республика", "Казань": "Республика Татарстан",
    "Калуга": "Калужская область", "Набережные Челны": "Республика Татарстан", "Нижний Новгород": "Нижегородская область",
    "Оренбург": "Оренбургская область", "Пенза": "Пензенская область", "Пермь": "Пермский край",
    "Рязань": "Рязанская область", "Самара": "Самарская область", "Саратов": "Саратовская область",
    "Стерлитамак": "Республика Башкортостан", "Тольятти": "Самарская область", "Тула": "Тульская область",
    "Ульяновск": "Ульяновская область", "Уфа": "Республика Башкортостан", "Чебоксары": "Чувашская Республика",
    "Ярославль": "Ярославская область", "Москва": "г. Москва",
}
MONTHS = {m: i + 1 for i, m in enumerate("января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split())}
UA = {"User-Agent": "Mozilla/5.0 (compatible; price-updater/1.0)"}


def get(url):
    for ctx in (None, ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                if r.status == 200:
                    return r.read().decode("utf-8", "ignore")
                return None
        except urllib.error.HTTPError:
            return None
        except Exception:
            continue
    return None


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def is_target(html):
    t = clean(html)
    return html and "нефтепродукт" in t.lower() and "Республика Татарстан" in t


def find_page(state):
    today = dt.date.today()
    days = [today - dt.timedelta(i) for i in range(0, 10)]
    days = [d for d in days if d.weekday() in (1, 2, 3)]
    last_n = state.get("src_n", 0)
    last_pub = state.get("src_pub", "")
    rng = range(last_n + 1, last_n + 40) if last_n else range(1, 400)
    cands = [(n, d) for d in days if d.isoformat() > last_pub for n in rng]

    def probe(c):
        n, d = c
        url = BASE.format(n=n, d=d.strftime("%d-%m-%Y"))
        h = get(url)
        return (n, d, url, h) if h and is_target(h) else None

    with cf.ThreadPoolExecutor(16) as ex:
        found = [r for r in ex.map(probe, cands) if r]
    return max(found, key=lambda r: r[1]) if found else None


def parse(html):
    rows = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S | re.I):
        cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)]
        if len(cells) < 4:
            continue
        nums = []
        for c in cells[1:]:
            try:
                nums.append(float(c.replace(",", ".")))
            except ValueError:
                nums.append(None)
        if nums[1] and nums[2]:
            rows.setdefault(cells[0], nums)
    return rows


def data_date(html):
    t = clean(html)
    m = re.search(r"дизельное топливо на (\d{1,2}) ([а-я]+) (20\d\d) года", t, re.I)
    if not m:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))


def main():
    with open(PRICES, encoding="utf-8") as f:
        state = json.load(f)
    hit = find_page(state)
    if not hit:
        print("Новая публикация Росстата не найдена; prices.json не изменён.")
        return 0
    n, pub, url, html = hit
    rows = parse(html)
    cities, miss = {}, []
    for city, reg in REGION.items():
        r = rows.get(reg)
        if not r:
            miss.append(reg)
            continue
        cities[city] = [r[1], r[2]]
    if miss:
        print("Не найдены регионы:", sorted(set(miss)))
        return 1
    dd = data_date(html)
    state.update({"date": dd.strftime("%d.%m.%Y") if dd else pub.strftime("%d.%m.%Y"), "cities": cities,
                  "src_url": url, "src_n": n, "src_pub": pub.isoformat()})
    with open(PRICES, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    print("Обновлено по", url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
