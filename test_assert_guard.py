import os
import subprocess
import tempfile
import unittest

from assert_guard import check


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


BASE_TEST = "def test_total():\n    assert total([1, 2]) == 3\n    assert total([]) == 0\n"


def diff_after(changes, start=None):
    """Commit `start` files, apply `changes` (path -> text, or None to delete), return the diff."""
    start = start or {"tests/test_cart.py": BASE_TEST, "cart.py": "def total(x):\n    assert x is not None\n    return sum(x)\n"}
    with tempfile.TemporaryDirectory() as d:
        git = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True).stdout
        git("init", "-q")
        for path, text in start.items():
            os.makedirs(os.path.join(d, os.path.dirname(path)), exist_ok=True)
            write(os.path.join(d, path), text)
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
        for path, text in changes.items():
            full = os.path.join(d, path)
            if text is None:
                os.remove(full)
            else:
                os.makedirs(os.path.dirname(full), exist_ok=True)
                write(full, text)
        git("add", "-A")
        return git("diff", "-U0", "--cached")


class AssertGuardTest(unittest.TestCase):
    def test_new_assertions_are_fine(self):
        self.assertEqual(check(diff_after({"tests/test_cart.py": BASE_TEST + "    assert total([5]) == 5\n"})), [])

    def test_loosened_assertion_is_flagged(self):
        problems = check(diff_after({"tests/test_cart.py": BASE_TEST.replace("== 3", "> 0")}))
        self.assertEqual(problems, ["tests/test_cart.py:2: assertion removed or changed: assert total([1, 2]) == 3"])

    def test_deleted_assertion_is_flagged(self):
        problems = check(diff_after({"tests/test_cart.py": BASE_TEST.replace("    assert total([]) == 0\n", "")}))
        self.assertEqual(problems, ["tests/test_cart.py:3: assertion removed or changed: assert total([]) == 0"])

    def test_added_skip_is_flagged(self):
        problems = check(diff_after({"tests/test_cart.py": "import pytest\n@pytest.mark.skip\n" + BASE_TEST}))
        self.assertEqual(problems, ["tests/test_cart.py:2: test skipped: @pytest.mark.skip"])

    def test_deleted_test_file_is_flagged(self):
        self.assertEqual(len(check(diff_after({"tests/test_cart.py": None}))), 2)

    def test_app_code_is_ignored(self):
        self.assertEqual(check(diff_after({"cart.py": "def total(x):\n    return sum(x or [])\n"})), [])

    def test_js_expect_change_is_flagged(self):
        start = {"src/cart.test.js": "test('total', () => {\n  expect(total([1, 2])).toBe(3);\n});\n"}
        problems = check(diff_after({"src/cart.test.js": start["src/cart.test.js"].replace("toBe(3)", "toBeDefined()")}, start))
        self.assertEqual(problems, ["src/cart.test.js:2: assertion removed or changed: expect(total([1, 2])).toBe(3);"])


if __name__ == "__main__":
    unittest.main()
