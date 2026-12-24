import datetime
import io
import json
import unittest
import urllib.error
from unittest import mock

import ai
import collect

NOW = datetime.datetime(2026, 12, 24, 12, 0, tzinfo=datetime.timezone.utc)


def thing(name, **more):
    x = collect.item("dev", name, "https://%s.example/" % name, more.pop("desc", "Free tool with 100 runs"), "Test")
    return {**x, "first": "", **more}


class Fake:
    """決まった答えを順に返すモデル。"""
    on, used, error, calls = True, {"fake"}, "", 0

    def __init__(self, *answers):
        self.answers = list(answers)

    def ask(self, system, rows):
        answer = self.answers.pop(0) if self.answers else None
        return answer(rows) if callable(answer) else answer


class BrainTest(unittest.TestCase):
    def brain(self, *results):
        results = list(results)

        def call(key, model, system, text):
            self.seen.append(model)
            r = results.pop(0)
            if isinstance(r, Exception):
                raise r
            return r
        self.seen = []
        b = ai.Brain({"GROQ_API_KEY": "k"}, sleep=lambda s: None)
        b.models = [(call, "k", m) for m in ("a", "b")]
        return b

    def test_without_a_key_it_is_off(self):
        self.assertFalse(ai.Brain({"GROQ_API_KEY": ""}).on)
        self.assertEqual([m[2] for m in ai.Brain({"GEMINI_API_KEY": "k"}).models], list(ai.GEMINI))

    def test_a_failing_model_hands_over_and_a_bad_key_is_not_retried(self):
        error = urllib.error.HTTPError("u", 401, "", {}, io.BytesIO(b'{"error": {"code": "invalid_api_key"}}'))
        b = self.brain(error, '{"ok": 1}', '{"ok": 2}')
        with mock.patch("builtins.print"):
            self.assertEqual((b.ask("s", []), b.ask("s", [])), ({"ok": 1}, {"ok": 2}))
        self.assertEqual(self.seen, ["a", "b", "b"])
        self.assertIn("invalid_api_key", b.error)

    def test_daily_limit_and_total_failure_return_none(self):
        b = self.brain("not json", "[]")
        with mock.patch("builtins.print"):
            self.assertIsNone(b.ask("s", []))
        b.calls = ai.MAX_CALLS
        self.assertIsNone(b.ask("s", []))


class WorkTest(unittest.TestCase):
    def test_news_accepts_only_given_ids_known_shelves_and_true_numbers(self):
        found = [thing(n) for n in ("good", "shelf", "number")]
        ids = [x["id"] for x in found]
        answer = {"items": [{"id": ids[0], "cat": collect.DEV, "ja": "100回まで使える道具"}, {"id": ids[1], "cat": "変な棚", "ja": "便利な道具"},
                            {"id": ids[2], "cat": collect.DEV, "ja": "999回まで使える"}, {"id": "zzz", "cat": collect.DEV, "ja": "知らない品"}, 5]}
        catalog = {"items": [], "sources": []}
        with mock.patch("builtins.print"):
            ai.news(catalog, {}, Fake(answer), NOW, lambda now: found)
        self.assertEqual([(x["name"], x["first"], x["ja"]) for x in catalog["items"]], [("good", "2026-12-24", "100回まで使える道具")])

    def test_news_is_capped_and_never_offers_shady_tools(self):
        found = [thing("t%d" % i) for i in range(12)] + [thing("trawl", desc="Scraper that bypasses any captcha")]
        asked = []

        def greedy(rows):
            asked.extend(r["name"] for r in rows)
            return {"items": [{"id": r["id"], "cat": collect.DEV, "ja": "便利な道具"} for r in rows]}
        catalog = {"items": [], "sources": []}
        with mock.patch("builtins.print"):
            ai.news(catalog, {}, Fake(greedy), NOW, lambda now: found)
        self.assertEqual(len(catalog["items"]), ai.NEWS_PER_BATCH)
        self.assertNotIn("trawl", asked)

    def test_news_survives_a_dead_source_and_expires(self):
        def down(now):
            raise OSError("down")
        previous = {"items": [{**thing("recent"), "src": "news", "rule": ai.NEWS_RULE, "first": "2026-12-01"}, {**thing("old"), "src": "news", "rule": ai.NEWS_RULE, "first": "2026-10-01"},
                              {**thing("loose"), "src": "news", "first": "2026-12-20"}]}
        catalog = {"items": [], "sources": []}
        with mock.patch("builtins.print"):
            ai.news(catalog, previous, Fake(), NOW, down)
        self.assertEqual([x["name"] for x in catalog["items"]], ["recent"])
        self.assertEqual(catalog["sources"][0]["error"], "OSError")

    def test_today_skips_dead_pages_and_does_not_repeat(self):
        items = [thing("t%d" % i, first="2026-12-23") for i in range(9)]
        catalog = {"items": items}
        pick_all = lambda rows: {"picks": [{"id": r["id"], "why": "すぐ使えて便利"} for r in rows]}
        ai.today(catalog, {}, Fake(pick_all), NOW, lambda url: "t3" not in url)
        first = {p["id"] for p in catalog["today"]["picks"]}
        self.assertEqual(len(first), 6)
        self.assertNotIn(items[3]["id"], first)
        again = {"items": items}
        ai.today(again, catalog, Fake(pick_all), NOW, lambda url: True)
        self.assertFalse(first & {p["id"] for p in again["today"]["picks"]})
        ai.today(again, catalog, Fake(None), NOW)
        self.assertEqual(again["today"], catalog["today"])

    def test_translation_with_a_changed_number_is_not_used(self):
        a, b = thing("a"), thing("b")
        self.assertEqual(ai.translate({"items": [a, b]}, Fake({a["id"]: "100回まで無料", b["id"]: "500回まで無料"})), (1, 1))
        self.assertEqual((a["ja"], "ja" in b), ("100回まで無料", False))

    def test_a_broken_job_does_not_stop_the_update(self):
        catalog = {"items": [thing("a")], "sources": []}
        with mock.patch("builtins.print"), mock.patch.object(ai, "news", side_effect=KeyError("x")):
            ai.work(catalog, {}, {}, NOW)
        self.assertEqual((len(catalog["items"]), catalog["ai"]["on"]), (1, False))

    def test_newcomers_need_a_license(self):
        def get(url, headers=()):
            if "github" in url:
                return {"items": [{"name": n, "html_url": "https://github.com/x/" + n, "description": "d", "license": lic}
                                  for n, lic in (("ok", {"spdx_id": "MIT"}), ("no", None), ("odd", {"spdx_id": "NOASSERTION"}))]}
            return {"hits": [{"title": "Show HN: Tool – does it", "url": "https://tool.example", "story_text": "<p>Free"}, {"title": "Show HN: x", "url": None}]}
        self.assertEqual([x["name"] for x in ai.newcomers(NOW, get)], ["ok", "Tool"])


if __name__ == "__main__":
    unittest.main()
