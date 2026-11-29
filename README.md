# assert-guard

A coding agent that can't make a test pass will sometimes change the test instead: delete the assertion, loosen `== 3` to `> 0`, or slap a skip on it. CI goes green and nobody notices.

`assert_guard.py` reads a git diff and fails if any **existing** assertion in a test file was removed or changed, or if a test got skipped or disabled. New tests and new assertions are always fine. A human looks at the flagged lines and approves them.

One file, standard library only, about 60 lines.

## Try it

```bash
git diff origin/main...HEAD | python3 assert_guard.py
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

| Change | Example | Languages |
|---|---|---|
| Assertion removed or edited | `assert x == 3` to `assert x > 0` | `assert*` (any case), `expect(`, `verify(`, `.should`, Go `t.Error`/`t.Fatal`, `require.` |
| Test disabled or renamed | `def test_total` to `def _test_total`, `@Test` removed | pytest, JUnit, Go `func Test`, Jest/Mocha `it(`/`test(` |
| Test skipped | `@pytest.mark.skip` added | `skip`/`xfail`, `.skip(`/`.only(`, `xit(`, `@Disabled`, `@Ignore`, `t.Skip(` |
| Snapshot changed | Jest `.snap` file edited | Jest (flagged once per file) |
| Test file deleted | `rm tests/test_cart.py` | all of the above |

Only test files count: paths under `test/`, `tests/`, `spec/`, `__tests__/`, `__snapshots__/`, or names like `test_*.py`, `tests.py`, `*_test.go`, `*.test.ts`, `*Test.java`, `*Tests.cs`. Removed comment lines are ignored.

Tested on Python, JavaScript, Java, Go and C# examples. Other languages work when they use one of the patterns above.

## What it doesn't

It's a tripwire, not a proof. Moving an assertion into a helper, changing an expected value in a fixture file, or loosening test config (coverage thresholds, ignored paths) gets past it. It also flags harmless edits like reformatting an assert, which is the price of being simple. Treat a pass as "nothing obvious changed", and still read the test diff.

## Tests

```bash
python3 test_assert_guard.py
```

---

By [Kartikey Nigam](https://kartikey-nigam.github.io). MIT licence.
