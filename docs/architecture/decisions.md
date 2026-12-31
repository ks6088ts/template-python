# Design decisions

This page records why the template is built the way it is, so that a decision can be
revisited on its merits instead of rediscovered. For where code belongs, use the
[engineering guide](README.md); for procedures, use the
[development guide](../development.md).

Update a row when you change the decision, in the same pull request. Remove decisions that
no longer apply; Git history keeps the old rationale.

## Technology choices { #technology-choices }

The stack favors widely adopted, actively maintained tools with stable interfaces.
Dependencies are bounded to the current major (or minor for 0.x tools) and resolved in
`uv.lock`; the exceptions are explained under [process](#process).

| Concern | Choice | Why | Revisit when... |
| --- | --- | --- | --- |
| Environment, lock, build | uv, `uv_build` | One tool for Python, venv, locking, and builds; reproducible with hashes. Poetry or pip-tools would need more tools for the same coverage | uv stops being maintained, or a build needs compiled extensions (`uv_build` is pure Python only) |
| CLI | Typer (on Click) | Type-hint driven, mature Click foundation | The project is not a CLI |
| Configuration | Pydantic Settings | Validated, typed environment and `.env` loading | Settings shrink to one or two values |
| Format and lint | Ruff | Formatter plus a broad rule set including bandit (`S`) security rules; replaces Black, isort, Flake8, and Bandit | — |
| Types | mypy (strict) with the Pydantic plugin | Reference type checker with a stable plugin interface | A faster checker is stable and supports Pydantic equally well |
| Tests | pytest (strict mode), pytest-cov | De facto standard | — |
| Git hooks | prek (pre-commit compatible) | Fast, and reads the standard `.pre-commit-config.yaml`, so it can be replaced at any time. It is still 0.x | Stability matters more than speed; pre-commit runs the same configuration |
| Dependency audit | pip-audit | PyPA-maintained; `uv audit` is still experimental | `uv audit` becomes stable |
| Secret scan | gitleaks | One tool for the hook and the full-history scan | — |
| File and image scan | Trivy | Lock file, Dockerfile, secrets, and OS packages in one scanner | — |
| Workflow analysis | actionlint, zizmor, CodeQL (`actions`) | Syntax, security, and data-flow checks | — |
| Documentation | MkDocs + Material | Stable and widely used. The successor [Zensical](https://zensical.org/docs/compatibility/mkdocs/migration/) reads `mkdocs.yml` but is still 0.x | **Before 2027-05-05**, when Material maintenance ends: confirm Zensical supports the bilingual setup, then migrate |

## Process { #process }

### uv accepts a wide version range { #uv-version-range }

`[tool.uv] required-version` has an upper bound of `<1`, although uv is a 0.x tool.
Dependabot runs only the latest uv. With a minor-version bound, every uv minor release stopped
all Python updates, including security fixes, until someone raised the bound by hand.

The cost is that CI, which installs the newest version in the range, can pick up a breaking
uv release. That fails visibly in CI; stopped security updates do not. If it happens, lower the
bound temporarily and raise it again once fixed.

### Pull requests are not blocked by existing vulnerabilities { #vulnerability-gates }

On pull requests, dependency review rejects vulnerabilities that the change adds. The full
audit of every locked package runs on `main`, weekly, and on demand.

Auditing everything on pull requests was rejected: a new advisory for any locked package
blocked every open pull request, including the ones that fixed other problems. A failing
`security` run on `main` therefore needs an owner; it means a fix is due, not that the last
change was wrong.

### Scanner images live in a Compose file { #scanner-images }

hadolint, Trivy, and gitleaks are pinned by tag and digest in `tools/compose.yml` and called
from the `Makefile`. Dependabot cannot update image references inside a `Makefile`, so versions
there went stale silently.

### One status check represents the test workflow { #status-gate }

The `test gate` job succeeds only if every other job in `test.yaml` succeeds. The branch
ruleset requires that job rather than each matrix entry, so changing the supported Python
versions does not require changing repository settings.

`.github/rulesets/main.json` requires pull requests but zero approvals, because GitHub does not
let authors approve their own pull requests and a single maintainer would be locked out. Raise
the count when the project has a second maintainer.

### Releases publish to GHCR and GitHub Releases { #release-targets }

A `v*` tag publishes a container image and a GitHub Release with the wheel and sdist, all with
build provenance. The quality gate runs again first, because a tag can point at any commit.
PyPI is not configured: a template is not a package others install. A real library should add a
job using PyPI trusted publishing instead of an API token.

### Optional assets must earn their place { #optional-assets }

Notebook support was removed: JupyterLab accounted for about half of the locked packages and
pulled in one with a known vulnerability and no fixed release, for an example unrelated to a CLI.
Azure Static Web Apps deployment was removed because it duplicated GitHub Pages. Add such assets
in the project that needs them.

### Knowledge for AI agents { #agent-knowledge }

`AGENTS.md` is an index of invariants, change rules, and pitfalls. Procedures and rationale stay
in `docs/`, where people read them too. Agents read `AGENTS.md` directly, so there are no
tool-specific copies such as `CLAUDE.md` or `.github/copilot-instructions.md`; copies drift.

`make docs-check` fails when a link, anchor, Make target, or translation referenced by the
documentation does not exist. It cannot tell whether prose is still true, so reviews must.
