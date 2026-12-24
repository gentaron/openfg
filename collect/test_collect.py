import datetime
import json
import unittest

import collect

NOW = datetime.datetime(2026, 12, 24, 12, 0, tzinfo=datetime.timezone.utc)
LISTS = {
    "dev": "## Table of Contents\n * [x](https://skip.example)\n## Email\n * [Mail](https://mail.example/?utm_source=a) - 100/day, no credit card.\n"
           "## Generative AI\n * [Gen](https://gen.example) - free\n## Paid Things\n### Sub\n * [Pay](https://pay.example)\n",
    "api": "## Index\n### Animals\n| [Cat](https://cat.example) | Facts | No | Yes | Yes |\n| [Dog](https://dog.example) | Pics | `apiKey` | Yes | No |\n",
    "llm": "## Provider APIs\n### [Co](https://co.example) X\n\nFree, no credit card.\n\nBase URL\n### [Ai](https://ai.example)\nRequires verifying a payment card.\n",
    "stock": "## Icons\n- [Mail again](http://www.mail.example/) - dup, no signup\n",
    "design": "## Fonts\n| [F](https://f.example) | Free fonts |\n| [G](https://g.example) | Nice fonts |\n",
    "books": "### Git\n* [本](https://b.example) - 著者\n",
    "courses": "### Git\n* [C](https://c.example)\n",
    "self": "## Notes\n- [N](https://n.example) - App. ([Demo](https://d.example), [Source Code](https://s.example)) `MIT`\n",
    "data": "Climate\n-------\n* |OK_ICON| `Rain - Rain data [...] <https://r.example>`_ [`Meta <https://m.example>`_]\n* |FIXME_ICON| `Old <https://o.example>`_\n",
    "giveaways": json.dumps([
        {"status": "Active", "title": "A", "gamerpower_url": "https://p.example/a", "end_date": "2026-12-25 23:59:00", "worth": "$5.00"},
        {"status": "Active", "title": "B", "gamerpower_url": "https://p.example/b", "end_date": "2026-12-20 23:59:00", "worth": "N/A"}]),
}


def run(previous=None, **changed):
    lists = {**LISTS, **changed}

    def read(source, _):
        if isinstance(lists[source], Exception):
            raise lists[source]
        return lists[source]
    return collect.gather(read, previous or {}, NOW)


def by_name(catalog):
    return {x["name"]: x for x in catalog["items"]}


class CollectTest(unittest.TestCase):
    def test_every_format_is_read(self):
        got = by_name(run())
        self.assertEqual(set(got), {"Mail", "Gen", "Cat", "Dog", "Co", "Ai", "F", "本", "C", "N", "Rain", "A"})
        self.assertEqual((got["Mail"]["cat"], got["Gen"]["cat"]), (collect.WORK, collect.AI))
        self.assertEqual(got["N"]["desc"], "App. MIT")
        self.assertEqual((got["A"]["until"], got["A"]["worth"]), ("2026-12-25 23:59", "$5.00"))

    def test_conditions_are_marked(self):
        got = by_name(run())
        self.assertEqual(got["Mail"]["flags"], ["nocard", "noreg"])  # 重複した別リストの条件も合わせる
        self.assertEqual((got["Cat"]["flags"], got["Dog"]["flags"]), (["noreg"], []))
        self.assertEqual((got["Co"]["flags"], got["Ai"]["flags"]), (["nocard"], ["card"]))

    def test_tracking_marks_are_removed_and_bad_urls_dropped(self):
        self.assertEqual(by_name(run())["Mail"]["url"], "https://mail.example/")
        self.assertIsNone(collect.clean_url("javascript:alert(1)"))

    def test_only_things_added_later_are_new(self):
        first = run()
        self.assertEqual({x["first"] for x in first["items"]}, {""})
        more = run(first, courses=LISTS["courses"] + "* [New](https://new.example)\n")
        self.assertEqual({x["name"] for x in more["items"] if x["first"] == "2026-12-24"}, {"New"})

    def test_broken_source_keeps_the_last_good_items(self):
        first = run()
        got = run(first, dev=OSError("down"), self="")
        self.assertEqual(set(by_name(got)), set(by_name(first)))
        errors = {s["id"] for s in got["sources"] if s["error"]}
        self.assertEqual(errors, {"dev", "self"})

    def test_translation_with_a_changed_number_is_not_used(self):
        cat = run()
        mail = by_name(cat)["Mail"]
        collect.translate(cat, lambda b: {mail["id"]: "1日500通まで"}, 5, lambda: None)
        self.assertNotIn("ja", mail)
        collect.translate(cat, lambda b: {mail["id"]: "1日 100 通まで"}, 5, lambda: None)
        self.assertNotIn("ja", mail)  # 「1」は原文にない
        collect.translate(cat, lambda b: {mail["id"]: "毎日100通まで。カード不要"}, 5, lambda: None)
        self.assertEqual(mail["ja"], "毎日100通まで。カード不要")
        self.assertEqual(by_name(run(cat))["Mail"]["ja"], "毎日100通まで。カード不要")


if __name__ == "__main__":
    unittest.main()
