"""Build Vanuatu law commits from the Parliament archive cache and append them to vanuatu-law main.

python -I tools/vu_build.py <repo>            append every ready version not yet on main
python -I tools/vu_build.py <repo> --dry      list what would be committed / held, write nothing

Text: the PDF's own text layer (publisher-supplied; many are the Parliament's ABBYY FineReader
text of its scans). No OCR is run here. A PDF without a text layer is held.
Dates: only dates the record states (detail-page "Document date", or a commencement / in-force /
assent / edition-commenced date printed in the text). Never the retrieval day. Undated = held.
"""
import os, re, sys, json, time, hashlib, subprocess, unicodedata, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net

ROOT = net.ROOT
ST = os.path.join(ROOT, "state")
TXT = os.path.join(ROOT, "text")
BASE = "https://parliament.gov.vu"
NOWIN = 0x08000000
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                         "september", "october", "november", "december"], 1)}
MON_RE = "(January|February|March|April|May|June|July|August|September|October|November|December)"
DATE_RE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?" + MON_RE + r",?\s+(\d{4})", re.I)
TODAY = datetime.date.today().isoformat()


# ---------------------------------------------------------------- metadata
def load():
    items = {i["href"]: i for i in json.load(open(os.path.join(ST, "items.json"), encoding="utf8"))}
    p = os.path.join(ST, "details.json")
    det = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
    import fetch_runner
    for h in items:
        if h not in det:
            b = net.cached(BASE + h)
            if b:
                det[h] = fetch_runner.parse_detail(b)
    return items, det


def field(text, name):
    m = re.search(re.escape(name) + r" (.*?)(?= (?:Document type|Reference|Document date|Year|Language|Keywords|Session|Cap|Chapter|Status) |$)", text)
    return m.group(1).strip() if m else ""


def mdate(s):
    m = DATE_RE.search(s or "")
    if not m:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def slug(s, n=80):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"^(bill for the|bill for an?|bill for|the)\s+", "", s)
    s = re.sub(r"\b(act|no\.?|of)\b\s*$", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:n].rstrip("-") or "untitled"


def classify(href, it, d):
    """-> dict(kind, year, number, cap, title, date, edition) or None (not a legal record we take)."""
    t = d["text"]
    dtype = field(t, "Document type") or (it["chips"][0] if it["chips"] and not it["chips"][0].isdigit() else "")
    if "/acts/" in href:
        dtype = "Acts"
    ref = field(t, "Reference")
    title = re.sub(r"\s+", " ", it["title"]).strip()
    date = mdate(field(t, "Document date"))
    year = field(t, "Year") or (it["chips"][0] if it["chips"] and it["chips"][0].isdigit() else "")
    if not year and date:
        year = date[:4]
    num = None
    m = re.search(r"(?:No\.?|Number)\s*(\d+)", ref + " " + " ".join(it["chips"]), re.I) or re.fullmatch(r"\s*(\d+)\s*", ref or "")
    if m:
        num = int(m.group(1))
    m = re.search(r"\bCap(?:\.|ter)?\s*(\d+[A-Z]?)\b", title + " " + ref, re.I)
    cap = m.group(1) if m else None
    ed = re.search(r"(Consolidated Edition|Édition consolidée) (\d{4})", t)
    low = title.lower()
    if dtype == "Gazettes":
        return None
    if re.search(r"appoint|removal|instrument of|declaration|candidature|polling|pardon|commutation|discontinuance|registration of|extension of|acting|winning|results|qualified|suspension|withdrawal|terms and conditions|acquisition of land|approval of the|approbation|^arr.t|^d.cret|^loi |^r.glement|^table|presentation|pr.sentation|public holiday|state of emergency", low):
        return None
    lang = field(t, "Language")
    if lang and not lang.lower().startswith("english"):
        return None
    if re.search(r"[éèàçôâ]", title) or re.match(r"(?i)(loi|le |la |les |contr.le|p.ches|mariage|notaires|tapage|sylviculture|production et|auxiliaires|coll.ge)", title):
        return None
    if dtype in ("Acts", "Amendment Acts"):
        kind = "act"
    elif dtype == "Laws":
        kind = "law" if cap else None
    elif dtype in ("Regulations", "Orders", "Statutory Orders"):
        kind = "sub"
    else:
        kind = None
    if not kind:
        return None
    return dict(kind=kind, dtype=dtype, year=year, number=num, cap=cap, title=title, date=date, ref=ref,
                edition=ed.group(2) if ed else None, lang=field(t, "Language"))


