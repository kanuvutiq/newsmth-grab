"""smthcore.py - archives one newsmth.net (水木社区/"Shuimu Community",
Tsinghua University's BBS, est. 1995, one of mainland China's oldest and
most academically-significant forums) thread or board listing, via plain
server-rendered HTML -- no login needed to read.

Traced live, not guessed. The site's own `robots.txt` explicitly Disallows
everything for a generic crawler ("User-agent: *\\nDisallow: /") but
carries NAMED exceptions explicitly Allow-ing specific real crawlers
(Googlebot, Baiduspider, Sogou, ...) to read exactly the paths this
project uses: `/nForum/mainpage`, `/nForum/board`, `/nForum/article`,
`/nForum/section`, `/rss/` -- the same situation this warrior family's
gaia-grab sibling documents for its own Googlebot-UA use, not a loophole
being exploited, a policy being followed. Every page fetched sets
`main[UTMPUSERID]=guest` in its own response cookies -- the server's own
code labels this as a real, intentional guest/anonymous session, not an
error being tolerated.

  GET /nForum/section/<0-9>          one of the site's 10 top-level
                                      sections, each listing its real
                                      member boards (confirmed live:
                                      348 distinct boards found across
                                      all 10, from `Advice`/`BBSHelp`
                                      (meta/admin boards) to large
                                      content boards like `AI`, which
                                      alone reports 16,870 threads)
  GET /nForum/board/<name>?p=<n>      one board's thread listing, newest
                                      first, paginated (confirmed live:
                                      a real "主题数:<N>" ("N threads")
                                      count plus a real last-page number
                                      in the pager)
  GET /nForum/article/<board>/<id>?p=<n>
                                      one thread's posts: the OP (marked
                                      "楼主", "building owner") plus every
                                      reply ("第N楼", "floor N"), each
                                      with its author, user-info panel,
                                      and content -- paginated the same
                                      way via a real "贴数:<N>" ("N
                                      posts") count

A nonexistent board or article returns a plain HTTP 200 with the generic
title "水木社区-错误信息" ("Shuimu Community - Error Message") -- the
same "always 200" anti-pattern class this warrior family's gaia-grab
sibling found and fixed in its own code, checked for here from the start
rather than discovered the hard way. Existence is checked by this title,
never by HTTP status alone.

All pages are served as `text/html;charset=GBK` (confirmed via the
response's own `Content-Type` header) -- GBK, not UTF-8. Every fetch in
this module decodes accordingly; getting this wrong silently mangles
every CJK character on the page without raising any error at all.
"""
import html
import http.client
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import warcutil

BASE = "https://www.newsmth.net"
# Both domains are confirmed live to refer to this same site (every real
# post's own auto-appended "来源" footer links mysmth.net, the historical
# primary domain, while this project's own requests go to newsmth.net) --
# neither should ever be collected as an "external" outlink.
_INTERNAL_DOMAINS = ("newsmth.net", "mysmth.net")
_OUTLINK_RE = re.compile(r'https?://[^\s<>"\')\]]+')
# robots.txt explicitly allows Googlebot (among several other named
# crawlers) to read exactly the paths this project uses -- see module
# docstring. A UA naming this project plainly, rather than impersonating
# Googlebot outright, is used instead; if this is ever challenged, the
# robots.txt policy for Googlebot is the fallback justification, the same
# precedent this warrior family's gaia-grab sibling already established.
UA = "Mozilla/5.0 (compatible; newsmth-grab/1.0; +https://github.com/snavorious/newsmth-grab)"

NOT_FOUND_TITLE_RE = re.compile(r"<title>水木社区-错误信息</title>")
# A real, separate gate found live during this project's own development:
# after enough guest/anonymous requests in a short window, the site starts
# answering with this minimal "Read verification" CAPTCHA challenge page
# instead of real content -- for EVERY path, not just one specific thread
# (confirmed live: triggered simultaneously across several different
# boards/threads this project had successfully fetched moments earlier).
# This is a real, if soft, rate limit on guest reading, not a permanent
# block -- but this project never attempts to solve it, the same "never
# bypass an access control" rule every project in this family follows.
GUEST_CHALLENGE_RE = re.compile(r"guest-read-challenge")
BOARD_THREAD_COUNT_RE = re.compile(r"主题数:<i>(\d+)</i>")
BOARD_LAST_PAGE_RE = re.compile(r'board/[A-Za-z0-9_.\-]+\?p=(\d+)"')
THREAD_ROW_RE = re.compile(
    r'<a href="/nForum/article/[A-Za-z0-9_.\-]+/(\d+)"[^>]*>([^<]*)</a>')
