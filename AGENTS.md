# AGENTS.md

A minimal, typed Python CLI template: Typer CLI → side-effect-free core, with a DevSecOps
toolchain around it. People copy this repository to start projects, so prefer small, generic,
well-understood solutions over features.

This file is an index. Procedures and rationale live in `docs/`; follow the links when a task
touches that area.

## Commands

```shell
make install-deps-dev                                   # set up .venv from uv.lock
uv run --locked pytest --no-cov tests/test_core.py      # focused feedback
make fix                                                # Ruff fixes and formatting
make ci-test                                            # full Python gate; run before finishing
make ci-test-docs                                       # after editing any Markdown
```

Run `make help` for the rest. Always go through `uv run --locked` or a Make target; never `pip
install` into `.venv`.

## Invariants

Do not break these without an explicit request.

- **Core is pure.** [core.py](src/template_python/core.py) has no I/O, environment, logging, or
  Typer imports. It returns values or raises specific exceptions; the CLI turns those into output
  and exit codes.
- **Importing the package has no side effects.** Settings load once, in the callback in
  [cli.py](src/template_python/cli.py). Commands read them from `ctx.obj`. Library modules only
  obtain named loggers.
- **Output contract.** Results go to stdout; logs and errors go to stderr. Invalid input or
  settings exit with code 2. `--version` works even with invalid settings.
- **Secrets are `SecretStr`**, so `config`, `repr`, and tracebacks never reveal them.
- **`uv.lock` is authoritative.** Regenerate it with `uv lock`; never edit it by hand and never
  drop `--locked` to make a command pass.
- **CI calls Make targets.** Do not reimplement a check inside a workflow.
- **Everything external is pinned**: Actions by commit SHA with a version comment, images by tag
  and digest. Workflows get minimal `permissions`, and publishing workflows use no cache.
- **Do not weaken a gate** (coverage, lint rules, warnings as errors, scanners) to get a pass.

## What to change together

| Change | Also update | Verify with |
| --- | --- | --- |
| Core behavior or a command | Matching test in [tests/](tests/) | `make ci-test` |
| A setting | [settings.py](src/template_python/settings.py), [.env.template](.env.template), [configuration reference](docs/development.md#configuration) | `make ci-test ci-test-docs` |
| A dependency | `pyproject.toml` and `uv.lock` together | `make ci-test audit test-lowest` |
| Supported Python versions | `requires-python`, classifiers, Ruff and mypy targets, `LOWEST_PYTHON`, the [test.yaml](.github/workflows/test.yaml) matrix, docs | `make ci-test test-lowest` |
| A CI job name | Required checks in [main.json](.github/rulesets/main.json); `needs` of `test gate` | `make lint` |
| `Dockerfile` or [tools/compose.yml](tools/compose.yml) | — | `make ci-test-docker` (needs Docker) |
| A page in `docs/` | Its `.ja.md` or `.md` counterpart, with the same heading IDs | `make ci-test-docs` |
| A tool or process decision | [Design decisions](docs/architecture/decisions.md), both languages | `make ci-test-docs` |

## Pitfalls

- Tests run in a temporary directory without `PROJECT_*` variables
  ([conftest.py](tests/conftest.py)). Do not rely on the repository root as the working directory.
- Running a subset of tests without `--no-cov` fails the coverage threshold.
- Unknown `PROJECT_*` entries in `.env` are rejected, not ignored.
- A required check whose name no job reports leaves pull requests pending forever, without an
  error.
- A failing `security` run on `main` usually means a new advisory, not a bad commit
  ([why](docs/architecture/decisions.md#vulnerability-gates)).
- `make audit` needs PyPI, and the scan targets need a running Docker daemon. If one is
  unavailable, report the check as not run.

## Where to read more

- [Engineering guide](docs/architecture/README.md): module boundaries, sources of truth, security
  controls, delivery, adopting the template
- [Design decisions](docs/architecture/decisions.md): why each tool and process was chosen, and
  when to revisit it
- [Development guide](docs/development.md): setup, checks by change type, dependencies, releases,
  troubleshooting

## Keeping this file useful

Add a line only if an agent would otherwise get something wrong and cannot learn it from the code
or a failing check. Put procedures and rationale in `docs/` and link to them. Delete lines that
stop being true. `make docs-check` verifies links and Make targets here, not the meaning of the
text.
