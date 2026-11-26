# Structure

One folder per law, one file per section, one commit per version on the day it took effect.

| Folder | What it holds | Example |
| --- | --- | --- |
| `constitution/` | The Constitution of the Republic of Vanuatu, one file per article (`art-005.md`), with `preamble.md` and the schedules | `constitution/art-005.md` |
| `laws/cap-<n>-<slug>/` | A consolidated Act by its chapter number in the Laws of the Republic of Vanuatu (Consolidated Editions), one file per section; each edition the Parliament publishes is one commit | `laws/cap-161-trade-unions/s-005.md` |
| `laws/act-<year>-<number>-<slug>/` | The same for a consolidated Act that has no chapter number (most Acts after 2006) | `laws/act-2012-025-companies/s-001.md` |
| `acts/<year>/<number>-<slug>/` | An Act as passed (the sessional Act), by year and Act number | `acts/2019/012-.../s-001.md` |
| `subsidiary/<year>/<number>-<slug>/` | Regulations and statutory orders, by year and order number | `subsidiary/2025/190-official-salaries-amendment-order/text.md` |

Rules:

- Section files are `s-NNN.md` (`s-013a.md` for an inserted section 13A); text before section 1 (long title, enacting words) is `preamble.md`. Where the text does not divide into numbered sections, the law is one `text.md`.
- Year folders keep every folder under 1,000 entries.
- Names are in English, as the Parliament publishes them. Where there is no number, the folder is the slug alone.
- Administrative instruments (appointments, removals, public-holiday declarations) and gazettes are not taken: legal records only.

Dates: each commit is dated at noon, Pacific/Efate (+1100), on the day the version took effect, which is also in its `In-force:` trailer, with the evidence for that day in `In-force-basis:`. A version whose record states no such day is held, never dated by the day we fetched it. A day before 1970 is stamped 1970-01-01, with the real day in the subject and in `In-force:`.

Credit: an Act or order is the author of its own commit; a consolidated edition is credited to its publisher, the Parliament of the Republic of Vanuatu (`Kind: publisher`).
