"""French version of the Constitution of Vanuatu (Constitution de la République de Vanuatu), Édition consolidée 2006.

Reproduces constitution/fr/ from the official French text of the Laws of Vanuatu Consolidated Edition 2006:
https://paclii.org/vu/legis/consol_act_fr/cdlrdv397.pdf

    pdftotext -layout -enc UTF-8 cdlrdv397.pdf fr.txt
    python append_fr.py fr.txt <output-dir>

One file per article (art-NNN.md), preamble.md, sch-1.md and sch-2.md (Annexes 1 and 2). Title and chapter
headings (TITRE, CHAPITRE) are kept at the end of the file that precedes them. Stdlib only.
"""
import re, sys, os
HDR = ('LÉGISLATION DE LA RÉPUBLIQUE DE VANUATU', 'Édition consolidée 2006', 'CONSTITUTION DE LA RÉPUBLIQUE DE VANUATU')
def load(path):
    out = []
    for l in open(path, encoding='utf8').read().replace('\f', '\n').split('\n'):
        s = l.strip()
        if re.fullmatch(r'\d{1,3}', s) or s in HDR: continue
        out.append(s)
    return out
def noupper(s): return not re.search(r'[a-zà-ÿ]', s)
def build(txt):
    L = load(txt)
    p0 = next(i for i, l in enumerate(L) if l.startswith('NOUS, Peuple de Vanuatu'))
    t1 = next(i for i, l in enumerate(L) if i > p0 and l.startswith('TITRE I - '))
    a1 = next(i for i, l in enumerate(L) if i > t1 and re.match(r'^ANNEXE 1\b', l))
    files = {}
    # preamble
    blocks = []; buf = []
    for l in L[p0:t1] + ['']:
        if l: buf.append(l)
        elif buf: blocks.append(' '.join(buf)); buf = []
    files['preamble.md'] = ['# Préambule'] + blocks
    cur = 'preamble.md'; last = 0; order = []; para = None
    def flush():
        nonlocal para
        if para is not None: files[cur].append(para)
        para = None
    i = 0
    body = L[t1:a1]
    n = len(body)
    while i < n:
        l = body[i]
        if not l: i += 1; continue
        if re.match(r'^(TITRE|CHAPITRE) ', l):
            flush(); hd = l; i += 1
            while i < n and body[i] and noupper(body[i]) and re.match(r'^TITRE ', hd): hd += ' ' + body[i]; i += 1
            files[cur].append(hd); continue
        m = re.match(r'^(\d+[A-Z]?)\.?\s+(\S.*)$', l)
        if m and int(re.match(r'\d+', m.group(1)).group()) == last + 1 and m.group(1).isdigit():
            flush(); num = m.group(1); last = int(num); title = m.group(2)
            # wrapped title: following line not starting a paragraph and short
            cur = 'art-%03d.md' % last; order.append(num)
            files[cur] = ['# %s. %s' % (num, title)]
            i += 1; continue
        if re.match(r'^(\d+|[a-z]|i{1,3}|iv|v)\)\s', l):
            flush(); para = l
        else:
            para = (para + ' ' + l) if para is not None else l
        i += 1
    flush()
    # annexes
    S = L[a1:]
    idx = [k for k, l in enumerate(S) if re.match(r'^ANNEXE [12]\b', l)]
    for k, a in enumerate(idx):
        b = idx[k+1] if k+1 < len(idx) else len(S)
        seg = S[a:b]
        hd = re.sub(r'\s{2,}', ' ', seg[0])
        j = 1; hl = []
        while j < len(seg) and not re.match(r'^\d+\.\s', seg[j]):
            if seg[j]: hl.append(re.sub(r'\s{2,}', ' ', seg[j]))
            j += 1
        paras = []; buf = None
        for l in seg[j:]:
            if not l: continue
            if re.match(r'^(\d+\.|\d+\)|[a-z]\))\s', l):
                if buf: paras.append(buf)
                buf = l
            else:
                buf = (buf + ' ' + l) if buf else l
        if buf: paras.append(buf)
        files['sch-%d.md' % (k+1)] = ['# ' + hd] + hl + paras
    return files, order
if __name__ == '__main__':
    files, order = build(sys.argv[1])
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for nme, ls in files.items():
        open(os.path.join(out, nme), 'w', encoding='utf8', newline='\n').write('\n'.join(ls) + '\n')
    print(len(order), 'articles', order[0], order[-1], len(files), 'files')
