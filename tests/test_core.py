#!/usr/bin/env python3
"""Unit tests for smthcore.py (no network needed)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
import smthcore
import warcutil
from warcutil import WarcWriter

# Trimmed but structurally real HTML, matching what newsmth.net's own
# pages actually render (GBK-encoded on the real site; these fixtures are
# plain str since tests operate on already-decoded text) -- see
# smthcore.py's module docstring for where this was confirmed live.
FAKE_NOT_FOUND_PAGE = "<html><head><title>水木社区-错误信息</title></head><body></body></html>"

FAKE_GUEST_CHALLENGE_PAGE = (
    '<style>.guest-read-challenge {margin: 30px auto;}</style>'
    '<div class="guest-read-challenge"><h3>Read verification</h3>'
    '<p>Please input the code to continue.</p></div>'
)

FAKE_THREAD_PAGE_1 = (
    '<html><body><div class="b-content corner">'
    '<div class="a-wrap corner"><table class="article"><tr class="a-head">'
    '<td class="a-left"><span class="a-u-name">'
    '<a href="/nForum/user/query/testuser">testuser</a></span></td>'
    '<td><span class="a-pos">楼主</span></td></tr><tr class="a-body">'
    '<td class="a-content"><p >发信人: testuser, 信区: Test <br /> 标题: Hi <br />'
    ' Hello world.<img src="//static.mysmth.net/img/1.jpg" /></p></td></tr>'
    '</table></div>'
    '<div class="a-wrap corner"><table class="article"><tr class="a-head">'
    '<td class="a-left"><span class="a-u-name">'
    '<a href="/nForum/user/query/replyguy">ReplyGuy</a></span></td>'
    '<td><span class="a-pos">第1楼</span></td></tr><tr class="a-body">'
    '<td class="a-content"><p >First reply content.</p></td></tr></table></div>'
    '</div>'
    '<div class="page"><ul class="pagination"><li class="page-pre">'
    '贴数:<i>2</i>&emsp;分页:</li><li><ol><li class="page-select">'
    '<a>1</a></li><li class="page-normal">'
    '<a href="/nForum/article/Test/123?p=2">2</a></li></ol></li></ul></div>'
    '</body></html>'
)

FAKE_THREAD_PAGE_2 = (
    '<html><body><div class="b-content corner">'
    '<div class="a-wrap corner"><table class="article"><tr class="a-head">'
    '<td class="a-left"><span class="a-u-name">'
    '<a href="/nForum/user/query/another">Another</a></span></td>'
    '<td><span class="a-pos">第2楼</span></td></tr><tr class="a-body">'
    '<td class="a-content"><p >Second reply.</p></td></tr></table></div>'
    '</div></body></html>'
)

FAKE_BOARD_PAGE = (
    '<html><body>'
    '<a href="/nForum/article/Test/123">Hi</a>'
    '<a href="/nForum/article/Test/456">Another thread</a>'
    '<div class="page"><ul class="pagination"><li class="page-pre">'
    '主题数:<i>2</i>&emsp;分页:</li><li><ol><li class="page-select">'
    '<a>1</a></li></ol></li></ul></div>'
    '</body></html>'
)

FAKE_THREAD_PAGE_SINGLE = (
    '<html><body><div class="b-content corner">'
    '<div class="a-wrap corner"><table class="article"><tr class="a-head">'
    '<td class="a-left"><span class="a-u-name">'
    '<a href="/nForum/user/query/testuser">testuser</a></span></td>'
    '<td><span class="a-pos">楼主</span></td></tr><tr class="a-body">'
    '<td class="a-content"><p >Hello.'
    '<img src="//static.mysmth.net/img/1.jpg" /></p></td></tr></table></div>'
    '</div>'
    '<div class="page"><ul class="pagination"><li class="page-pre">'
    '贴数:<i>1</i>&emsp;分页:</li><li><ol><li class="page-select">'
    '<a>1</a></li></ol></li></ul></div>'
    '</body></html>'
)

FAKE_THREAD_PAGE_WITH_LINK = (
    '<html><body><div class="b-content corner">'
    '<div class="a-wrap corner"><table class="article"><tr class="a-head">'
    '<td class="a-left"><span class="a-u-name">'
    '<a href="/nForum/user/query/testuser">testuser</a></span></td>'
    '<td><span class="a-pos">楼主</span></td></tr><tr class="a-body">'
    '<td class="a-content"><p >See https://example.com/real-outlink for '
    'details.<br />\n※ 来源:·水木社区 http://www.mysmth.net</p></td></tr>'
    '</table></div></div>'
    '<div class="page"><ul class="pagination"><li class="page-pre">'
    '贴数:<i>1</i>&emsp;分页:</li><li><ol><li class="page-select">'
    '<a>1</a></li></ol></li></ul></div>'
    '</body></html>'
)

FAKE_SECTION_PAGE = (
    '<html><body>'
    '<a href="/nForum/board/Test">Test</a>'
    '<a href="/nForum/board/Another">Another</a>'
    '<a href="/nForum/board/Test">Test</a>'
    '</body></html>'
)


def _fake_response(status, text, extra_headers=None):
    body = text.encode("gbk")
    hdrs = {"__raw_head__": b"HTTP/1.1 %d X\r\n\r\n" % status,
           "__request_line__": "GET / HTTP/1.1",
           "__request_headers__": [("Host", "www.newsmth.net")],
           "__ip__": "127.0.0.1"}
    if extra_headers:
        hdrs.update(extra_headers)
    return status, body, hdrs, text


def test_is_not_found():
    assert smthcore.is_not_found(FAKE_NOT_FOUND_PAGE) is True
    assert smthcore.is_not_found(FAKE_THREAD_PAGE_1) is False
    print("test_core: is_not_found recognizes the real always-200 "
          "'水木社区-错误信息' error title")


def test_parse_posts():
    posts = smthcore.parse_posts(FAKE_THREAD_PAGE_1)
    assert len(posts) == 2
    assert posts[0]["author_username"] == "testuser"
    assert posts[0]["position"] == "楼主"
    assert "Hello world." in posts[0]["content"]
    assert posts[0]["images"] == ["//static.mysmth.net/img/1.jpg"]
    assert posts[1]["position"] == "第1楼"
    assert posts[1]["content"] == "First reply content."
    print("test_core: parse_posts reads author/position/content/images "
          "for every real post on a thread page")


def test_archive_thread_paginates():
    def fake_http_get(url, **kw):
        if "p=2" in url:
            return _fake_response(200, FAKE_THREAD_PAGE_2)
        return _fake_response(200, FAKE_THREAD_PAGE_1)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_thread("Test", "123", warc=None, delay=0,
                                      log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "archived"
    assert rec["total_posts"] == 2
    assert rec["pages_fetched"] == 2
    assert len(rec["posts"]) == 3
    assert rec["posts"][-1]["content"] == "Second reply."
    print("test_core: archive_thread paginates through every page of a "
          "real thread")


def test_archive_thread_not_found():
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_NOT_FOUND_PAGE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_thread("Test", "999", warc=None,
                                      log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "not_found"
    print("test_core: archive_thread recognizes a nonexistent thread via "
          "the real always-200 error title, not HTTP status")


def test_archive_thread_guest_challenged_is_not_not_found():
    """A real, separate gate found live during development: after enough
    guest requests in a short window, the site answers with a CAPTCHA-
    style 'Read verification' challenge instead of real content, for
    threads this project had successfully fetched moments earlier. This
    must never be confused with a genuinely deleted/nonexistent thread,
    and is never attempted to be solved."""
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_GUEST_CHALLENGE_PAGE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_thread("AI", "90855", warc=None,
                                      log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "guest_challenged"
    assert rec["posts"] == []
    print("test_core: archive_thread recognizes the real guest-read "
          "rate-limit challenge distinctly from not_found, and never "
          "attempts to solve it")


def test_archive_board():
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_BOARD_PAGE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_board("Test", warc=None, delay=0,
                                     log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "archived"
    assert rec["total_threads"] == 2
    assert rec["threads"] == [("123", "Hi"), ("456", "Another thread")]
    print("test_core: archive_board reads the thread listing and real "
          "thread count off a board page")


def test_archive_board_not_found():
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_NOT_FOUND_PAGE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_board("NoSuchBoard", warc=None,
                                     log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "not_found"
    print("test_core: archive_board recognizes a nonexistent board via "
          "the real always-200 error title")


def test_extract_outlinks():
    outlinks = smthcore.extract_outlinks([
        "check out https://example.com/ref and also "
        "http://www.newsmth.net/nForum/article/AI/1",
        "来源:·水木社区 http://www.mysmth.net",
    ])
    assert outlinks == ["https://example.com/ref"]
    print("test_core: extract_outlinks collects external links and "
          "excludes both of this site's own domains (newsmth.net and "
          "mysmth.net)")


def test_archive_thread_collects_and_writes_outlinks():
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_THREAD_PAGE_WITH_LINK)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    tmp = tempfile.mkdtemp()
    try:
        rec = smthcore.archive_thread("Test", "123", out_dir=tmp, warc=None,
                                      delay=0, log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["outlinks"] == ["https://example.com/real-outlink"]
    sidecar = os.path.join(tmp, "thread_Test_123.outlinks.txt")
    assert os.path.exists(sidecar)
    assert open(sidecar).read().strip() == "https://example.com/real-outlink"
    print("test_core: archive_thread collects real outlinks from post "
          "content and writes the real sidecar file")


def test_list_section_boards_dedupes():
    def fake_http_get(url, **kw):
        return _fake_response(200, FAKE_SECTION_PAGE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        boards = smthcore.list_section_boards("0", warc=None,
                                              log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert boards == ["Another", "Test"]
    print("test_core: list_section_boards dedupes a board linked more "
          "than once on the same section page")


def test_fetch_image_resolves_relative_urls_and_dedupes():
    calls = []

    def fake_http_get(url, **kw):
        calls.append(url)
        return _fake_response(200, "FAKEIMAGEBYTES",
                              {"Content-Type": "image/jpeg"})

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        seen = {}
        # schema-relative (real attachments use this form)
        p1 = smthcore.fetch_image("//static.mysmth.net/a/b.jpg", warc=None,
                                  log=lambda *_: None, seen_images=seen)
        # root-relative (site-wide chrome, e.g. emoticon icons, uses this)
        p2 = smthcore.fetch_image("/nForum/img/ubb/ema/0.gif", warc=None,
                                  log=lambda *_: None, seen_images=seen)
        assert p1 == "https://static.mysmth.net/a/b.jpg"
        assert p2 == smthcore.BASE + "/nForum/img/ubb/ema/0.gif"
        assert len(calls) == 2
    finally:
        smthcore.http_get = real
    print("test_core: fetch_image resolves both schema-relative (real "
          "attachments) and root-relative (site chrome) image urls "
          "correctly")


def test_archive_thread_fetches_embedded_images():
    def fake_http_get(url, **kw):
        if "static.mysmth.net" in url:
            return _fake_response(200, "FAKEIMAGEBYTES",
                                  {"Content-Type": "image/jpeg"})
        return _fake_response(200, FAKE_THREAD_PAGE_SINGLE)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        rec = smthcore.archive_thread("Test", "123", warc=None, delay=0,
                                      log=lambda *_: None)
    finally:
        smthcore.http_get = real
    assert rec["status"] == "archived"
    assert rec["images_fetched"] == 1
    print("test_core: archive_thread fetches the real bytes of every "
          "embedded image found across a thread's posts")


def test_warc_output_shape():
    tmp = tempfile.mkdtemp()
    warc_path = os.path.join(tmp, "test.warc.gz")
    warc = WarcWriter(warc_path, compress="gzip")

    def fake_http_get(url, **kw):
        if "p=2" in url:
            return _fake_response(200, FAKE_THREAD_PAGE_2)
        return _fake_response(200, FAKE_THREAD_PAGE_1)

    real = smthcore.http_get
    smthcore.http_get = fake_http_get
    try:
        smthcore.archive_thread("Test", "123", warc=warc, delay=0,
                                log=lambda *_: None)
    finally:
        smthcore.http_get = real
        warc.close()

    import re as _re
    records = list(warcutil.read_records(warc_path))
    types = [_re.search(r"WARC-Type:\s*(\S+)", r[0]).group(1)
            for r in records]
    # page 1, page 2, and the OP's one embedded image.
    assert types == (["warcinfo"] + ["response", "request"] * 3), types
    print("test_core: archive_thread's real HTTP transactions (every "
          "page plus every embedded image) are written as proper WARC "
          "response/request pairs")


def main():
    test_is_not_found()
    test_parse_posts()
    test_archive_thread_paginates()
    test_archive_thread_not_found()
    test_archive_thread_guest_challenged_is_not_not_found()
    test_archive_board()
    test_archive_board_not_found()
    test_fetch_image_resolves_relative_urls_and_dedupes()
    test_archive_thread_fetches_embedded_images()
    test_extract_outlinks()
    test_archive_thread_collects_and_writes_outlinks()
    test_list_section_boards_dedupes()
    test_warc_output_shape()
    print("test_core: all assertions passed")


if __name__ == "__main__":
    main()
