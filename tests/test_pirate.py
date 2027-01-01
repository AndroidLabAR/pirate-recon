"""Offline tests with mocked HTTP. Run: python3 -m unittest discover -s tests -v"""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pirate_recon import cli  # noqa: E402
from pirate_recon.catalog import ENDPOINTS, build_body, posted_within  # noqa: E402
from pirate_recon.client import Client, LimitReached, NotFound, PirateError  # noqa: E402
from pirate_recon.normalize import normalize_rows, transcript_text  # noqa: E402
from pirate_recon.store import Store, utc_day_start  # noqa: E402


def envelope(output, status=200):
    return json.dumps({"runId": "r1", "provider": "sft", "status": "COMPLETED",
                       "output": output, "providerResponse": {"httpStatus": status}})


class FakeTransport:
    def __init__(self, handler):
        self.handler = handler
        self.requests = []

    def __call__(self, method, url, headers, payload):
        body = json.loads(payload) if payload else None
        self.requests.append((method, url, headers, body))
        return self.handler(body)


def default_handler(body):
    ep = body["endpoint"]
    inp = body["input"]["body"]
    if ep.endswith("/search") and "tiktok" in ep:
        return 200, {}, envelope({"videos": [
            {"id": "1", "url": "https://www.tiktok.com/@chef/video/1", "author": {"handle": "chef"},
             "text": "Stop buying meal prep containers", "views": 500000, "likes": 20000, "comments": 300},
            {"id": "2", "url": "https://www.tiktok.com/@fit/video/2", "author": {"handle": "fit"},
             "text": "How to meal prep in 1 hour", "views": 90000, "likes": 3000, "comments": 40}]})
    if ep.endswith("/search") and "youtube" in ep:
        return 200, {}, envelope({"videos": [
            {"id": "abc", "url": "https://www.youtube.com/watch?v=abc", "title": "I tried meal prep for 30 days",
             "channel": {"name": "Cook", "handle": "@cook"}, "views": 250000}]})
    if ep == "/free/reddit/search":
        return 200, {}, envelope({"posts": [
            {"id": "p1", "url": "https://www.reddit.com/r/MealPrepSunday/comments/p1/x/", "title": "Is meal prep worth it?",
             "subreddit": "MealPrepSunday", "author": "u1", "likes": 420, "comments": 80},
            {"id": "p2", "permalink": "/r/EatCheap/comments/p2/y/", "title": "Switched from takeout",
             "subreddit": "EatCheap", "likes": 90}]})
    if ep.endswith("/transcript"):
        return 200, {}, envelope({"videoId": "1", "text": "Stop buying meal prep containers. Here is why. More text.",
                                  "segments": [{"startMs": 0, "durationMs": 2000, "text": "Stop buying"}]})
    if ep.endswith("/comments"):
        return 200, {}, envelope({"comments": [
            {"id": "c1", "author": "a", "text": "Does anyone know a cheaper alternative to these containers?", "likes": 12},
            {"id": "c2", "author": "b", "text": "nice", "likes": 1},
            {"id": "c3", "author": "c", "text": "I switched from this brand because the lids kept leaking everywhere", "likes": 30}]})
    if ep in ("/free/tiktok/profile",):
        return 200, {}, envelope({"handle": inp.get("handle"), "displayName": "Chef", "followers": 100000, "posts": 50})
    if ep == "/free/tiktok/videos":
        return 200, {}, envelope({"videos": [
            {"id": str(i), "views": v, "likes": v // 20, "comments": v // 200}
            for i, v in enumerate([10000, 12000, 9000, 11000, 80000, 9500])]})
    if ep == "/free/youtube/channel":
        return 200, {}, envelope({"handle": "@cook", "followers": 5000, "posts": 120})
    if ep == "/free/youtube/channel-videos":
        return 200, {}, envelope({"videos": [{"id": "x", "views": 1000, "likes": 50}] * 6})
    if ep == "/free/reddit/user":
        return 200, {}, envelope({"handle": "u1", "postKarma": 100, "commentKarma": 300})
    return 200, {}, envelope({"id": "z", "url": "https://example.com/z", "title": "detail", "views": 5})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "t.db")
        self._env = dict(os.environ)
        os.environ["MONID_KEY"] = "test-key"
        os.environ.pop("MONID_KEY_2", None)
        os.environ.pop("DEBUG", None)
        self.transport = FakeTransport(default_handler)
        self._orig = Client._http

        def fake_http(client, method, url, headers, payload, timeout=60):
            return self.transport(method, url, headers, payload)
        Client._http = fake_http

    def tearDown(self):
        Client._http = self._orig
        os.environ.clear()
        os.environ.update(self._env)
        self.tmp.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--db", self.db, *args] if args[0] not in () else list(args))
        return code, out.getvalue(), err.getvalue()


