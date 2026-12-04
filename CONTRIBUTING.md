# Contributing to AI-TIP

Thank you for your interest in contributing to AI-TIP. This document describes the standards, conventions, and workflow we follow. Read it before opening your first PR.

---

## Table of Contents

- [Contribution Philosophy](#contribution-philosophy)
- [Getting Started](#getting-started)
- [Branch Naming](#branch-naming)
- [Commit Messages](#commit-messages)
- [Coding Standards](#coding-standards)
- [Backend Conventions](#backend-conventions)
- [Frontend Conventions](#frontend-conventions)
- [Database Changes](#database-changes)
- [Testing](#testing)
- [Linting and Formatting](#linting-and-formatting)
- [Pull Request Process](#pull-request-process)
- [PR Review Checklist](#pr-review-checklist)
- [Documentation](#documentation)
- [Reporting Bugs](#reporting-bugs)
- [Proposing Features](#proposing-features)
- [Security Vulnerabilities](#security-vulnerabilities)

---

## Contribution Philosophy

- **Code truth over documentation**: if the code and docs conflict, the code is the source of truth. Fix the docs.
- **Vertical slices**: features are organized as self-contained slices. Changes to a feature should be contained within its slice unless cross-cutting.
- **No premature abstraction**: don't create helpers or abstractions for things used once.
- **Explicit over implicit**: prefer readable, explicit code over clever shortcuts.
- **Test what matters**: write tests for business logic and edge cases, not for framework glue.

---

## Getting Started

1. Fork the repository and clone your fork.
2. Follow the [Installation](README.md#installation) steps in the README.
3. Create a branch from `main` for your work.
4. Make your changes, write tests, and verify locally.
5. Open a pull request against `main`.

---

## Branch Naming

Use the following prefixes:

| Prefix | Purpose | Example |
|--------|---------|---------|
| `feat/` | New feature | `feat/scoring-engine` |
| `fix/` | Bug fix | `fix/ioc-domain-false-positive` |
| `refactor/` | Code restructuring (no behavior change) | `refactor/cti-stage3-cleanup` |
| `docs/` | Documentation only | `docs/api-endpoint-reference` |
| `chore/` | Tooling, config, CI, deps | `chore/add-github-actions` |
| `test/` | Test-only changes | `test/auth-refresh-rotation` |
| `hotfix/` | Urgent production fix | `hotfix/jwt-expiry-crash` |

Keep branch names lowercase, hyphen-separated, and descriptive.

---

## Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <short description>

<optional body>
```

### Types

| Type | When to use |
|------|-------------|
| `feat` | New feature or endpoint |
| `fix` | Bug fix |
| `refactor` | Code change that doesn't fix a bug or add a feature |
| `docs` | Documentation only |
| `test` | Adding or updating tests |
| `chore` | Config, CI, deps, tooling |
| `perf` | Performance improvement |
| `style` | Formatting, whitespace (no logic change) |

### Scopes

Use the slice or area name: `auth`, `cti`, `chatbot`, `architecture`, `ioc`, `scoring`, `remediation`, `tickets`, `frontend`, `docker`, `db`, `ci`.

### Examples

```
feat(cti): add dead letter queue monitoring endpoint
fix(ioc): exclude .exe/.py extensions from domain regex
refactor(chatbot): extract reranking into dedicated service
docs(readme): add Docker Compose port table
chore(ci): add GitHub Actions lint workflow
test(auth): add refresh token rotation theft detection test
```

---

## Coding Standards

### General

- No commented-out code in PRs.
- No `print()` statements — use `structlog` (backend) or `console.warn` sparingly (frontend).
- No hardcoded secrets, URLs, or credentials. Use environment variables.
- No `# TODO` without a linked issue number.

### Backend (Python)

- **Formatter**: `black` (default config)
- **Linter**: `ruff`
- **Type checker**: `mypy`
- **Style**: PEP 8 via black. 88-char line length.
- **Imports**: stdlib → third-party → local, separated by blank lines. Ruff enforces this.
- **Type hints**: required on all public function signatures.
- **Async**: use async endpoints and sessions where available. The project uses both sync (Dramatiq workers) and async (API endpoints) patterns.

### Frontend (TypeScript)

- **Linter**: ESLint with `eslint-config-next`
- **Style**: Follow existing shadcn/ui component patterns.
- **State**: server state via React Query, client state via Zustand. Do not mix.
- **Forms**: `react-hook-form` + `zod` schemas. No uncontrolled forms.
- **Naming**: PascalCase for components, camelCase for functions/hooks, kebab-case for files.
- **Imports**: Use `@/` path alias from project root.

---

## Backend Conventions

### Vertical Slice Structure

Each backend slice in `app/slices/<name>/` follows this structure:

```
app/slices/<name>/
├── router.py         # FastAPI router with endpoint definitions
├── schemas.py        # Pydantic request/response schemas
├── models.py         # SQLAlchemy ORM models
├── repository.py     # Database access layer
├── service.py        # Business logic
├── dependencies.py   # FastAPI dependency injection
├── workers/          # Dramatiq actors (if applicable)
└── tests/            # Co-located tests
```

- **Do not** import across slices at the service level. Use events or shared core modules.
- **Do not** add models without an Alembic migration.
- **Do not** catch and silence exceptions in workers — log and re-raise.

### Error Handling

- Raise `AppException` subclasses with appropriate `error_code` and `status_code`.
- Workers must call `db.rollback()` before reusing a session after an exception.
- Use `structlog` bound loggers, not stdlib `logging` directly.

---

## Frontend Conventions

### Feature Module Structure

Each feature in `features/<name>/` follows this structure:

```
features/<name>/
├── api.ts            # API call functions (using apiClient)
├── types.ts          # TypeScript interfaces and type definitions
├── hooks.ts          # React Query hooks and custom hooks
├── schemas.ts        # Zod validation schemas (if forms exist)
├── components/       # Feature-specific UI components
├── forms/            # Form components (if applicable)
└── index.ts          # Public exports barrel
```

- **Do not** make raw `fetch` calls. Use the `apiClient` from `lib/api-client.ts`.
- **Do not** store server state in Zustand. Use React Query.
- **Do not** put feature-specific components in `shared/ui/`.

---

## Database Changes

1. Modify the SQLAlchemy model in the relevant `models.py`.
2. Generate a migration: `alembic revision --autogenerate -m "description"`.
3. Review the generated migration file. Autogenerate is not perfect — verify enum changes, index names, and constraint names.
4. Test the migration: `alembic upgrade head`, then `alembic downgrade -1`, then `alembic upgrade head` again.
5. If adding a new PostgreSQL enum value, write an explicit `ALTER TYPE` in the migration. Autogenerate does not handle enum additions.
6. Include the migration file in your PR.

---

## Testing

### Backend

```bash
cd backend
pytest                    # Run all tests
pytest -x                 # Stop on first failure
pytest --cov=app          # With coverage
pytest app/slices/auth/   # Single slice
```

- Tests are co-located in `app/slices/<name>/tests/`.
- Use `pytest-asyncio` for async test functions.
- Mock external services (Ollama, NVD, EPSS, Qdrant) — do not make real network calls in tests.

### Frontend

```bash
cd frontend
npm run lint              # ESLint
```

---

## Linting and Formatting

Run these before committing:

### Backend

```bash
cd backend
black .                   # Format
ruff check . --fix        # Lint (auto-fix)
mypy .                    # Type check
```

### Frontend

```bash
cd frontend
npm run lint              # ESLint
```

All checks must pass before a PR can be merged.

---

## Pull Request Process

1. **One concern per PR**. Don't mix a bug fix with a feature.
2. **Branch from `main`**, keep it up to date with `main`.
3. **Write a clear PR description**: what changed, why, and how to test it.
4. **Include migrations** if you changed models.
5. **Self-review your diff** before requesting review.
6. **All checks must pass**: lint, format, type check, tests.
7. **Request review** from at least one maintainer.
8. **Squash-merge** into `main` with a conventional commit message.

---

## PR Review Checklist

Reviewers should verify:

- [ ] Code matches the PR description
- [ ] No unrelated changes included
- [ ] Backend: type hints on public functions
- [ ] Backend: `structlog` used for logging (not `print`)
- [ ] Backend: Alembic migration included if models changed
- [ ] Backend: no raw SQL without parameterized queries
- [ ] Frontend: no raw `fetch` — uses `apiClient`
- [ ] Frontend: server state uses React Query, not Zustand
- [ ] Tests cover the happy path and relevant edge cases
- [ ] No secrets, credentials, or PII in the diff
- [ ] No `# TODO` without an issue reference
- [ ] Documentation updated if behavior changed

---

## Documentation

- Update the README if your change affects setup, commands, or architecture.
- Update or create a feature doc in `docs/features/` if you add or significantly change a feature.
- Keep `backend/.env.example` in sync with any new environment variables.
- Do not add docstrings to code you didn't change.

---

## Reporting Bugs

Open a GitHub issue with:

1. **Title**: short description of the bug.
2. **Environment**: OS, Python version, Node version, browser.
3. **Steps to reproduce**: numbered, specific steps.
4. **Expected behavior**: what should happen.
5. **Actual behavior**: what happens instead. Include error messages, logs, or screenshots.
6. **Severity**: does it block usage, cause data loss, or is it cosmetic?

---

## Proposing Features

Open a GitHub issue with:

1. **Title**: short description of the feature.
2. **Problem**: what user problem does this solve?
3. **Proposed solution**: how should it work? Include API design, UI sketches, or data model changes.
4. **Alternatives considered**: what other approaches did you evaluate?
5. **Scope**: is this a backend change, frontend change, or full-stack?

Wait for maintainer feedback before starting implementation.

---

## Security Vulnerabilities

**Do not open a public issue for security vulnerabilities.**

If you discover a security issue (authentication bypass, injection, data exposure, etc.), report it privately:

1. Email the maintainers directly (see repository contact info).
2. Include a description of the vulnerability, reproduction steps, and potential impact.
3. Allow reasonable time for a fix before public disclosure.

We take security seriously and will acknowledge reports promptly.

---

## Thank You

Every contribution — code, docs, bug reports, feature ideas — makes this project better. We appreciate your time and effort.
