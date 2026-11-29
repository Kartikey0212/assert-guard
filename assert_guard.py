"""
Fail CI when a change deletes or edits an assertion, or disables a test.

    git diff origin/main...HEAD | python3 assert_guard.py

Exit 0: no existing assertion was touched.
Exit 1: something needs a human to look at it. The lines are printed.

New tests and new assertions are always fine. The point is that a coding
agent (or a tired human) can't quietly weaken the old ones to turn CI green.
"""
import re
import sys

TEST_FILE = re.compile(r"(^|/)(tests?|spec|__tests__|__snapshots__)/|(_test|_spec|\.test|\.spec|Tests?)\.\w+$"
                       r"|(^|/)(test_[^/]+|tests?\.py)$|\.snap$")
ASSERTION = re.compile(r"(?i:\bassert\w*\b)|\bexpect\s*\(|\bverify\s*\(|\.should\b|\bt\.(Error|Fatal)\w*\(|\brequire\.\w+\(")
TEST_DECL = re.compile(r"^(async\s+)?def test_|@Test\b|^func Test\w*\(|^(it|test)\s*\(")
SKIP = re.compile(r"@pytest\.mark\.(skip|xfail)|pytest\.skip\(|\.(skip|only)\(|\bx(it|describe|test)\(|@Disabled|@Ignore|t\.Skip\(")
COMMENT = ("#", "//", "/*", "*")
HUNK = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)")


def check(diff):
    problems, path, in_header, old_line, new_line = [], None, False, 0, 0
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path, in_header = line.split(" b/", 1)[-1], True
        elif (m := HUNK.match(line)):
            old_line, new_line, in_header = int(m[1]), int(m[2]), False
        elif in_header or not path or not TEST_FILE.search(path):
            continue
        elif line.startswith(" "):                # context line, only there without -U0
            old_line, new_line = old_line + 1, new_line + 1
        elif line.startswith("-"):
            code = line[1:].strip()
            if path.endswith(".snap"):
                if not any(p.startswith(path + ":") for p in problems):
                    problems.append(f"{path}:{old_line}: snapshot changed (expected output edited)")
            elif not code.startswith(COMMENT):
                if ASSERTION.search(code):
                    problems.append(f"{path}:{old_line}: assertion removed or changed: {code}")
                elif TEST_DECL.search(code):
                    problems.append(f"{path}:{old_line}: test removed or disabled: {code}")
            old_line += 1
        elif line.startswith("+"):
            code = line[1:].strip()
            if not code.startswith(COMMENT) and SKIP.search(code):
                problems.append(f"{path}:{new_line}: test skipped: {code}")
            new_line += 1
    return problems


if __name__ == "__main__":
    found = check(sys.stdin.read())
    for p in found:
        print(p)
    if found:
        print(f"\n{len(found)} change(s) to existing tests. A human should approve these.")
    sys.exit(1 if found else 0)
