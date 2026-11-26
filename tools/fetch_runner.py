"""Fetch Parliament of Vanuatu Bills & Laws archive: list pages, detail pages, then document files.
State: state/items.json (from list pages), state/details.json (files per item). Log: progress.log.
Stop: touch state/fetch.stop"""
import os, re, json, time, html, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net

ROOT = net.ROOT
BASE = "https://parliament.gov.vu"
LOG = os.path.join(ROOT, "progress.log")
ST = os.path.join(ROOT, "state")


def log(m):
    with open(LOG, "a", encoding="utf8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "fetch " + m + "\n")


def stop():
    return os.path.exists(os.path.join(ST, "fetch.stop"))


def save(name, obj):
    p = os.path.join(ST, name)
    with open(p + ".tmp", "w", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(p + ".tmp", p)


ART = re.compile(r'<article data-act.*?</article>', re.S)


def parse_list(b):
    out = []
    for a in ART.findall(b.decode("utf8", "replace")):
        href = re.search(r'href="(/bills-laws/(?:acts|archive)/\d+)"', a)
        if not href:
            continue
        chips = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r'<span class="rounded-full[^"]*"[^>]*>(.*?)</span>', a, re.S)]
        title = re.search(r'<h2[^>]*>.*?<a [^>]*>(.*?)</a>', a, re.S)
        out.append({"href": href.group(1), "chips": chips,
                    "title": html.unescape(re.sub(r"\s+", " ", title.group(1))).strip() if title else ""})
    return out


def parse_detail(b):
    s = b.decode("utf8", "replace")
    files = []
    for m in re.finditer(r'<a[^>]+href="((?:https://parliament\.gov\.vu)?(?:/uploads/[^"]+|/bills-laws/[a-z]+/\d+/files?(?:/[a-z]+)?))"[^>]*>(.*?)</a>', s, re.S):
        files.append({"url": m.group(1) if m.group(1).startswith("http") else BASE + m.group(1),
                      "label": html.unescape(re.sub(r"<[^>]+>|\s+", " ", m.group(2))).strip()})
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", s)
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    i = t.find("Back to Bills"); j = t.find("Parliament Republic of Vanuatu A civic")
    return {"files": files, "text": t[i:j].strip() if i >= 0 else ""}


def main():
    log("start")
    items = {}
    p = os.path.join(ST, "items.json")
    if os.path.exists(p):
        items = {i["href"]: i for i in json.load(open(p, encoding="utf8"))}
    # 1. list pages (always refetch page 1 to learn the count; others from cache)
    first = net.fetch(BASE + "/bills-laws?tab=acts&page=1")
    last = max(int(x) for x in re.findall(rb'tab=acts&amp;page=(\d+)', first))
    log(f"list pages: {last}")
    urls = [BASE + f"/bills-laws?tab=acts&page={n}" for n in range(1, last + 1)]
    with ThreadPoolExecutor(net.MAX) as ex:
        for n, b in enumerate(ex.map(net.fetch, urls), 1):
            for it in parse_list(b or b""):
                it["page"] = n
                items.setdefault(it["href"], it)
    save("items.json", list(items.values()))
    log(f"list done: {len(items)} items")
    # 2. detail pages
    det = {}
    p = os.path.join(ST, "details.json")
    if os.path.exists(p):
        det = json.load(open(p, encoding="utf8"))
    import vu_build

    def wanted(it):
        if it["chips"] and it["chips"][0] == "Gazettes":
            return False
        if it["title"].lower().startswith("approval of the english text"):
            return True
        d = {"text": "Document type " + (it["chips"][0] if it["chips"] and not it["chips"][0].isdigit() else "Acts"), "files": []}
        return vu_build.classify(it["href"], it, d) is not None or (it["chips"] and it["chips"][0] == "Laws")
    todo = [h for h in items if h not in det and wanted(items[h])]
    todo.sort(key=lambda h: (0 if "/acts/" in h or (items[h]["chips"] and items[h]["chips"][0] in ("Acts", "Laws")) else 1, h))
    log(f"detail pages to fetch: {len(todo)} of {len(items)}")

    def one(h):
        if stop():
            return h, None
        b = net.fetch(BASE + h)
        d = parse_detail(b) if b else None
        if d and vu_build.classify(h, items[h], d):
            for f in d["files"]:
                if "french" not in f["label"].lower() and not f["url"].endswith("/fr"):
                    net.fetch(f["url"]); break
        return h, d
    with ThreadPoolExecutor(net.MAX) as ex:
        for k, (h, d) in enumerate(ex.map(one, todo), 1):
            if d is not None:
                det[h] = d
            if k % 100 == 0:
                save("details.json", det); log(f"details {k}/{len(todo)} (level {net.PACE.level})")
    save("details.json", det)
    log(f"details done: {len(det)}")
    if stop():
        log("stop file"); return
    # 3. files: Acts and Laws first, gazettes last
    def rank(h):
        txt = det[h]["text"]
        if "Gazettes" in txt[:400] or "Gazette" in items[h]["title"]:
            return 3
        if "/acts/" in h:
            return 0
        if "Consolidated" in txt or "Laws" in txt[:300]:
            return 1
        return 2
    import vu_build
    keep = {}
    for h in det:
        cl = vu_build.classify(h, items.get(h, {"chips": [], "title": ""}), det[h])
        if cl:
            keep[h] = {"act": 0, "law": 1, "sub": 2}[cl["kind"]]
    order = sorted(keep, key=lambda h: (keep[h], h))
    log(f"legal records to fetch: {len(keep)} of {len(det)}")
    files = [f["url"] for h in order for f in det[h]["files"] if "french" not in f["label"].lower() and not f["url"].endswith("/fr")]
    files = list(dict.fromkeys(files))
    log(f"files: {len(files)}")
    done = 0

    def get(u):
        if stop():
            return None
        return net.fetch(u)
    with ThreadPoolExecutor(net.MAX) as ex:
        for b in ex.map(get, files):
            done += 1
            if done % 100 == 0:
                log(f"files {done}/{len(files)} (level {net.PACE.level})")
    log("fetch DONE")


if __name__ == "__main__":
    try:
        main()
    except net.Refused as e:
        log(f"REFUSED: {e}; stopping")
    except Exception as e:
        import traceback
        log("CRASH " + traceback.format_exc()[-800:])
