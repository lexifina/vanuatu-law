"""Bislama version of the Constitution of Vanuatu (Konstitusen blong Ripablik blong Vanuatu), Revised Edition 1988.

Reproduces constitution/bi/ from the official Bislama text published by the Legal Services Department:
https://lsd.gov.vu/images/lsd_legislations/konstitusen-blong-ripablik-blong-vanuatu-1980.pdf

    pdftotext -layout -enc UTF-8 konstitusen-blong-ripablik-blong-vanuatu-1980.pdf bi.txt
    python append_bi.py bi.txt <output-dir>

One file per article (art-NNN.md, title from the table of contents), preamble.md, sch-1.md and sch-2.md
(Spesel Rul 1 and 2). Chapter (Japta) and part (Pat) headings are kept at the end of the preceding file.
Stdlib only.
"""
import re, sys, os
def isupper_line(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 3 and sum(c.isupper() for c in letters) / len(letters) > 0.9
def load(path):
    out = []
    for l in open(path, encoding='utf8').read().replace('\f', '\n').split('\n'):
        if re.fullmatch(r'\s*\d{1,3}\s*', l): continue
        out.append(l.strip())
    return out
def build(txt):
    L = load(txt)
    # TOC region: before 'KONSTITUSEN BLONG RIPABLIK BLONG VANUATU' following dashed line
    p0 = next(i for i, l in enumerate(L) if l.startswith('YUMI olgeta man Vanuatu'))
    d = max(i for i, l in enumerate(L[:p0]) if l.startswith('-----'))
    toc = ' '.join(l for l in L[:d] if l)
    j1 = next(i for i, l in enumerate(L) if i > p0 and l == 'JAPTA 1')
    pre = [l for l in L[p0:j1] if l]
    files = {}   # name -> list of lines
    order = []
    files['preamble.md'] = ['# Preamble'] + pre[0:0]
    # preamble body paragraphs: join wrapped lines per blank-separated block
    blocks = []; buf = []
    for l in L[p0:j1] + ['']:
        if l: buf.append(l)
        elif buf: blocks.append(' '.join(buf)); buf = []
    files['preamble.md'] = ['# Preamble'] + blocks
    s1 = next(i for i, l in enumerate(L) if l == 'SPESEL RUL 1')
    body = L[j1:s1]
    cur = 'preamble.md'; pending = []; arts = []
    i = 0; last = 0
    para = None
    def flush_para():
        nonlocal para
        if para is not None and cur: files[cur].append(para)
        para = None
    while i < len(body):
        l = body[i]
        m = re.match(r'^(\d+[A-Z]?)\.\s+(\S.*)$', l)
        if not l:
            i += 1; continue
        if re.fullmatch(r'JAPTA \d+', l):
            flush_para()
            # chapter heading lines until blank-after-nonblank
            hd = [l]; i += 1
            while i < len(body) and not body[i]: i += 1
            while i < len(body) and body[i] and not re.match(r'^\d+\.', body[i]) and (isupper_line(body[i]) or not re.match(r'^\(', body[i])) and len(hd) < 4 and isupper_line(body[i]):
                hd.append(body[i]); i += 1
            files[cur].append(' '.join(hd)); continue
        if re.match(r'^PAT \d+ - ', l):
            flush_para(); files[cur].append(l); i += 1; continue
        if m and int(re.match(r'\d+', m.group(1)).group()) == last + 1 and not isupper_line(l):
            flush_para()
            num = m.group(1); last = int(num)
            title_up = ' '.join(pending); pending = []
            title = title_up
            if title_up:
                mm = re.search(r'\b%s\.\s+(%s)' % (num, r'\s+'.join(map(re.escape, title_up.split()))), toc, re.I)
                if mm: title = mm.group(1)
            else:
                mm = re.search(r'\b%s\.\s+(.{3,80}?)\s+(?=\d+\.\s|JAPTA|$)' % num, toc)
                title = mm.group(1) if mm else ''
            name = 'art-%03d.md' % last
            cur = name; order.append(num)
            files[cur] = ['# %s. %s' % (num, title)]
            para = m.group(2)
            i += 1; continue
        if isupper_line(l) and not re.match(r'^\(', l):
            # article heading (may be multi-line); belongs to next article
            flush_para(); pending.append(l); i += 1; continue
        if re.match(r'^\(\w{1,4}\)\s', l):
            flush_para(); para = l
        else:
            para = (para + ' ' + l) if para is not None else l
        i += 1
    flush_para()
    # schedules
    sch = {}
    S = L[s1:]
    parts = []
    idx = [i for i, l in enumerate(S) if re.fullmatch(r'SPESEL RUL \d', l)]
    for k, a in enumerate(idx):
        b = idx[k+1] if k+1 < len(idx) else len(S)
        seg = S[a:b]
        title = seg[0]; lines = []; hd = []
        j = 1
        while j < len(seg) and not re.match(r'^\d+\.', seg[j]):
            if seg[j]: hd.append(seg[j])
            j += 1
        paras = []; buf = None
        for l in seg[j:]:
            if not l:
                continue
            if re.match(r'^(\d+\.|\(\w{1,4}\))\s', l):
                if buf: paras.append(buf)
                buf = l
            else:
                buf = (buf + ' ' + l) if buf else l
        if buf: paras.append(buf)
        files['sch-%d.md' % (k+1)] = ['# %s' % title] + hd + paras
    return files, order
if __name__ == '__main__':
    files, order = build(sys.argv[1])
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for n, ls in files.items():
        open(os.path.join(out, n), 'w', encoding='utf8', newline='\n').write('\n'.join(ls) + '\n')
    print(len(order), 'articles', order[0], order[-1], len(files), 'files')
