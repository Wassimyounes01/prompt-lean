import json
import subprocess
import sys
import unittest

from prompt_lean import build, compare
from prompt_lean.__main__ import demo


def case(key="a", old=True, new=True):
    return {"id": key, "before": {"tokens": 120, "passed": old},
            "after": {"tokens": 90, "passed": new}}


class PromptTests(unittest.TestCase):
    def test_context_and_scope(self):
        result = build(demo())
        self.assertEqual(result["included"], ["rules", "task", "ledger", "rows"])
        self.assertEqual(result["omitted"], {"example": "budget", "translation": "not requested"})
        self.assertEqual(result["used"], len(result["prompt"].encode()))
        self.assertEqual(result["saved"], 159)

    def test_dependency_order(self):
        data = demo()
        data["blocks"][2]["needs"] = ["rules"]
        data["required"] = ["rows"]
        self.assertEqual(build(data)["included"][:3], ["rules", "ledger", "rows"])

    def test_custom_tokenizer_sees_delimiters(self):
        result = build(dict(demo(), budget=4), count=lambda s: len(s.split("\n\n")))
        self.assertEqual(result["used"], 4)
        self.assertEqual(result["units"], "custom")

    def test_priority_and_skip(self):
        spec = demo()
        spec["optional"].append("translation")
        spec["blocks"][-1]["text"] = "OK"
        self.assertEqual(build(spec)["included"][-1], "translation")

    def test_unicode_exact_boundary(self):
        data = dict(demo(), budget=4, required=["rules"], optional=[])
        data["blocks"][0]["text"] = "🌿"
        self.assertEqual(build(data)["used"], 4)
        with self.assertRaises(ValueError):
            build(dict(data, budget=3))

    def test_overflow(self):
        with self.assertRaisesRegex(ValueError, "required content"):
            build(dict(demo(), budget=186))

    def test_bad_manifest(self):
        for keys in ({"required": []}, {"required": ["x"]}, {"optional": ["rules"]},
                     {"optional": ["task", "task"]}, {"budget": True}, {"typo": 1}):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                build(dict(demo(), **keys))

    def test_bad_blocks(self):
        for mutation in ({"id": "rows"}, {"needs": ["rules"]}, {"needs": ["rows"]},
                         {"needs": ["x"]}, {"need": []}, {"text": "  "}):
            spec = demo()
            spec["blocks"][0].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                build(spec)

    def test_reject_regression_even_if_total_increases(self):
        result = compare([case("a", True, False), case("b", False), case("c", False)])
        self.assertEqual(result["lost"], ["a"])
        self.assertFalse(result["accepted"])

    def test_no_gain(self):
        row = case()
        row["after"]["tokens"] = 120
        self.assertFalse(compare([row])["accepted"])
        self.assertFalse(compare([case("b", False, False)])["accepted"])

    def test_incomplete_records(self):
        for pairs in ([], [case(), case()], [dict(case(), after=None)],
                      [case(old=1)], [dict(case(), before={"passed": True, "tokens": 0})]):
            with self.assertRaises(ValueError):
                compare(pairs)

    def test_cli_stream(self):
        args = [sys.executable, "-B", "-m", "prompt_lean", "build", "-", "--text"]
        proc = subprocess.run(args, input=json.dumps(demo()).encode(), capture_output=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, build(demo())["prompt"].encode())
        for text in (b'{"budget":5,"budget":4}', b"null"):
            proc = subprocess.run(args, input=text, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(proc.stdout)

    def test_cli_rejects_regression(self):
        proc = subprocess.run([sys.executable, "-B", "-m", "prompt_lean", "compare", "-"],
                              input=json.dumps([case(new=False)]).encode(), capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)["lost"], ["a"])
