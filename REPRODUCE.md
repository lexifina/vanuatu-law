# How this repository was made (Vanuatu)

## Sources

| Source | Address | What we take | Terms |
| --- | --- | --- | --- |
| Parliament of Vanuatu: Constitution (Consolidated Edition 2020) | <https://parliament.gov.vu/constitution> | the Constitution, one version (2020-04-29) | see LICENSE |
| Parliament of Vanuatu: Bills & Laws archive | <https://parliament.gov.vu/bills-laws?tab=acts> | Acts as passed, consolidated Acts (Consolidated Editions), regulations and statutory orders | see LICENSE |

Not used:

- PacLII (`paclii.org/vu`): answers every request with a Cloudflare challenge (HTTP 403, `cf-mitigated: challenge`, checked 2026-11-26). We do not get round challenges, and do not use archived copies of a blocked site.
- Gazettes and administrative instruments (appointments, removals, public-holiday declarations): not legal texts for this record.

Terms: an earlier version of the Parliament's terms (seen 3 November 2026) said not to republish material from the site, and this source was held. The terms were replaced on 19 November 2026; Lexifina (Alan) confirmed on 26 November 2026 that the hold is lifted. See LICENSE.

## How it is fetched

`tools/fetch_runner.py` (with `tools/net.py`) reads the archive's list pages, each document's record page, then the document files. Pacing: one request in flight, one second apart, raised one step at a time to at most five in flight after 150 clean answers in a row; halved on a timeout or 5xx, dropped to one with a pause on 429 or 503, and stopped on 403 or a challenge page. Every answer is cached by URL.

## How the history is built

`tools/vu_build.py` turns the cache into commits and appends them to `main` with `git fast-import` (fast-forward only):

- Text: the PDF's own text layer, as the Parliament publishes it. Many older files are scans whose text layer the publisher made with ABBYY FineReader; that text is taken as it is, with its recognition errors, and each commit names the producer. We run no OCR: a file without a text layer is held.
- Sections: the text is cut at numbered sections 1, 2, 3 ... in order; where it does not divide cleanly the law is one `text.md`. Page numbers are removed; nothing else is changed.
- Dates: the record's own "Document date", or a commencement, in-force, assent or edition-commenced day printed in the text, named in `In-force-basis:`. A document with no such day is held (listed in the build's `held.json`), never dated by the day we fetched it.
- Layout: see [STRUCTURE.md](STRUCTURE.md).

The Constitution commit was made earlier by `tools/build.py` from `tools/sources.json` (see `tools/SCHEMA.md`).

## Decisions made by hand

- English text built; French texts exist for many documents and are not yet part of this record.
- Not yet applied to the Constitution: the Constitution (Eighth)(Amendment) Act No. 21 of 2023, approved at the 29 May 2024 referendum.
- Case law (Supreme Court, Court of Appeal) is published only on PacLII, which is blocked to us; none is held.

## What AI did and did not do

No model wrote, translated or corrected legal text, and no model runs at build time. The commit messages are written by the build from the source records.