class TestCatalog(unittest.TestCase):
    def test_all_17_endpoints(self):
        self.assertEqual(len(ENDPOINTS), 17)

    def test_wire_names(self):
        self.assertEqual(build_body("/free/tiktok/search", {"query": "x", "sort": "views", "limit": 50}),
                         {"query": "x", "sortBy": "most-liked", "limit": 20})
        self.assertEqual(build_body("/free/youtube/channel", {"handle": "@a"}), {"channel": "@a"})
        self.assertEqual(build_body("/free/reddit/comments", {"post": "u", "limit": 99}), {"post": "u", "limit": 25})
        self.assertEqual(build_body("/free/tiktok/comments", {"video": "u", "limit": 99})["limit"], 20)

    def test_posted_within(self):
        self.assertEqual(posted_within("tiktok", 30), "this-month")
        self.assertEqual(posted_within("tiktok", 7), "this-week")
        self.assertEqual(posted_within("reddit", 90), "this-year")
        self.assertIsNone(posted_within("youtube", 30))

    def test_param_override(self):
        os.environ["PIRATE_PARAM_MAP"] = json.dumps({"/free/reddit/user": {"handle": "user"}})
        try:
            self.assertEqual(build_body("/free/reddit/user", {"handle": "spez"}), {"user": "spez"})
        finally:
            os.environ.pop("PIRATE_PARAM_MAP")


class TestNormalize(unittest.TestCase):
    def test_rows_shapes(self):
        self.assertEqual(len(normalize_rows({"data": {"items": [{"id": 1}]}})), 1)
        self.assertEqual(len(normalize_rows([{"id": 1}, {"id": 2}])), 2)
        r = normalize_rows({"posts": [{"permalink": "/r/a/comments/1/", "score": "1.2K", "author": {"name": "z"}}]}, "reddit")[0]
        self.assertEqual(r["url"], "https://www.reddit.com/r/a/comments/1/")
        self.assertEqual(r["likes"], 1200)
        self.assertEqual(r["author"], "z")

    def test_transcript(self):
        self.assertEqual(transcript_text({"segments": [{"text": "a"}, {"text": "b"}]}), "a b")
        self.assertEqual(transcript_text({"transcript": "hello"}), "hello")


