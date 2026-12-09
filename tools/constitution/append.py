"""Appends the Constitution (Eighth) (Amendment) Act No. 21 of 2023 to vanuatu-law's constitution/ (append-only).

    python -X utf8 tools/constitution/append.py --repo DIR [--offline] [--dry-run]

DIR is a clone of lexifina/vanuatu-law (a blob-less, no-checkout clone is enough: the script works with a temporary
index and never touches a working tree). Standard library only.

Source: Official Gazette No. 66 of 12 September 2024 of the Republic of Vanuatu, which publishes the Act in English and
French (assent 29/12/2023, commencement 12/09/2024), as posted by the Vanuatu Electoral Office (GAZETTE_URL below).
The gazette is a scan, so the English text of the Schedule is transcribed below. It was checked word for word against
the scan and against the Constitution of the Republic of Vanuatu Consolidation Edition 2025, approved by Order No. 65
of 2025 (CONSOLIDATION_URL), whose list of amending Acts ends with Act 21 of 2023.

The Act (section 2): it commences on the day it is published in the Gazette, but item 2 does not commence unless it is
supported in a national referendum under Article 86. Item 2 was supported at the referendum of 29 May 2024 and the Act
was published on 12 September 2024, so items 1 and 2 are both in force from 2024-09-12. Item 3 (transitional) does
not become part of the Constitution's text.

What it does:
1. Downloads the gazette (skipped with --offline) and checks its sha256.
2. Reads constitution/art-004.md and constitution/README.md from main, applies item 1 (subarticle 4(3)), writes
   constitution/art-017a.md and constitution/art-017b.md (item 2) and refreshes the README table and sources note.
3. Commits on top of main with a temporary index: author "Constitution (Eighth) (Amendment) Act No. 21 of 2023",
   author date noon Pacific/Efate on 2024-09-12, committer Lexifina at the current time (never earlier than main's
   committer date), then moves main to the new commit. Pushing is left to the operator.
If main already has Article 17A, it does nothing.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

GAZETTE_URL = ('https://electoral.gov.vu/images/PDFs/'
               'Official%20Gazette%20Political%20Parties%20Act%202024%20dated%2012%20September%202024.pdf')
GAZETTE_SHA256 = 'ed916ceea899622e84deec157faf1f4f36bc3e6e35d690931de58c35063040d0'
CONSOLIDATION_URL = 'https://parliament.gov.vu/bills-laws/archive/904/file'
CONSOLIDATION_SHA256 = '62f45dc1b95c3d994eaf6bcc38a03753a7c30b28845b719211e0939ed1058d40'
RETRIEVED = '2026-12-09'

ACT = 'Constitution (Eighth) (Amendment) Act No. 21 of 2023'
AUTHOR = (ACT, 'ca8-2023@parliament.gov.vu.invalid')
COMMITTER = ('Lexifina', 'vanuatu-law@lexifina.com')
IN_FORCE = '2024-09-12'
AUTHOR_DATE = '2024-09-12T12:00:00+11:00'  # noon Pacific/Efate (UTC+11, no daylight saving)

# Item 1: subarticle 4(3). Delete "Political parties", substitute "Subject to any restrictions imposed by law,
# political parties".
ITEM1_OLD = '(3) Political parties may be formed freely'
ITEM1_NEW = '(3) Subject to any restrictions imposed by law, political parties may be formed freely'

# Item 2: after Article 17 insert Articles 17A and 17B (layout as in the repository's other article files).
ART_17A = """# Article 17A. Vacation of seat where a member of Parliament resigns or is terminated for ceasing to support a political party
(1) This Article applies to a member of Parliament if the member, having been a candidate of a political party and elected to Parliament:
(a) resigns from the political party; or
(b) is terminated as a member of the political party for ceasing to support the political party.
(2) The President of a political party must notify the Speaker in writing within 14 days after a member has resigned from, or has been terminated for ceasing to support, the political party in accordance with that political party’s constitution.
(3) The Speaker must, within 7 days of receiving the notice under subarticle (2), declare the seat of that member of Parliament vacant by Order published in the Gazette.
(4) For the purposes of this Article, a member of Parliament representing a political party is deemed to have ceased support of the political party when he or she satisfies the grounds provided under the political party’s constitution that indicate when a member is deemed to have ceased support for the political party.
(5) This Article applies despite the provisions of subarticle 5(1) of this Constitution.
"""

ART_17B = """# Article 17B. Vacation of seat of an independent member
(1) This Article applies to a member of Parliament who:
(a) is elected to Parliament as an independent candidate; or
(b) is the only member representing a political party; or
(c) is elected to Parliament representing a custom movement.
(2) Within 3 months after the first day of the first sitting of Parliament at which the Speaker and the Prime Minister are elected, a member of Parliament referred to under subarticle (1) must submit to the Clerk of Parliament a declaration of his or her affiliation to a political party represented in Parliament, in the form approved by the Clerk of Parliament and counter-signed by the political party’s President.
(3) In the case of a by-election, a newly elected member of Parliament referred to under subarticle (1) must, within 3 months after the first day of the next sitting of Parliament after that by-election, submit to the Clerk of Parliament a declaration of his or her affiliation to a political party represented in Parliament, in the form approved by the Clerk of Parliament and counter-signed by the political party’s President.
(4) At the next sitting of the Parliament:
(a) in the case of a general election - the Speaker must, having received affiliations under subarticle (2), officially announce the affiliations of all members of Parliament; or
(b) in the case of a by-election - the Speaker must, having received the newly elected member of Parliament’s affiliation under subarticle (3), officially announce the affiliation of that member of Parliament.
(5) A member of Parliament who fails to make a declaration under subarticle (2) or (3) is deemed to have vacated his or her seat at the end of the 3 month period referred to in that subarticle.
(6) The President of a political party must notify the Speaker in writing within 14 days after a member of Parliament has ceased to be affiliated with the political party in accordance with the political party’s constitution.
(7) The Speaker must, within 7 days of receiving the notice under subarticle (6), declare the seat of the member of Parliament vacant by Order published in the Gazette.
(8) For the purposes of this Article, a member of Parliament is deemed to have ceased to be affiliated with a political party when he or she satisfies the grounds provided under the political party’s constitution that indicate when a member is deemed to have ceased to be affiliated with the political party.
(9) This Article applies despite the provisions of subarticle 5(1) of this Constitution.
"""

SOURCES_NOTE = f"""
## Versions and sources