# ---------------------------------------------------------------- text
def pdf_text(url):
    b = net.cached(url)
    if not b or not b.startswith(b"%PDF"):
        return None, None
    os.makedirs(TXT, exist_ok=True)
    h = hashlib.sha256(url.encode()).hexdigest()
    p = os.path.join(TXT, h + ".json")
    if os.path.exists(p):
        j = json.load(open(p, encoding="utf8"))
        return j["text"], j["producer"]
    import pymupdf
    try:
        doc = pymupdf.open(stream=b, filetype="pdf")
        pages = [pg.get_text() for pg in doc]
        prod = (doc.metadata.get("producer") or "") + " / " + (doc.metadata.get("creator") or "")
    except Exception:
        pages, prod = [], ""
    text = "\n\f\n".join(pages)
    json.dump({"text": text, "producer": prod}, open(p, "w", encoding="utf8"), ensure_ascii=False)
    return text, prod


def has_layer(text):
    return text is not None and len(re.findall(r"[A-Za-z]{3,}", text)) >= 40


def clean(text):
    pages = text.replace("\r", "").split("\f")
    from collections import Counter
    cnt = Counter()
    for pg in pages:
        cnt.update(set(l.strip() for l in pg.split("\n")[:8] + pg.split("\n")[-6:] if 0 < len(l.strip()) < 90))
    running = {l for l, n in cnt.items() if len(pages) >= 3 and n >= max(3, len(pages) // 2) and not SEC.match(l)}
    lines = []
    for ln in text.replace("\r", "").split("\n"):
        if ln.strip() in running:
            continue
        s = ln.rstrip()
        if s.strip() == "\f" or re.fullmatch(r"\s*(\d{1,4}|Page \d+( of \d+)?)\s*", s):
            continue
        lines.append(s.replace("\f", ""))
    out = "\n".join(lines)
    out = re.sub(r"[ \t]+", " ", out)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


SEC = re.compile(r"^\s*(\d{1,3}[A-Z]{0,2})\s*[.)](?:\s+(\S.*))?\s*$")


def split_sections(text):
    """[(name, body)] cut at numbered sections 1, 2, 3 ... in order; the arrangement table is skipped
    by starting from the last run that reaches the most sections. Falls back to one file."""
    lines = text.split("\n")
    best = []
    for start in range(len(lines)):
        m = SEC.match(lines[start])
        if not m or m.group(1) != "1":
            continue
        cuts = [(start, "1")]; want = 2
        for i in range(start + 1, len(lines)):
            m2 = SEC.match(lines[i])
            if not m2:
                continue
            n = m2.group(1)
            base = int(re.match(r"\d+", n).group())
            prev = int(re.match(r"\d+", cuts[-1][1]).group())
            if base == want or (base == prev and n != cuts[-1][1] and re.search(r"[A-Z]$", n)):
                # heading-only lines in a contents table are short and dense; real sections carry text after
                cuts.append((i, n))
                if base == want:
                    want += 1
        if len(cuts) >= len(best):
            best = cuts
    if len(best) < 3:
        return [("text", text)]
    # if the best run looks like a table of contents (sections only a line apart) keep the later run
    out = []
    head = "\n".join(lines[:best[0][0]]).strip()
    if head:
        out.append(("preamble", head))
    for k, (i, n) in enumerate(best):
        j = best[k + 1][0] if k + 1 < len(best) else len(lines)
        out.append((n, "\n".join(lines[i:j]).strip()))
    return out


def sec_file(n):
    if n in ("text", "preamble"):
        return n + ".md"
    m = re.match(r"(\d+)(.*)", n)
    return f"s-{int(m.group(1)):03d}{m.group(2).lower()}.md"


# ---------------------------------------------------------------- dates
def text_date(text, kind, strong=True):
    """A day the text itself states for the version taking effect, else None."""
    head = text[:6000]; tail = text[-4000:]
    pats = [r"commenced\s+on\s+(?:the\s+)?([^\n.;]{6,40})",
            r"(?:Commencement|In force|Date of commencement)\s*[:\-]\s*([^\n]{6,40})",
            r"come\s+into\s+force\s+on\s+(?:the\s+)?([^\n.;]{6,40})",
            r"(?:Assent|Date of assent|Assented)\s*[:\-]?\s*([^\n]{6,40})",
            r"Gazette(?:d)?\s+(?:on|dated)\s+([^\n]{6,40})"]
    for p in (pats[:3] if strong else pats[3:]):
        for blob in (head, tail, text):
            m = re.search(p, blob, re.I)
            if m:
                d = mdate(m.group(1))
                if d and "1979-01-01" <= d <= TODAY:
                    return d, re.sub(r"\s+", " ", m.group(0)).strip()[:120]
    return None, None


# ---------------------------------------------------------------- versions
def lawname(s):
    s = re.sub(r"(?i)\bAct\s+No\.?\s*\d+\s+of\s+\d{4}|\[?\bCap(?:ter)?\.?\s*\d+[A-Z]?\]?|\bConsolidation Edition \d{4}", " ", s)
    s = re.sub(r"(?i)\b(the|act|acts)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def approvals(items, det):
    """(law name, edition year) -> (day, order ref): the Minister's order approving that consolidation
    edition; the record says its appointed day is the day the order is made (its Document date)."""
    out = {}
    for h, it in items.items():
        m = re.match(r"(?i)Approval of the English Text of the (.+?) Consolidation Edition (\d{4})", it["title"])
        if not m or h not in det:
            continue
        t = det[h]["text"]
        day = mdate(field(t, "Document date"))
        if day and re.search(r"(?i)appointed day[^.]{0,120}day on which the Order is made", t):
            out[(lawname(m.group(1)), m.group(2))] = (day, field(t, "Reference") or it["title"])
    return out


def versions():
    items, det = load()
    vs, held = [], []
    appr = approvals(items, det)
    for href, d in det.items():
        it = items.get(href, {"chips": [], "title": ""})
        c = classify(href, it, d)
        if not c:
            continue
        files = d["files"]
        en = [f for f in files if "french" not in f["label"].lower() and not f["url"].endswith("/fr")]
        if not en:
            held.append((href, c["title"], "no English file")); continue
        url = en[0]["url"]
        text, prod = pdf_text(url)
        if text is None:
            held.append((href, c["title"], "file not fetched yet")); continue
        if not has_layer(text):
            held.append((href, c["title"], "no text layer (scan without text; no OCR)")); continue
        m = re.search(r"Consolidated Edition (\d{4})", text[:800])
        if c["kind"] == "act" and m:
            c["kind"], c["edition"] = "law", m.group(1)
        if c["kind"] == "law":
            m2 = re.search(r"(?i)order\s+commenced\s+on\s+(?:the\s+)?([^\n.;]{6,40})", text[:3000])
            a = appr.get((lawname(c["title"]), c["edition"]))
            head = text[:3000]
            i = head.find("CHAPTER"); j = re.search(r"ARRANGEMENT|\bAn Act\b|\bTo provide\b", head[i + 1:]) if i >= 0 else None
            block = head[i:i + 1 + j.start()] if j else ""
            made_by = list(dict.fromkeys(re.sub(r"\s+", " ", x) for x in re.findall(r"\b(?:Act|J\.?\s?R\.?|Joint Regulation|Ordinance|Regulation|Order)\s+(?:No\.?\s*)?\d+\s+of\s+\d{4}", block)))
            mc = re.search(r"Commencement:\s*([^\n]{6,40})", head)
            ok1 = len(made_by) == 1 and mc and mdate(mc.group(1)) and 0 <= int(mdate(mc.group(1))[:4]) - int(made_by[0][-4:]) <= 3
            if ok1:
                date = mdate(mc.group(1))
                basis = f"Commencement: {mc.group(1).strip()}, as printed in the Consolidated Edition {c['edition']}, which lists no amending law ({made_by[0]} only)"
                c.update(href=href, url=url, text=text, producer=prod, in_force=date, basis=basis, made_by=made_by[0], original=True)
            elif m2 and mdate(m2.group(1)):
                date, basis = mdate(m2.group(1)), f"Consolidated Edition {c['edition']}: " + re.sub(r"\s+", " ", m2.group(0))
            elif a:
                date, basis = a[0], f"Consolidated Edition {c['edition']} approved by {a[1]}, made {a[0]}; its appointed day is the day the order is made"
            else:
                held.append((href, c["title"], f"consolidated edition {c['edition']}, amended ({len(made_by)} laws listed): no day for the consolidated text")); continue
            if not c.get("original"):
                c.update(href=href, url=url, text=text, producer=prod, in_force=date, basis=basis)
            if c["cap"]:
                c["path"] = f"laws/cap-{c['cap'].lower()}-{slug(lawname(c['title']))}"
            else:
                mm = re.search(r"No\.?\s*(\d+)\s+of\s+(\d{4})", c["title"])
                c["path"] = f"laws/act-{mm.group(2)}-{int(mm.group(1)):03d}-{slug(lawname(c['title']))}" if mm else f"laws/{slug(lawname(c['title']))}"
            vs.append(c); continue
        date, basis = text_date(text, c["kind"])
        if not date and c["date"]:
            date, basis = c["date"], "Document date on the Parliament record"
        if not date:
            date, basis = text_date(text, c["kind"], strong=False)
        if not date:
            held.append((href, c["title"], "no in-force day stated")); continue
        c.update(href=href, url=url, text=text, producer=prod, in_force=date, basis=basis)
        if c["kind"] == "act":
            yr = c["year"] or date[:4]
            c["path"] = f"acts/{yr}/{(str(c['number']).zfill(3) + '-') if c['number'] else ''}{slug(c['title'])}"
        elif c["kind"] == "law":
            c["path"] = f"laws/cap-{c['cap'].lower()}-{slug(re.sub(r'\[?Cap[^]]*\]?', '', c['title'], flags=re.I))}"
        else:
            yr = c["year"] or date[:4]
            c["path"] = f"subsidiary/{yr}/{(str(c['number']).zfill(3) + '-') if c['number'] else ''}{slug(c['title'])}"
        vs.append(c)
    owner = {}
    for c in sorted(vs, key=lambda c: c["href"]):
        if c["kind"] != "law" and owner.setdefault(c["path"], c["href"]) != c["href"]:
            c["path"] += "-" + c["href"].rsplit("/", 1)[1]
    return vs, held


# ---------------------------------------------------------------- git
def git(repo, *a, inp=None):
    r = subprocess.run(["git", "-C", repo, *a], input=inp, capture_output=True, creationflags=NOWIN)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf8", "replace")[-600:])
    return r.stdout.decode("utf8", "replace")


def stamp(day):
    """noon Pacific/Efate (+1100); pre-1970 days are stamped 1970-01-01 (GitHub rejects older dates)."""
    d = datetime.date.fromisoformat(day)
    if d < datetime.date(1970, 1, 2):
        d = datetime.date(1970, 1, 1)
    ts = int(datetime.datetime(d.year, d.month, d.day, 12, tzinfo=datetime.timezone(datetime.timedelta(hours=11))).timestamp())
    return f"{ts} +1100"


def data(b):
    b = b.encode("utf8") if isinstance(b, str) else b
    return b"data %d\n" % len(b) + b + b"\n"


def message(v, nfiles):
    kindname = {"act": "Act", "law": "Consolidated", "sub": "Subsidiary"}[v["kind"]]
    if v.get("original"):
        what = f"as made ({v['made_by']}, never amended; text of the Consolidated Edition {v['edition']})"
    elif v["kind"] == "law":
        what = f"Consolidated Edition {v['edition']}"
    else:
        what = "as made" if v["kind"] == "sub" else "as enacted"
    subj = f"{v['title']}: {what}, {v['in_force']}"
    body = [subj, "",
            f"{v['title']} ({v['dtype']}{', ' + v['ref'] if v['ref'] else ''}), text as published by the Parliament of the",
            f"Republic of Vanuatu in its Bills & Laws archive. Dated by: {v['basis']}.",
            f"Text layer: the publisher's own ({v['producer'].strip(' /') or 'unnamed producer'}); no OCR run by us.", "",
            "Kind: " + ("publisher" if v["kind"] == "law" and not v.get("original") else "act"),
            f"In-force: {v['in_force']}",
            f"In-force-basis: {v['basis']}",
            f"Act: {v['title']}",
            f"Provisions: {nfiles}",
            f"Source: {BASE}{v['href']}",
            f"File: {v['url']}"]
    if v["in_force"] < "1970-01-02":
        body[0] = subj + f" (stamped 1970-01-01; in force {v['in_force']})"
    return "\n".join(body) + "\n"


def author(v):
    if v.get("original"):
        return f"{v['title']} ({v['made_by']})", "act@vanuatu-law.lexifina.com"
    if v["kind"] == "law":
        return "Parliament of the Republic of Vanuatu", "publisher@vanuatu-law.lexifina.com"
    return v["title"], "act@vanuatu-law.lexifina.com"


def main():
    repo = sys.argv[1]; dry = "--dry" in sys.argv
    vs, held = versions()
    shipped_p = os.environ.get("VU_SHIPPED") or os.path.join(ST, "shipped.json")
    shipped = json.load(open(shipped_p)) if os.path.exists(shipped_p) else {}
    json.dump([list(h) for h in held], open(os.path.join(ST, "held.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    new = [v for v in vs if v["href"] not in shipped]
    # a law path already shipped with a later day must not get an earlier version appended after it
    last_day = {}
    for h, s in shipped.items():
        last_day[s["path"]] = max(last_day.get(s["path"], ""), s["in_force"])
    ok = []
    for v in sorted(new, key=lambda v: (v["in_force"], v["path"])):
        if v["in_force"] < last_day.get(v["path"], ""):
            held.append((v["href"], v["title"], "earlier than a version already on main")); continue
        ok.append(v)
    if dry:
        from collections import Counter
        print(len(vs), "versions;", len(ok), "new;", len(held), "held", Counter(h[2] for h in held))
        for v in ok[:40]:
            print(v["in_force"], v["path"], "|", v["basis"])
        return
    if not ok:
        print("nothing new"); return
    tip = git(repo, "rev-parse", "main").strip()
    stream = []
    paths_seen = {}
    for k, v in enumerate(ok):
        secs = split_sections(clean(v["text"]))
        files = {}
        for n, body in secs:
            files[f"{v['path']}/{sec_file(n)}"] = body + "\n"
        prev = paths_seen.get(v["path"])
        if prev is None:
            cand = [s for s in shipped.values() if s["path"] == v["path"]]
            prev = max(cand, key=lambda s: s["in_force"])["files"] if cand else []
        a, e = author(v); ts = stamp(v["in_force"])
        stream.append(b"commit refs/heads/main\n")
        stream.append(b"mark :%d\n" % (k + 1))
        stream.append(f"author {a} <{e}> {ts}\n".encode("utf8"))
        stream.append(f"committer Lexifina <vanuatu-law@lexifina.com> {ts}\n".encode("utf8"))
        stream.append(data(message(v, len(files))))
        if k == 0:
            stream.append(f"from {tip}\n".encode())
        for old in (prev or []):
            if old not in files:
                stream.append(f"D {old}\n".encode("utf8"))
        for p, body in sorted(files.items()):
            stream.append(f"M 100644 inline {p}\n".encode("utf8")); stream.append(data(body))
        stream.append(b"\n")
        paths_seen[v["path"]] = sorted(files)
        shipped[v["href"]] = {"path": v["path"], "in_force": v["in_force"], "files": sorted(files)}
    git(repo, "fast-import", "--quiet", inp=b"".join(stream))
    new_tip = git(repo, "rev-parse", "main").strip()
    if git(repo, "merge-base", tip, new_tip).strip() != tip:
        raise RuntimeError("not a fast-forward")
    json.dump(shipped, open(shipped_p + ".tmp", "w", encoding="utf8"), ensure_ascii=False)
    os.replace(shipped_p + ".tmp", shipped_p)
    print(f"committed {len(ok)}; held {len(held)}; tip {new_tip[:10]}")


if __name__ == "__main__":
    main()