class TestClient(Base):
    def test_request_shape_and_cache(self):
        store = Store(self.db)
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        out = c.call("/free/tiktok/search", {"query": "meal prep"})
        self.assertEqual(len(out["videos"]), 2)
        method, url, headers, body = self.transport.requests[0]
        self.assertEqual(method, "POST")
        self.assertEqual(url, "https://api.monid.ai/v1/run")
        self.assertEqual(headers["Authorization"], "Bearer k")
        self.assertEqual(body, {"provider": "sft", "endpoint": "/free/tiktok/search", "maxCost": 0,
                                "input": {"body": {"query": "meal prep"}}})
        c.call("/free/tiktok/search", {"query": "meal prep"})
        self.assertEqual(len(self.transport.requests), 1)
        self.assertEqual(c.cache_hits, 1)
        self.assertEqual(store.usage()["day"], 1)

    def test_404_not_counted(self):
        self.transport.handler = lambda b: (404, {}, json.dumps({"message": "Nothing was found"}))
        store = Store(self.db)
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        with self.assertRaises(NotFound):
            c.call("/free/youtube/comments", {"video": "x"})
        self.assertEqual(store.usage()["day"], 0)
        self.assertEqual(store.usage()["uncounted_today"], 1)

    def test_provider_404_inside_200(self):
        self.transport.handler = lambda b: (200, {}, envelope(None, status=404))
        store = Store(self.db)
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        with self.assertRaises(NotFound):
            c.call("/free/youtube/transcript", {"video": "x"})
        self.assertEqual(store.usage()["day"], 0)

    def test_hourly_limit(self):
        store = Store(self.db)
        for i in range(50):
            store.record_call("/free/tiktok/search", "search", "key1")
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        with self.assertRaises(LimitReached):
            c.call("/free/tiktok/search", {"query": "q"})
        self.assertEqual(len(self.transport.requests), 0)

    def test_daily_resets_at_utc_midnight(self):
        store = Store(self.db)
        yesterday = utc_day_start() - 7200
        for i in range(200):
            store.db.execute("insert into calls(ts, endpoint, category, key_label, counted) values(?,?,?,?,1)",
                             (yesterday, "/free/tiktok/search", "search", "key1"))
        store.db.commit()
        self.assertEqual(store.usage()["day"], 0)
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        c.call("/free/tiktok/search", {"query": "q"})
        self.assertEqual(len(self.transport.requests), 1)

    def test_category_budget(self):
        store = Store(self.db)
        now = time.time()
        for i in range(40):
            store.db.execute("insert into calls(ts, endpoint, category, key_label, counted) values(?,?,?,?,1)",
                             (max(now - 7200 * 0, utc_day_start() + 1), "/free/tiktok/transcript", "transcript", "key1"))
        # spread outside the last hour but inside today if possible
        store.db.execute("update calls set ts=?", (utc_day_start() + 1,))
        store.db.commit()
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        with self.assertRaises(LimitReached):
            c.call("/free/tiktok/transcript", {"video": "v"})

    def test_429(self):
        self.transport.handler = lambda b: (429, {"Retry-After": "65"}, json.dumps({"errorCode": "RATE_LIMITED"}))
        store = Store(self.db)
        c = Client(store, keys=[("key1", "k")])
        c.transport = self.transport
        with self.assertRaises(LimitReached):
            c.call("/free/tiktok/search", {"query": "q"})
        self.assertEqual(store.usage()["day"], 0)

    def test_missing_key(self):
        store = Store(self.db)
        c = Client(store, keys=[])
        with self.assertRaises(PirateError):
            c.call("/free/tiktok/search", {"query": "q"})

    def test_second_key_fallback(self):
        def handler(b):
            return default_handler(b)
        calls = {"n": 0}

        def h(b):
            calls["n"] += 1
            if calls["n"] == 1:
                return 429, {"retry-after": "5"}, "{}"
            return default_handler(b)
        self.transport.handler = h
        store = Store(self.db)
        c = Client(store, keys=[("key1", "k1"), ("key2", "k2")])
        c.transport = self.transport
        c.call("/free/tiktok/search", {"query": "q"})
        self.assertEqual(self.transport.requests[1][2]["Authorization"], "Bearer k2")