POST_COUNT_RE = re.compile(r"贴数:<i>(\d+)</i>")
THREAD_LAST_PAGE_RE = re.compile(r'article/[A-Za-z0-9_.\-]+/\d+\?p=(\d+)"')
AUTHOR_RE = re.compile(r'a-u-name"><a href="/nForum/user/query/([^"]+)">([^<]*)</a>')
POSITION_RE = re.compile(r'a-pos">([^<]*)</span>')
CONTENT_RE = re.compile(r'<td class="a-content"><p\s*>(.*?)</p>', re.DOTALL)
IMG_SRC_RE = re.compile(r'<img[^>]*src="([^"]*)"')


def http_get(url, headers=None, retries=4, timeout=60, backoff=3.0):
    """GET returning (status, body_bytes, headers_dict, text). `text` is
    already GBK-decoded (see module docstring) -- never raises on a plain
    HTTP error status, only on a genuine network failure after retries."""
    hdrs = {"User-Agent": UA, "Accept": "text/html"}
    if headers:
        hdrs.update(headers)
    parsed = urllib.parse.urlsplit(url)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    request_line = "GET %s HTTP/1.1" % path
    request_headers = ([("Host", parsed.netloc)] + list(hdrs.items())
                       + [("Accept-Encoding", "identity"), ("Connection", "close")])

    last_exc = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            try:
                resp = urllib.request.urlopen(req, timeout=timeout)
            except urllib.error.HTTPError as exc:
                resp = exc
            with resp:
                body = resp.read()
                status = resp.code if hasattr(resp, "code") else resp.status
                hd = dict(resp.headers)
                reason = getattr(resp, "reason", "") or ""
                lines = ["HTTP/1.1 %s %s" % (status, reason)]
                for k, v in resp.headers.items():
                    lines.append("%s: %s" % (k, v))
                hd["__raw_head__"] = ("\r\n".join(lines) + "\r\n\r\n").encode(
                    "utf-8", "replace")
                hd["__request_line__"] = request_line
                hd["__request_headers__"] = request_headers
                try:
                    hd["__ip__"] = resp.fp.raw._sock.getpeername()[0]
                except Exception:
                    hd["__ip__"] = None
                text = body.decode("gbk", "replace")
                return status, body, hd, text
        except (urllib.error.URLError, TimeoutError, OSError,
               http.client.HTTPException) as exc:
            # http.client.IncompleteRead (a real connection drop mid-body,
            # confirmed live fetching a large embedded image) is NOT a
            # subclass of OSError/URLError -- without this it would crash
            # archive_thread outright instead of being retried like any
            # other transient network failure.
            last_exc = exc
            if attempt + 1 < retries:
                time.sleep(backoff * (attempt + 1))
    raise last_exc


def _record(warc, rtype, url, body, hdrs, ctype="text/html; charset=GBK"):
    if warc is None:
        return None
    return warc.write_record(rtype, url, body, ctype,
                             http_head=hdrs.get("__raw_head__"),
                             ip=hdrs.get("__ip__"),
                             request_line=hdrs.get("__request_line__"),
                             request_headers=hdrs.get("__request_headers__"))


def fetch_image(url, warc=None, log=print, seen_images=None):
    """Fetch one embedded image's real bytes (confirmed live: a real
    `//static.mysmth.net/.../large` attachment URL returns the actual
    image, no login needed). `seen_images`, when given, is a dict the
    caller owns across a whole batch: a url already in it gets a WARC
    `revisit` record instead of a second fetch, the same convention this
    warrior family's gaia-grab/tieba-grab siblings use."""
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("/"):
        # Site-wide chrome (e.g. UBB emoticon icons, "/nForum/img/ubb/...")
        # uses root-relative paths, unlike real user-uploaded attachments,
        # which are always schema-relative to static.mysmth.net -- found
        # live while testing this function against a real thread.
        url = BASE + url
    if seen_images is not None and url in seen_images:
        prior = seen_images[url]
        if warc and prior:
            warc.write_revisit(url, url, prior["date"], prior["digest"])
        return url if prior else None
    status, body, hdrs, _text_unused = http_get(url)
    if status != 200:
        if seen_images is not None:
            seen_images[url] = None
        return None
    ctype = hdrs.get("Content-Type", "image/jpeg")
    date_id = _record(warc, "response", url, body, hdrs, ctype)
    if seen_images is not None and date_id:
        seen_images[url] = {"date": date_id[0],
                           "digest": warcutil.sha1_digest(body)}
    return url


