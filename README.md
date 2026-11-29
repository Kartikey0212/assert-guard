# assert-guard

A coding agent that can't make a test pass will sometimes change the test instead: delete the assertion, loosen `== 3` to `> 0`, or slap a skip on it. CI goes green and nobody notices.

`assert_guard.py` reads a git diff and fails if any **existing** assertion in a test file was removed or changed, or if a test got skipped. New tests and new assertions are always fine. A human looks at the flagged lines and approves them.

One file, standard library only, under 50 lines.

## Try it

```bash
git diff -U0 origin/main...HEAD | python3 assert_guard.py
```

```
tests/test_cart.py:3: test skipped: @pytest.mark.skip
tests/test_cart.py:2: assertion removed or changed: assert total([1, 2]) == 3

2 change(s) to existing tests. A human should approve these.
```

Exit code is 1 when something is flagged, 0 otherwise.

## In CI

Copy `assert_guard.py` and [`.github/workflows/assert-guard.yml`](.github/workflows/assert-guard.yml) into your repo. When the check fails, review the lines it printed and add the `tests-approved` label to the PR.

## What it catches

- Removed or edited lines with `assert...`, `expect(`, `verify(`, `assertThat`, `.should` (Python, JS/TS, Java, most others)
- Added skips: `@pytest.mark.skip`/`xfail`, `pytest.skip(`, `.skip(`/`.only(`, `xit(`, `@Disabled`, `@Ignore`, `t.Skip(`
- Whole test files deleted

Only test files count: paths under `test/`, `tests/`, `spec/`, `__tests__/`, or names like `test_*.py`, `*_test.go`, `*.test.ts`, `*Test.java`.

## What it doesn't

It's a tripwire, not a proof. Moving an assertion into a helper, or changing the expected value in a fixture file, gets past it. It also flags harmless edits like reformatting an assert, which is the price of being simple. Treat a pass as "nothing obvious changed", and still read the test diff.

## Tests

```bash
python3 test_assert_guard.py
```

---

By [Kartikey Nigam](https://kartikey-nigam.github.io). MIT licence.