class TestCommands(Base):
    def test_help_every_command(self):
        for cmd in ["plan", "recon", "hooks", "matrix", "objections", "gap", "vet", "poach", "mentions",
                    "diff", "export", "search", "profile", "posts", "post", "comments", "transcript",
                    "raw", "endpoints", "cache"]:
            with self.subTest(cmd=cmd):
                with self.assertRaises(SystemExit) as cm:
                    with redirect_stdout(io.StringIO()):
                        cli.main([cmd, "--help"])
                self.assertEqual(cm.exception.code, 0)

    def test_full_workflow(self):
        code, out, err = self.run_cli("plan")
        self.assertEqual(code, 0)
        self.assertIn("120", out)
        code, out, err = self.run_cli("recon", "meal prep", "--top", "5")
        self.assertEqual(code, 0, err)
        self.assertIn("@chef", out)
        self.assertIn("r/MealPrepSunday", out)
        code, out, err = self.run_cli("hooks", "meal prep", "--top", "3")
        self.assertEqual(code, 0, err)
        self.assertIn("provocation", out)
        code, out, err = self.run_cli("matrix")
        self.assertEqual(code, 0, err)
        self.assertIn("provocation", out)
        code, out, err = self.run_cli("objections", "meal prep")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("gap", "meal prep", "--posts", "2")
        self.assertEqual(code, 0, err)
        self.assertIn("alternative", out)
        code, out, err = self.run_cli("vet", "--handle", "chef", "--plat", "tiktok")
        self.assertEqual(code, 0, err)
        self.assertIn("وسيط", out)
        code, out, err = self.run_cli("vet", "--handle", "cook", "--plat", "youtube")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("vet", "--handle", "u1", "--plat", "reddit")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("poach", "competitor")
        self.assertEqual(code, 0, err)
        self.assertIn("switched", out)
        code, out, err = self.run_cli("mentions", "brand")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("mentions", "brand", "--refresh")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("diff", "brand")
        self.assertEqual(code, 0, err)
        self.assertIn("brand:", out)
        for what in ["hooks", "objections", "terrain", "gaps", "poach", "vet", "mentions", "snapshots"]:
            code, out, err = self.run_cli("export", "--what", what)
            self.assertEqual(code, 0, err)
            self.assertTrue(out.strip(), what)
        code, out, err = self.run_cli("export", "--what", "hooks", "--format", "json")
        self.assertIsInstance(json.loads(out), list)

    def test_raw_commands_cover_every_endpoint(self):
        cases = [
            ("search", "tiktok", "x"), ("search", "reddit", "x"), ("search", "youtube", "x"),
            ("profile", "tiktok", "chef"), ("profile", "reddit", "u1"), ("profile", "youtube", "@cook"),
            ("posts", "tiktok", "chef"), ("posts", "reddit", "SaaS"), ("posts", "youtube", "@cook"),
            ("post", "tiktok", "https://t/1"), ("post", "reddit", "https://r/1"), ("post", "youtube", "abc"),
            ("comments", "tiktok", "https://t/1"), ("comments", "reddit", "https://r/1"), ("comments", "youtube", "abc"),
            ("transcript", "tiktok", "https://t/1"), ("transcript", "youtube", "abc"),
        ]
        seen = set()
        for cmd, plat, target in cases:
            code, out, err = self.run_cli(cmd, plat, target, "--json")
            self.assertEqual(code, 0, f"{cmd} {plat}: {err}")
        for _, _, _, body in self.transport.requests:
            seen.add(body["endpoint"])
        self.assertEqual(seen, set(ENDPOINTS))
        code, out, err = self.run_cli("raw", "/free/reddit/user", "--param", "username=spez")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.transport.requests[-1][3]["input"]["body"], {"username": "spez"})

    def test_transcript_cached_and_reddit_has_none(self):
        self.run_cli("transcript", "youtube", "abc")
        self.run_cli("transcript", "youtube", "abc")
        self.assertEqual(len(self.transport.requests), 1)
        code, out, err = self.run_cli("transcript", "reddit", "x")
        self.assertEqual(code, 2)
        self.assertIn("transcript", err)

    def test_no_key_message(self):
        os.environ.pop("MONID_KEY")
        code, out, err = self.run_cli("recon", "x")
        self.assertEqual(code, 2)
        self.assertIn("MONID_KEY", err)

    def test_bad_export_choice(self):
        with self.assertRaises(SystemExit):
            with redirect_stderr(io.StringIO()):
                cli.main(["export", "--what", "nope"])


if __name__ == "__main__":
    unittest.main()
