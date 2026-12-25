from unittest import TestCase

from ops.mainland import RUNS, check, template


class ReleaseCheck(TestCase):
    def setUp(self):
        self.env = dict(HOSTS="test.example.org", MAMA_REVISION="a" * 40, MAMA_ROUTING="test")
        self.report = template()
        self.report.update(host=self.env["HOSTS"], revision="a" * 40, routing="test")
        for item in self.report["reviews"]:
            self.report["reviews"][item] = {"approved": True, "reference": "test approval"}
        for key, row in self.report["runs"].items():
            row.update(
                time="2026-01-01T12:30:00+08:00",
                province="test",
                device="test",
                client="test",
                evidence=key,
                mainland_cellular_no_proxy=True,
            )
            row["steps"] = dict.fromkeys(row["steps"], "通过")

    def test_binding(self):
        check(self.report, self.env)
        for field in (*self.env, "PHOTO_ENDPOINT", "PHOTO_BUCKET"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(self.report, {**self.env, field: "b" * 40})
        self.report["reviews"]["运营主体"]["approved"] = False
        with self.assertRaises(ValueError):
            check(self.report, self.env)

    def test_incomplete(self):
        self.assertEqual(len(RUNS), 12)
        for change in (
            {"steps": {"首页": "通过"}},
            {"mainland_cellular_no_proxy": False},
            {"evidence": RUNS[0]},
            {"time": "2026-01-01"},
            {"client": ""},
        ):
            runs = self.report["runs"]
            with self.subTest(change=change), self.assertRaises(ValueError):
                check(
                    {**self.report, "runs": {**runs, RUNS[-1]: {**runs[RUNS[-1]], **change}}},
                    self.env,
                )
        del self.report["runs"][RUNS[0]]
        with self.assertRaises(ValueError):
            check(self.report, self.env)
