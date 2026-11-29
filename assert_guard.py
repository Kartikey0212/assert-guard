"""
Fail CI when a change deletes or edits an assertion, or skips a test.

    git diff -U0 origin/main...HEAD | python3 assert_guard.py

Exit 0: no existing assertion was touched.
Exit 1: something needs a human to look at it. The lines are printed.

New tests and new assertions are always fine. The point is that a coding
agent (or a tired human) can't quietly weaken the old ones to turn CI green.
"""
import re
import sys

TEST_FILE = re.compile(r"(^|/)(tests?|spec|__tests__)/|(_test|_spec|\.test|\.spec|Test)\.\w+$|(^|/)test_[^/]+$")
ASSERTION = re.compile(r"\bassert\w*\b|\bexpect\s*\(|\bverify\s*\(|\.should\b|\bassertThat\b")
SKIP = re.compile(r"@pytest\.mark\.(skip|xfail)|pytest\.skip\(|\.(skip|only)\(|\bx(it|describe|test)\(|@Disabled|@Ignore|t\.Skip\(")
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
        elif line.startswith("-"):
            if ASSERTION.search(line):
                problems.append(f"{path}:{old_line}: assertion removed or changed: {line[1:].strip()}")
            old_line += 1
        elif line.startswith("+"):
            if SKIP.search(line):
                problems.append(f"{path}:{new_line}: test skipped: {line[1:].strip()}")
            new_line += 1
    return problems


if __name__ == "__main__":
    found = check(sys.stdin.read())
    for p in found:
        print(p)
    if found:
        print(f"\n{len(found)} change(s) to existing tests. A human should approve these.")
    sys.exit(1 if found else 0)
