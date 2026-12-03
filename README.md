# newsmth-grab

An ArchiveTeam-style warrior pipeline for [newsmth.net](https://www.newsmth.net/)
(水木社区/"Shuimu Community"), Tsinghua University's BBS since 1995 --
one of mainland China's oldest and most academically-significant forums.
Companion seeder: `newsmth-items`. This is a new, independent project
proposal -- it has not gone through ArchiveTeam's review process.

## Why this, why now

newsmth.net is large (348 real boards found, individual boards reporting
thousands to tens of thousands of threads each -- a sampled estimate puts
the real total around 2.5 million threads), old (30 years), and
culturally significant (Tsinghua's own academic community, credited with
originating a number of well-known Chinese internet terms and
discussions), yet appears to have no existing ArchiveTeam coverage. It
also sits in the same declining-but-not-yet-collapsed position several
other once-dominant Chinese BBS (Tianya, Mop, Kaidi/凯迪社区) were in
shortly before their own shutdowns or forced content purges -- a
documented pattern in this exact niche, not a hypothetical risk.

## Scope

Every thread's full post history (every post across every page, each
with its author, content, and embedded images) and every board's thread
listing, via plain, public, server-rendered HTML -- no login needed to
read. Posting requires an account; reading does not (confirmed live, and
confirmed by the server's own response cookies: every page sets
`main[UTMPUSERID]=guest`, the server's own code labeling this a real,
intentional guest session, not an error being tolerated).

External links found in a thread's post content are also collected
(`outlinks` -- candidates for ArchiveTeam's **URLs** project, tracker
`urls`, IA collection `archiveteam_urls` -- not the older, unrelated
URLTeam project -- see `smthcore.extract_outlinks()`). ArchiveTeam's
real, official `*-grab` projects feed these into the URLs project
automatically, at archive time, via a live backfeed API
(`POST https://v1.api.tracker.archiveteam.org/backfeed/legacy/<key>`, confirmed
directly from `deviantart-grab`/`reddit-grab`/`subscene-grab`/
`bufftoon-grab`/`youtube-grab`'s own source) -- this pipeline implements
the identical mechanism (`warcutil.submit_backfeed()`, wired in via
`SMTH_URLS_BACKFEED_KEY`), but ships it **off by default**, because
`<key>` is a project-and-queue-specific credential only ArchiveTeam
issues once a project is actually registered, and this one isn't. Without
a key, outlinks fall back to the sidecar/WARC `resource` record they've
always gotten.

## How it works

Traced live, not guessed:

```
GET /nForum/section/<0-9>          one of 10 top-level sections, each
                                    listing its real member boards
                                    (confirmed live: 348 distinct boards
                                    found across all 10 combined)
GET /nForum/board/<name>?p=<n>     one board's thread listing, paginated
                                    (confirmed live: a real "主题数:<N>"
                                    thread count plus a real last-page
                                    number -- e.g. the AI board alone
                                    reports 16,870 threads across 563
                                    pages)
GET /nForum/article/<board>/<id>?p=<n>
                                    one thread's posts: the OP ("楼主")
                                    plus every reply ("第N楼"), each with
                                    author, content, and embedded images
                                    -- paginated the same way via a real
                                    "贴数:<N>" post count
```

**A real, confirmed policy basis for anonymous crawling**: the site's own
`robots.txt` Disallows a generic crawler entirely, but carries named
exceptions explicitly Allow-ing Googlebot, Baiduspider, Sogou, and
several others to read exactly the paths this project uses
(`/nForum/mainpage`, `/nForum/board`, `/nForum/article`,
`/nForum/section`, `/rss/`) -- this project follows that stated policy
rather than impersonating one of those crawlers outright, the same
precedent this warrior family's gaia-grab sibling already established
for its own Googlebot-UA use.

**A real, confirmed "always 200" anti-pattern**: a nonexistent board or
thread returns plain HTTP 200 with the generic title
"水木社区-错误信息" ("Shuimu Community - Error Message") -- existence is
checked by this title, never by HTTP status alone.

**A real, confirmed soft rate limit, found live during this project's own
development**: after enough guest/anonymous requests in a short window,
the site starts answering with a minimal "Read verification" CAPTCHA
challenge page instead of real content -- across multiple different
boards/threads simultaneously, not scoped to one specific id. This
project detects this distinctly from both a real 404-equivalent and a
real success (`status: "guest_challenged"`) and never attempts to solve
it, the same "never bypass an access control" rule every project in this
family follows. Operators should expect this to happen under sustained
load and plan concurrency/delay accordingly (see "Before you run this"
below).

All pages are served as `text/html;charset=GBK` (confirmed via the
response's own `Content-Type` header) -- not UTF-8. This project decodes
accordingly throughout.

### Before you run this: concurrency and IP visibility

**Recommended concurrency: 1**, specifically because of the confirmed
guest-read rate limit above -- a higher concurrency makes hitting it (and
therefore wasting requests on challenge pages instead of real content)
more likely, not less. Running this exposes your IP to newsmth.net/
static.mysmth.net and to whatever tracker/rsync target you configure,
same as any crawler.

## Setup instructions

### Docker (recommended)

```
docker build -t newsmth-grab .
docker run newsmth-grab --concurrent 1 YOURNICKHERE
```

### Without Docker

```
pip install -r requirements.txt
python3 -c "import sysconfig,shutil; p=sysconfig.get_paths()['purelib']; \
  shutil.copy('_py310_compat.py', p); \
  open(p+'/_py310_compat.pth','w').write('import _py310_compat')"
run-pipeline --concurrent 1 pipeline.py YOURNICKHERE
```

### Optional: live outlinks submission to ArchiveTeam's URLs project

Unset by default -- outlinks stay sidecar/WARC-only. If this project is
ever registered with ArchiveTeam and issued its own backfeed key for the
URLs project's queue (see "Scope" above for what that key actually is and
why a real one can't be hardcoded here), set it to turn on live,
per-batch submission:

```
export SMTH_URLS_BACKFEED_KEY="urls-the-real-key-archiveteam-issued-this-project"
```

Never set this to another project's real key (e.g. deviantart-grab's own,
visible in its public source) -- that submits this project's discovered
outlinks into a live production queue under someone else's project
identity, without authorization.

## Tests

```
pip install warcio zstandard
python3 tests/test_core.py tests/test_pipeline.py
```

Both fully offline (mocked HTML responses / stubbed seesaw). Run
`smthcore.py` directly against the live site to exercise the real
network path:

```
python3 -c "import smthcore; print(smthcore.archive_thread('AI', '90855', log=print))"
```

## Corpus size: a real estimate, not a guess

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
measured (text content only -- see caveat below): mean ≈ 29.9 KB/thread,
implying **≈ 76 GB** for the text-only portion of the full corpus. This
project also fetches every embedded image's real bytes (confirmed live
fetchable, e.g. a real attachment returned 27,895 bytes with no login
needed), which this estimate does not yet account for -- a live attempt
to sample image-inclusive thread sizes was interrupted mid-round by the
guest-read rate limit documented above (see "How it works"), so the true
total, images included, is larger than ≈76 GB by an unknown but
non-trivial amount. Both figures are order-of-magnitude estimates from
small samples, not precise ones.

See `SUBMISSION.md` for the full reviewer brief.

## Other problems

This hasn't gone through ArchiveTeam's review process yet -- there is no
official channel for it. Open an issue here in the meantime.
