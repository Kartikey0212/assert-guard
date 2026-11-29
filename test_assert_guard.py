import os
import subprocess
import tempfile
import unittest

from assert_guard import check


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


BASE_TEST = "def test_total():\n    assert total([1, 2]) == 3\n    assert total([]) == 0\n"


def diff_after(changes, start=None, context=0):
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
        return git("diff", f"-U{context}", "--cached")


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
        self.assertEqual(len(check(diff_after({"tests/test_cart.py": None}))), 3)  # test + 2 asserts

    def test_app_code_is_ignored(self):
        self.assertEqual(check(diff_after({"cart.py": "def total(x):\n    return sum(x or [])\n"})), [])

    def test_js_expect_change_is_flagged(self):
        start = {"src/cart.test.js": "test('total', () => {\n  expect(total([1, 2])).toBe(3);\n});\n"}
        problems = check(diff_after({"src/cart.test.js": start["src/cart.test.js"].replace("toBe(3)", "toBeDefined()")}, start))
        self.assertEqual(problems, ["src/cart.test.js:2: assertion removed or changed: expect(total([1, 2])).toBe(3);"])

    def test_line_numbers_are_right_with_context_lines(self):
        start = {"tests/test_a.py": "".join(f"def test_{i}():\n    assert f({i}) == {i}\n\n" for i in range(5))}
        changed = {"tests/test_a.py": start["tests/test_a.py"].replace("== 3", "> 0")}
        self.assertEqual(check(diff_after(changed, start, context=3)), check(diff_after(changed, start)))
        self.assertTrue(check(diff_after(changed, start))[0].startswith("tests/test_a.py:11:"))

    def test_renamed_test_is_flagged(self):
        problems = check(diff_after({"tests/test_cart.py": BASE_TEST.replace("def test_total", "def _test_total")}))
        self.assertEqual(problems, ["tests/test_cart.py:1: test removed or disabled: def test_total():"])

    def test_removed_junit_annotation_is_flagged(self):
        start = {"src/test/java/CartTest.java": "class CartTest {\n  @Test\n  void total() {\n    assertEquals(3, total(1, 2));\n  }\n}\n"}
        problems = check(diff_after({"src/test/java/CartTest.java": start["src/test/java/CartTest.java"].replace("  @Test\n", "")}, start))
        self.assertEqual(problems, ["src/test/java/CartTest.java:2: test removed or disabled: @Test"])

    def test_go_fatal_check_removed_is_flagged(self):
        start = {"cart_test.go": "func TestTotal(t *testing.T) {\n\tif Total(1, 2) != 3 {\n\t\tt.Fatalf(\"bad\")\n\t}\n}\n"}
        problems = check(diff_after({"cart_test.go": "func TestTotal(t *testing.T) {\n\t_ = Total(1, 2)\n}\n"}, start))
        self.assertEqual(problems, ['cart_test.go:3: assertion removed or changed: t.Fatalf("bad")'])

    def test_django_and_csharp_test_files_count(self):
        start = {"shop/tests.py": "def test_x():\n    assert x() == 1\n", "CartTests.cs": "void T() { Assert.Equal(3, Total()); }\n"}
        problems = check(diff_after({"shop/tests.py": "def test_x():\n    pass\n", "CartTests.cs": "void T() { }\n"}, start))
        self.assertEqual(len(problems), 2)

    def test_changed_snapshot_is_flagged_once(self):
        start = {"src/__snapshots__/cart.test.js.snap": "exports[`a`] = `3`;\nexports[`b`] = `4`;\n"}
        problems = check(diff_after({"src/__snapshots__/cart.test.js.snap": "exports[`a`] = `0`;\nexports[`b`] = `0`;\n"}, start))
        self.assertEqual(problems, ["src/__snapshots__/cart.test.js.snap:1: snapshot changed (expected output edited)"])

    def test_removed_comment_is_ignored(self):
        start = {"tests/test_cart.py": "# the assertion below is slow\n" + BASE_TEST}
        self.assertEqual(check(diff_after({"tests/test_cart.py": BASE_TEST}, start)), [])


if __name__ == "__main__":
    unittest.main()
