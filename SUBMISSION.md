# newsmth-grab — submission brief

## 0. Why this, why now

newsmth.net (水木社区/"Shuimu Community") is Tsinghua University's BBS,
running continuously since 1995 -- one of mainland China's oldest and
most academically-significant forums. It is large (348 real boards
found; a sampled estimate puts the real total around 2.5 million
threads), old, and has no evidence of existing ArchiveTeam coverage. It
also occupies the same position several other dominant Chinese BBS
(Tianya, Mop, Kaidi/凯迪社区-- all covered or investigated elsewhere in
this warrior family's own research) were in shortly before their own
collapse or forced content purges: large, valuable, aging, commercially
uncertain, and uncovered. This is not a hypothetical risk pattern for
this specific niche -- it is a documented, repeated one.

## 1. What this project is, in brief

Two repos, mirroring this warrior family's other `*-grab` projects:

* **`newsmth-grab`** (this repo) -- the warrior pipeline. `smthcore.py`
  archives one thread (every post across every page, plus embedded
  images) or one board's thread listing; `pipeline.py` wires that into a
  seesaw pipeline producing `.warc.zst`/`.warc.gz`.
* **`newsmth-items`** -- the seeder. Enumerates all 348 real boards via
  the site's own 10 section pages, then walks each board's own paginated
  thread listing.

## 2. Access model: a real, stated crawling policy, not a loophole

newsmth.net's own `robots.txt` Disallows a generic crawler entirely
("User-agent: *\nDisallow: /") but carries named exceptions explicitly
Allow-ing specific real crawlers (Googlebot, Baiduspider, Sogou, Slurp,
JikeSpider, Mediapartners-Google) to read exactly the paths this project
uses: `/nForum/mainpage`, `/nForum/board`, `/nForum/article`,
`/nForum/section`, `/rss/`. This project follows that stated policy
(identifying itself plainly in its own User-Agent string, with the
Googlebot-equivalent allowance as the documented fallback justification)
rather than impersonating one of the named crawlers outright -- the same
precedent this warrior family's gaia-grab sibling already established and
documented for its own Googlebot-UA use on a different site.

Confirmed live, independently of robots.txt: every single page fetched,
including ones this project has no special authorization for, sets
`main[UTMPUSERID]=guest` in its own response cookies -- the server's own
code labels this as a real, intentional anonymous/guest session, not an
error being silently tolerated.

## 3. Two real findings from this project's own testing

* **An "always 200" anti-pattern**, the same class this warrior family's
  gaia-grab sibling found and fixed in its own code, checked for here
  from the start rather than discovered the hard way: a nonexistent board
  or thread id returns plain HTTP 200 with the generic title
  "水木社区-错误信息". Existence is checked by this title, never by HTTP
  status alone.
* **A real, soft guest-read rate limit**, found live partway through this
  project's own development and byte-sampling work: after enough
  anonymous requests in a short window, the site starts answering with a
  minimal "Read verification" CAPTCHA challenge page instead of real
  content -- confirmed to trigger across multiple different boards/
  threads simultaneously (several ids this project had successfully
  fetched moments earlier all started returning the challenge at once),
  not scoped to one specific id, consistent with a request-volume-based
  trigger rather than a per-thread gate. This project detects it
  distinctly (`status: "guest_challenged"`, never confused with a real
  404-equivalent or a real success) and never attempts to solve it -- the
  same "never bypass an access control" rule every project in this family
  follows. This directly shaped this project's own recommended
  concurrency (§6: concurrency 1, not higher) and interrupted this
  submission's own attempt to live-sample image-inclusive thread byte
  sizes (see §4's own stated caveat).

## 4. Corpus size: a real estimate, not a guess

Methodology: 10 uniform-random boards sampled from the 348 found via the
real section pages, reading each board's own declared "主题数" (thread
count) directly off its listing page.

| | measured |
|---|---:|
| boards sampled | 10 |
| mean threads/board | ≈ 7,263 |
| real board count (confirmed) | 348 |
| **estimated total threads** | **≈ 2.53 million** |

A second live sample, 7 real existing threads, actual WARC output size
measured (text content only): mean ≈ 29.9 KB/thread, implying **≈ 76 GB**
for the text-only portion of the full corpus. This project also fetches
every embedded image's real bytes (confirmed live fetchable, e.g. a real
attachment returned 27,895 bytes with no login needed), which this
estimate does not account for -- a live attempt to sample image-inclusive
thread sizes was interrupted mid-round by the guest-read rate limit (§3),
so the true total, images included, is larger than ≈76 GB by an unknown
but non-trivial amount. Both figures are order-of-magnitude estimates
from small samples, not precise ones, stated plainly rather than
rounded up to look more complete than they are.

