# Repository Contribution Instructions

## Tests are required for function changes

- Every new function or method must have an automated test that exercises its
  behavior.
- Every modified function or method must have an added or updated test that
  covers the changed behavior. A test may exercise the function directly or
  through the public behavior that calls it.
- Tests must assert observable results, including relevant edge cases and
  failure behavior. Merely importing or calling a function is not sufficient.
- Keep tests in `tests/`. When behavior depends on desktop services, system
  state, or external programs, isolate it with fixtures, fakes, or a Docker
  integration test rather than relying on the developer's host.
- Do not leave a function change untested because it is difficult to test.
  Refactor for testability or cover it through an integration test.

Run the focused tests for the changed behavior. Before release, run the full
Docker suite:

```bash
bash tests/run-docker-tests.sh
```