| In force from | Text | Source |
| --- | --- | --- |
| 2020-04-29 | Laws of the Republic of Vanuatu, Consolidated Edition 2020 (Acts 10 of 1980, 15 of 1981, 20 of 1983, 24 of 2006, 27 of 2013) | <https://parliament.gov.vu/images/constitution.pdf> |
| {IN_FORCE} | {ACT}: item 1 amends subarticle 4(3); item 2 inserts Articles 17A and 17B (supported at the national referendum of 29 May 2024, Article 86). Assent 29 December 2023; commenced on publication in Official Gazette No. 66 of 12 September 2024 | <{GAZETTE_URL}> |

The Act's item 3 (transitional: members elected before item 2 commenced had 3 months to affiliate) is not part of the
Constitution's text. The text after the Act was checked against the Constitution of the Republic of Vanuatu
Consolidation Edition 2025 (Order No. 65 of 2025, made 25 April 2025), the official consolidation as amended to
Act 21 of 2023: <{CONSOLIDATION_URL}>.

Retrieved {RETRIEVED}. sha256 of the source files:

- Official Gazette No. 66 of 2024 (PDF): `{GAZETTE_SHA256}`
- Consolidation Edition 2025, English (PDF): `{CONSOLIDATION_SHA256}`

Reproduce with `python -X utf8 tools/constitution/append.py --repo .` (see its docstring).
"""

MESSAGE = f"""{ACT}: in force {IN_FORCE}

{ACT}, assented to on 29 December 2023 and published in Official Gazette
No. 66 of 12 September 2024, the day it commenced (section 2). Item 1 amends subarticle 4(3):
political parties may be formed freely "subject to any restrictions imposed by law". Item 2 inserts
Articles 17A (vacation of seat of a member who resigns from, or is terminated by, the political
party he or she was elected for) and 17B (vacation of seat of an independent member who does not
affiliate with a political party); it was supported at the national referendum of 29 May 2024
under Article 86. Item 3 is transitional and is not part of the Constitution's text.

Text: the English text of the Act in the Official Gazette (a scan), checked word for word against the
scan and against the Constitution of the Republic of Vanuatu Consolidation Edition 2025 (Order
No. 65 of 2025), the official consolidation as amended to Act 21 of 2023.