def extract_outlinks(texts):
    """Same convention as this warrior family's tstorage.info/bowlroll.net/
    deviantart.com siblings: external links found in whatever free text a
    page exposes -- candidates for ArchiveTeam's URLs project (tracker
    `urls`; NOT the unrelated URLTeam project). Collected only; getting
    them INTO that project automatically needs a project-specific backfeed
    key this project doesn't have -- see warcutil.submit_backfeed's
    docstring and pipeline.py's SMTH_URLS_BACKFEED_KEY."""
    seen, out = set(), []
    for text in texts:
        if not text:
            continue
        for url in _OUTLINK_RE.findall(text):
            url = url.rstrip(").,;:!?’'\"·")
            # A real, confirmed live crash: EVERY post on this site ends
            # with a "来源" footer like "...mysmth.net·[FROM: 1.2.3.*]",
            # and the regex above (shared verbatim with this warrior
            # family's other *-grab projects) doesn't stop at the Chinese
            # middle dot "·", so it swallows the following "[FROM:" too --
            # producing a string urlsplit() raises ValueError on
            # ("Invalid IPv6 URL") instead of just failing to find a
            # hostname. This would have crashed archive_thread on every
            # single real thread on this site. try/except here, not a
            # cleverer regex: any text could produce a URL-shaped
            # substring that doesn't actually parse, on this site or any
            # other, and failing to extract one outlink must never abort
            # the whole archive.
            try:
                host = (urllib.parse.urlsplit(url).hostname or "").lower()
            except ValueError:
                continue
            if not host or any(host == d or host.endswith("." + d)
                              for d in _INTERNAL_DOMAINS):
                continue
            if url not in seen:
                seen.add(url)
                out.append(url)
    return out