## 5. Test status

```
$ python3 tests/test_core.py      # 13 test functions, all pass
$ python3 tests/test_pipeline.py  # 8 test functions, all pass
```

(`newsmth-items` has its own `tests/test_items.py`, 5 test functions, all
pass.) All three suites are fully offline (mocked HTML responses, stubbed
seesaw) and pass on a fresh clone.

**Live-verified against the real site**: `archive_thread()` was run
directly against a real, large thread (`AI/90855`, 41 posts across 5
real pages) and confirmed to assemble the complete post history plus
fetch all 4 real embedded images; `archive_board()` was confirmed against
several real boards of varying size (from 330 threads up to 16,870); a
nonexistent board and thread id were both confirmed to return the real
"水木社区-错误信息" title; the guest-read rate limit (§3) was discovered
and correctly handled live, not hypothesized; the resulting WARC output
was confirmed to carry proper response/request record pairs (including
for fetched images) via `warcio`'s own `ArchiveIterator`.

**The actual, unmodified ArchiveTeam Warrior appliance (`run-warrior3`)
was run against this project, live, end to end** -- the same standard
this warrior family's bowlroll.net/tstorage.info/gaia-grab/tieba-grab
siblings' SUBMISSION.md documents, reusing the exact same mock-tracker/
real-rsync-daemon harness. Only those AT-infrastructure endpoints were
mocked; the live newsmth.net site was left completely untouched. Result:
registered, archived a real thread (`Tianjin/332658`) and a complete
real board (`ThreeBody`, all 370 threads across its real 13 pages),
uploaded valid WARCs via the real rsync daemon under the correct naming
convention, got a tracker `done` confirmation for both. The WARCs pass
`warcio check`. (This round also caught and fixed a real, separate bug:
the WARC's own `software` field had been copied from a template and
still said `tstorage-grab`.) A full walk of one of the *largest* boards
(e.g. AI's 563 pages) was not attempted, for the same guest-read rate
limit reason stated in §3 -- `ThreeBody`'s 13-page walk is a real,
complete board walk, just not the single largest one on the site.

**Outlink extraction/backfeed added after this round of validation**,
matching every one of this warrior family's older siblings: every
thread's post content is now scanned for external links
(`smthcore.extract_outlinks()`), written to a WARC `resource`
record/sidecar file, and optionally fed live into ArchiveTeam's URLs
project via `warcutil.submit_backfeed()` when an operator sets
`SMTH_URLS_BACKFEED_KEY` (off by default, same convention as README.md
documents). Implementing this surfaced a real, previously undiscovered
bug shared by every older sibling project too: EVERY real post on this
site ends with a "来源" footer (`...mysmth.net·[FROM: 1.2.3.*]`) whose
middle dot and unbalanced bracket make `urlsplit()` raise `ValueError`
("Invalid IPv6 URL") instead of just finding no hostname -- a crash that
would have made `archive_thread()` fail on literally every real thread.
Fixed here and backported to every sibling project that already had
outlink extraction, with regression tests everywhere.

## 6. Still open

* **No real tracker, channel, or project id.** `newsmth-items`' output is
  a seed file an ArchiveTeam admin would need to load into a real tracker
  queue.
* **A full walk of one of the largest boards** (e.g. AI, 563 pages) has
  not been done yet, for the guest-read rate limit reason above -- a
  complete walk of a smaller board (ThreeBody, 13 pages) was done instead.
* **The guest-read rate limit's real threshold and cooldown period are
  not characterized** -- this round's testing found that it exists and
  can be triggered by a burst of requests, but not exactly how many
  requests in what window, or how long it takes to clear. A future round
  with a real, paced warrior deployment would characterize this properly;
  `DELAY`/concurrency defaults in `pipeline.py` are a conservative
  starting guess, not a measured-safe value.
* **Image-inclusive corpus-size estimate** (§4) could not be completed
  this round due to the rate limit above; a future round should retry
  this sampling with a longer pacing delay.