Kind: constitution
In-force: {IN_FORCE}
Act: {ACT}
Assent: 2023-12-29
Provisions: 3
Source: {GAZETTE_URL}
Consolidated: {CONSOLIDATION_URL}
"""


def git(repo, *args, data=None, env=None):
    r = subprocess.run(['git', '-C', repo, *args], input=data, capture_output=True, env=env)
    if r.returncode:
        sys.exit(f'git {" ".join(args)} failed: {r.stderr.decode("utf-8", "replace")}')
    return r.stdout


def show(repo, rev, path):
    return git(repo, 'show', f'{rev}:{path}').decode('utf-8')


def readme(old):
    lines = old.rstrip('\n').split('\n')
    m = re.match(r'(.* · )(\d+) versions, from (\S+) \(latest in force: \S+\)(.*)$', lines[2])
    if not m:
        sys.exit('constitution/README.md: unexpected header line')
    lines[2] = f'{m.group(1)}{int(m.group(2)) + 1} versions, from {m.group(3)} (latest in force: {IN_FORCE}){m.group(4)}'
    out = []
    for ln in lines:
        if ln.startswith('## Versions and sources'):
            break
        if ln.startswith('| Art. 4 |'):
            cells = ln.split('|')
            cells[3] = f' {int(cells[3]) + 1} '
            cells[4] = f' {IN_FORCE} '
            ln = '|'.join(cells)
        out.append(ln)
        if ln.startswith('| Art. 17 |'):
            out.append(f'| Art. 17A | [art-017a.md](art-017a.md) | 1 | {IN_FORCE} |')
            out.append(f'| Art. 17B | [art-017b.md](art-017b.md) | 1 | {IN_FORCE} |')
    while out and not out[-1].strip():
        out.pop()
    return '\n'.join(out) + '\n' + SOURCES_NOTE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--branch', default='main')
    ap.add_argument('--offline', action='store_true', help='skip downloading the gazette')
    ap.add_argument('--dry-run', action='store_true', help='print the new files instead of committing')
    a = ap.parse_args()
    repo, ref = a.repo, f'refs/heads/{a.branch}'
    head = git(repo, 'rev-parse', ref).decode().strip()

    if not a.offline:
        req = urllib.request.Request(GAZETTE_URL, headers={'User-Agent': 'Mozilla/5.0'})
        data = urllib.request.urlopen(req, timeout=120).read()
        got = hashlib.sha256(data).hexdigest()
        if got != GAZETTE_SHA256:
            sys.exit(f'gazette sha256 {got} differs from {GAZETTE_SHA256}: check the source before going on')

    names = git(repo, 'ls-tree', '--name-only', head, 'constitution/').decode().split()
    if 'constitution/art-017a.md' in names:
        print(f'{a.branch} already has Article 17A: nothing to do')
        return

    art4 = show(repo, head, 'constitution/art-004.md')
    if art4.count(ITEM1_OLD) != 1:
        sys.exit('constitution/art-004.md: item 1 text not found exactly once')
    files = {
        'constitution/art-004.md': art4.replace(ITEM1_OLD, ITEM1_NEW),
        'constitution/art-017a.md': ART_17A,
        'constitution/art-017b.md': ART_17B,
        'constitution/README.md': readme(show(repo, head, 'constitution/README.md')),
    }
    if a.dry_run:
        for path, text in files.items():
            print(f'== {path}\n{text}')
        return

    fd, index = tempfile.mkstemp(prefix='constitution-index-')
    os.close(fd)
    os.unlink(index)
    env = dict(os.environ, GIT_INDEX_FILE=index)
    try:
        git(repo, 'read-tree', head, env=env)
        for path, text in files.items():
            blob = git(repo, 'hash-object', '-w', '--stdin', data=text.encode('utf-8')).decode().strip()
            git(repo, 'update-index', '--add', '--cacheinfo', f'100644,{blob},{path}', env=env)
        tree = git(repo, 'write-tree', env=env).decode().strip()
    finally:
        if os.path.exists(index):
            os.unlink(index)

    parent_time = int(git(repo, 'log', '-1', '--format=%ct', head).decode().strip())
    now = max(int(time.time()), parent_time)
    env = dict(os.environ, GIT_AUTHOR_NAME=AUTHOR[0], GIT_AUTHOR_EMAIL=AUTHOR[1], GIT_AUTHOR_DATE=AUTHOR_DATE,
               GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1],
               GIT_COMMITTER_DATE=f'{now} +1100')
    sha = git(repo, '-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit-tree', tree, '-p', head, data=MESSAGE.encode('utf-8'), env=env).decode().strip()
    if not re.fullmatch(r'[0-9a-f]{40}', sha):
        sys.exit(f'unexpected commit id {sha!r}')
    git(repo, 'update-ref', ref, sha, head)
    print(f'{a.branch}: {head[:10]} -> {sha}')


if __name__ == '__main__':
    main()
