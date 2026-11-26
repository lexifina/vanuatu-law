# Vanuatu: law history in git

<picture>
<source media="(prefers-color-scheme: dark)" srcset="data/effort-dark.svg">
<img alt="Vanuatu law in this repository: what it holds, changes by the year they took effect, completeness against the official sources, and the correctness of what is held" src="data/effort-light.svg" width="880">
</picture>

The law of Vanuatu as a git history: one file per article, one commit per version on the day it took effect, and the act that made each change as the commit's author. It holds the Constitution and, from the Parliament's Bills & Laws archive, consolidated Acts of the Laws of the Republic of Vanuatu that the record dates (more are added as the archive is read; see [`STRUCTURE.md`](STRUCTURE.md)).

Part of [lexifina/global-law](https://github.com/lexifina/global-law), one git history for every country's law: this is Vanuatu's national law, which global-law reads at `vanuatu/national/acts/`.

**What is in it now:** the Constitution (Consolidated Edition 2020) and consolidated Acts in `laws/`, with Acts, regulations and orders in `acts/` and `subsidiary/` as they are dated; consolidated Acts whose edition has no stated day are held, not guessed. See [`STRUCTURE.md`](STRUCTURE.md) and [`REPRODUCE.md`](REPRODUCE.md).

The Constitution is in `constitution/`, one file per article (`constitution/art-005.md` is Article 5, Fundamental rights and freedoms of the individual), with `preamble.md`, `sch-1.md` and `sch-2.md` (the schedules on electing the President and the Prime Minister).

The text is in English, as the Parliament's PDF prints it. English is one of Vanuatu's three official languages, with Bislama and French; the French and Bislama texts are not part of this record.

## Questions as git commands

| Question | Command |
| --- | --- |
| Every change to Article 5 of the Constitution (one version so far) | `git log -p --word-diff -- constitution/art-005.md` |
| Who is credited with each line of Article 5? | `git blame constitution/art-005.md` |
| Every version of Article 5, with the day each took effect | `git log --format="%h %(trailers:key=In-force,valueonly,separator=) %an" -- constitution/art-005.md` |
| Article 5 as in force on 1 January 2026 | `python tools/on.py 2026-01-01 constitution art-005` |

**Outside git**, we also host this record publicly, for free:

- **[Ask Claude about Vanuatu law](https://global-law.lexifina.com/v1/try_claude?country=vanuatu)**: opens Claude with a first question ready.
- **[Ask ChatGPT](https://global-law.lexifina.com/v1/try_chatgpt?country=vanuatu)**: the same question in ChatGPT.
- **[Search Vanuatu law on our site](https://lexifina.com/law?country=vanuatu&q=freedom+of+expression)**: a search for "freedom of expression", with each provision's text and its versions, no account needed.
- **[Developer REST API](https://global-law.lexifina.com/v1/search_law?query=freedom+of+expression&jurisdiction=vanuatu)**: the same search as JSON, with no key. See the [documentation here](https://lexifina.com/api/global-law).

Both assistants read the record through the free Global law connector (MCP, `https://global-law.lexifina.com/mcp`); the first time, the chat gives you the link that adds it. Ask in English.

**Host it yourself easily.** All it takes is git and Python, and the tools run on your machine:

```sh
git clone --depth 1 https://github.com/lexifina/global-law && cd global-law
python3 tools/countries.py add vanuatu/national/acts
python3 tools/law.py show 2026-01-01 vanuatu/national/acts/constitution/art-005.md
```

Opened in Claude Code, Cursor, VS Code or Codex, the clone also starts a local MCP server with the same tools ([MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md)).

## Dates

Each commit is dated at noon, Pacific/Efate (UTC+11), on the day the version took effect, and carries it in its `In-force:` trailer:

- the one version is dated 29 April 2020, the day the Consolidated Edition 2020 says its order commenced ("Order commenced on 29th April 2020");
- it is the Constitution as consolidated on that day, not as it came into force at independence on 30 July 1980; for an earlier day, `tools/on.py` answers that the Constitution is not in the record.

The version is credited to the publisher, the Parliament of the Republic of Vanuatu (`Kind: publisher`), not to an amending Act: without the earlier texts nobody can tell which words an amendment wrote. The edition says it includes Acts 10 of 1980, 15 of 1981, 20 of 1983, 24 of 2006 and 27 of 2013.

## How it is checked

- `tools/check_repo.py` reads every version back from git on the day it took effect and on the day before, compares it with the corpus file by file, and checks that every commit's trailers parse, with no merge commits and no commit dated in the future; it found no mismatch in this build. [`REPRODUCE.md`](REPRODUCE.md) was written before that check ran and still says it was not yet run.
- The text is the PDF's own text layer, with no OCR; page headers and page numbers were removed, broken dash glyphs normalised and wrapped lines joined (see [`LICENSE`](LICENSE)).
- `tools/build.py` writes the history from the corpus in one pass, so the same corpus gives the same commit hashes; [`data/corpus.sha256`](data/corpus.sha256) holds the corpus's hash. No second build has been compared yet.
- [vulnerabilities/](vulnerabilities/): possible drafting mistakes in this law, found by global-law's detectors and checked by hand. Not run yet.

## What it does not show

- **Earlier versions.** The text as in force at independence and after each amending Act is folded into the 2020 consolidation, so `git log` shows no change and no line is credited to an amending Act.
- **The 2023 amendment.** The Constitution (Eighth) (Amendment) Act No. 21 of 2023 (Articles 17A and 17B), approved by referendum on 29 May 2024, is not in the 2020 text and is not here.
- **Other laws.** Consolidated Acts amended since they were made (the Penal Code and Criminal Procedure Code among them) are held until a day for their edition is found; no case law (PacLII, its only publisher, answers with a Cloudflare challenge).
- **Chapter headings in place.** Each chapter heading is the last line of the file before the chapter's first article (`preamble.md` ends with Chapter 1's), and some articles keep several subarticles on one line.

## Sources

| Source | Kind | Past versions | Notes |
| --- | --- | --- | --- |
| [Parliament of the Republic of Vanuatu](https://parliament.gov.vu/images/constitution.pdf) | Official consolidation: Laws of the Republic of Vanuatu, Consolidated Edition 2020 | no, the 2020 consolidation only | The Constitution's Consolidated English Version, as a PDF with a text layer, retrieved 30 October 2026 |
| [Parliament of the Republic of Vanuatu: Bills & Laws](https://parliament.gov.vu/bills-laws?tab=acts) | Official archive: consolidated Acts (Consolidated Editions 2006 to 2025), regulations and statutory orders | one edition per Act | PDFs with the publisher's text layer; no OCR |

## Licence

See [`LICENSE`](LICENSE). The text is the Parliament of Vanuatu's publication of the Constitution, reproduced unchanged in its wording with attribution; Vanuatu's Copyright and Related Rights Act No. 42 of 2000 has no clause excluding legislation from protection, and the text will be removed if the Parliament or the Government of Vanuatu asks. Lexifina's tools, README and other material are CC0 1.0.

No AI model wrote, translated or corrected legal text, and none runs at build time; the scripts were written by an AI model (see [`REPRODUCE.md`](REPRODUCE.md)).

## Visualisations

- [visualisations/](visualisations/): charts drawn from this repository. Not drawn yet.

## More

From [lexifina/global-law](https://github.com/lexifina/global-law):

- [FEATURES.md](https://github.com/lexifina/global-law/blob/main/FEATURES.md): every feature, and what every corpus must support (`git blame`, `law.py`, the MCP tools)
- [FAQ.md](https://github.com/lexifina/global-law/blob/main/FAQ.md): questions and answers · [CONTRIBUTING.md](https://github.com/lexifina/global-law/blob/main/CONTRIBUTING.md): proposing changes · [MCP.md](https://github.com/lexifina/global-law/blob/main/MCP.md): the MCP server · [REPRODUCE.md](https://github.com/lexifina/global-law/blob/main/REPRODUCE.md): how it was built · [CHANGELOG.md](https://github.com/lexifina/global-law/blob/main/CHANGELOG.md)
- [FRESHNESS.md](https://github.com/lexifina/global-law/blob/main/FRESHNESS.md): how current each corpus is · [Monitoring](https://github.com/lexifina/global-law/tree/main/monitoring): whether updates are running · [WATCHING.md](https://github.com/lexifina/global-law/blob/main/WATCHING.md): how each official source is watched for changes
- [performance/](https://github.com/lexifina/global-law/tree/main/performance): how fast the tools are, measured
- [visualisations/](https://github.com/lexifina/global-law/tree/main/visualisations): charts and bridges across the world's law
- [Vulnerabilities](https://github.com/lexifina/global-law/tree/main/vulnerabilities): mistakes in legislation as published