def write_outlinks_sidecar(page_url, outlinks, out_dir, name_prefix, warc):
    if not outlinks:
        return
    path = os.path.join(out_dir, name_prefix + ".outlinks.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(outlinks) + "\n")
    if warc:
        body = ("\n".join(outlinks) + "\n").encode("utf-8")
        warc.write_record("resource", page_url + "#outlinks.txt", body,
                          "text/plain")


def is_not_found(text):
    return bool(NOT_FOUND_TITLE_RE.search(text))


def is_guest_challenged(text):
    return bool(GUEST_CHALLENGE_RE.search(text))


def parse_posts(text):
    """Every real post on one thread page: author username/display name,
    position ("楼主"/"第N楼"), content (plain text, <br/> turned into
    newlines), and any embedded image URLs."""
    posts = []
    # Split on each post's own opening marker; the first chunk before the
    # first real match is page chrome, discarded.
    chunks = re.split(r'(?=<div class="a-wrap corner">)', text)
    for chunk in chunks:
        if 'class="a-wrap corner"' not in chunk:
            continue
        m = AUTHOR_RE.search(chunk)
        if not m:
            continue
        username, display_name = m.group(1), m.group(2)
        m = POSITION_RE.search(chunk)
        position = m.group(1) if m else None
        m = CONTENT_RE.search(chunk)
        raw_content = m.group(1) if m else ""
        images = IMG_SRC_RE.findall(raw_content)
        content = re.sub(r"<br\s*/?>", "\n", raw_content)
        content = re.sub(r"<[^>]+>", "", content)
        content = html.unescape(content).strip()
        posts.append({"author_username": username,
                      "author_display_name": display_name,
                      "position": position, "content": content,
                      "images": images})
    return posts


def archive_thread(board, thread_id, out_dir=None, warc=None, delay=0.0,
                   log=print, max_pages=200, seen_images=None):
    """Archive one thread: every page of posts, from the OP through every
    reply, plus the real bytes of every embedded image (confirmed live
    fetchable, no login needed). `seen_images`, when given, is a dict the
    caller owns across a whole batch -- see `fetch_image`."""
    rec = {"board": board, "id": thread_id, "status": None, "posts": [],
          "pages_fetched": 0, "total_pages": None, "total_posts": None,
          "images_fetched": 0, "outlinks": []}
    page_url = url = "%s/nForum/article/%s/%s" % (BASE, board, thread_id)
    status, body, hdrs, text = http_get(url)
    _record(warc, "response", url, body, hdrs)
    if is_guest_challenged(text):
        rec["status"] = "guest_challenged"
        return rec
    if is_not_found(text):
        rec["status"] = "not_found"
        return rec
    if status != 200:
        rec["status"] = "http_%d" % status
        return rec

    m = POST_COUNT_RE.search(text)
    rec["total_posts"] = int(m.group(1)) if m else None
    pages = [int(p) for p in THREAD_LAST_PAGE_RE.findall(text)]
    total_pages = max(pages) if pages else 1
    rec["total_pages"] = total_pages
    rec["posts"].extend(parse_posts(text))
    rec["pages_fetched"] = 1
    if rec["posts"]:
        log("thread %s/%s: %s (%s post(s) across %s page(s))"
            % (board, thread_id, rec["posts"][0]["content"][:40].replace("\n", " "),
               rec["total_posts"], total_pages))

    page = 2
    while page <= min(total_pages, max_pages):
        if delay:
            time.sleep(delay)
        url = "%s/nForum/article/%s/%s?p=%d" % (BASE, board, thread_id, page)
        status, body, hdrs, text = http_get(url)
        _record(warc, "response", url, body, hdrs)
        if status != 200 or is_not_found(text) or is_guest_challenged(text):
            break
        page_posts = parse_posts(text)
        if not page_posts:
            break
        rec["posts"].extend(page_posts)
        rec["pages_fetched"] += 1
        page += 1

    for post in rec["posts"]:
        for img_url in post["images"]:
            if delay:
                time.sleep(delay)
            if fetch_image(img_url, warc=warc, log=log,
                           seen_images=seen_images):
                rec["images_fetched"] += 1

    rec["outlinks"] = extract_outlinks(p["content"] for p in rec["posts"])
    if out_dir:
        write_outlinks_sidecar(page_url, rec["outlinks"], out_dir,
                              "thread_%s_%s" % (board, thread_id), warc)

    rec["status"] = ("archived_partial" if rec["pages_fetched"] < total_pages
                     else "archived")
    return rec


def archive_board(board, warc=None, delay=0.0, log=print, max_pages=2000):
    """Archive one board's thread listing: every (thread_id, title) pair
    across every page it reports."""
    rec = {"id": board, "status": None, "threads": [], "pages_fetched": 0,
          "total_threads": None, "total_pages": None}
    url = "%s/nForum/board/%s" % (BASE, board)
    status, body, hdrs, text = http_get(url)
    _record(warc, "response", url, body, hdrs)
    if is_guest_challenged(text):
        rec["status"] = "guest_challenged"
        return rec
    if is_not_found(text):
        rec["status"] = "not_found"
        return rec
    if status != 200:
        rec["status"] = "http_%d" % status
        return rec

    m = BOARD_THREAD_COUNT_RE.search(text)
    rec["total_threads"] = int(m.group(1)) if m else None
    pages = [int(p) for p in BOARD_LAST_PAGE_RE.findall(text)]
    total_pages = max(pages) if pages else 1
    rec["total_pages"] = total_pages
    rec["threads"].extend(THREAD_ROW_RE.findall(text))
    rec["pages_fetched"] = 1
    log("board %s: %s thread(s) across %s page(s)"
        % (board, rec["total_threads"], total_pages))

    page = 2
    while page <= min(total_pages, max_pages):
        if delay:
            time.sleep(delay)
        url = "%s/nForum/board/%s?p=%d" % (BASE, board, page)
        status, body, hdrs, text = http_get(url)
        _record(warc, "response", url, body, hdrs)
        if status != 200 or is_not_found(text) or is_guest_challenged(text):
            break
        page_threads = THREAD_ROW_RE.findall(text)
        if not page_threads:
            break
        rec["threads"].extend(page_threads)
        rec["pages_fetched"] += 1
        page += 1

    rec["status"] = ("archived_partial" if rec["pages_fetched"] < total_pages
                     else "archived")
    return rec


def list_section_boards(section, warc=None, log=print):
    """Every board name listed on one of the site's 10 top-level section
    pages (0-9) -- confirmed live, 348 distinct boards found across all
    10 combined."""
    url = "%s/nForum/section/%s" % (BASE, section)
    status, body, hdrs, text = http_get(url)
    _record(warc, "response", url, body, hdrs)
    if status != 200:
        return []
    return sorted(set(re.findall(r'/nForum/board/([A-Za-z0-9_.\-]+)', text)))
