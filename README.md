# SecPR-TR

[![Tests](https://github.com/elifbarlik/PullRequestCodeReviewer/actions/workflows/test.yml/badge.svg)](https://github.com/elifbarlik/PullRequestCodeReviewer/actions)

A GitHub App that reviews pull requests for security problems and explains each finding **in Turkish**, with a fix, as inline review comments. Semgrep finds the issues; Gemini only explains what Semgrep found.

**Live demo: <https://secpr.elifbarlik.dev>** (landing page with a real review sample). The deployment analyses only the owner's repositories and has a daily cap, so API spend stays bounded. Turkish documentation: [README.tr.md](README.tr.md).

**Stack:** Python 3.11 · FastAPI · Semgrep · Google Gemini · GitHub App (JWT → installation tokens) · PostgreSQL + SQLAlchemy + Alembic · Docker · pytest · GitHub Actions

## How a pull request is reviewed

```
GitHub pull_request webhook ──► POST /webhook: HMAC check, delivery de-duplication, 202 immediately
        ──► GitHub App auth ──► PR diff + changed files (fetched in parallel)
        ──► Semgrep scan of the changed files ┐ run at the same time
        ──► Gemini summary of the PR          ┘
        ──► keep only findings on lines the PR added or changed
        ──► Gemini explains each finding in Turkish (why, how it is exploited, how to fix it)
        ──► one GitHub review with inline comments; run metadata (time, findings, cost estimate) saved to PostgreSQL
```

## Design decisions

- **Detection and explanation are separate.** Asking a model to hunt for vulnerabilities gives both misses and invented issues. Semgrep (deterministic, testable) decides *what* is a finding; Gemini cannot add, drop or re-rate one. If Gemini fails, the raw Semgrep message is posted instead, so a finding is never lost.
- **"Scan failed" is never reported as "safe".** If Semgrep times out or scans nothing, the comment says so.
- **Only changed lines are reported.** Otherwise adding one line to a file would dump every old issue in that file on the PR.
- **GitHub App, not a personal token:** short-lived installation tokens, per-installation isolation.
- **Semgrep rule sets are allow-listed.** User-selected values never reach the Semgrep command line (no command-injection or SSRF surface).
- **The database is not on the critical path.** If PostgreSQL is down the review is still posted; only the record is lost.
- **Cost and latency:** GitHub calls and the scan run in parallel; explanations are requested only when there are findings; a TTL cache avoids repeat LLM calls; output tokens are capped; per-installation hourly limit.
- **Robust JSON parsing** of model output with staged fallbacks; the success rate is tracked.

## Security measures

Webhook signature (HMAC-SHA256, constant-time compare, rejected when no secret is set) · installation isolation on dashboard and metrics · admin and local-review endpoints need a token or session · OAuth `state` check, signed `HttpOnly` session cookie · internal errors never returned to clients · non-root container · public-demo guards: owner allow-list (`ALLOWED_OWNERS`) and a global daily cap (`DAILY_PR_CAP`).

## How well does it work?

A small, repeatable benchmark of the Semgrep layer (`python scripts/run_benchmark.py`): 28 scenarios, 20 vulnerable and 8 clean.

| Precision | Recall | F1 | False positives on clean code |
|---|---|---|---|
| 100 % | 52.4 % | 68.8 % | 0 of 8 |

It rarely raises a false alarm but misses about half of the vulnerabilities in the benchmark (for example some string-concatenated `os.system` calls, XXE, plain-text passwords). The benchmark is deliberately small and says little about real-world accuracy; Gemini's explanations can be wrong and should be checked by a developer. Details: [benchmarks/RESULTS.md](benchmarks/RESULTS.md) (Turkish). The benchmark also found real bugs during development: Windows path separators made the line filter drop every finding, and the default rule set was too narrow.

Tests: 170+ (`pytest`), with Gemini and GitHub mocked; webhook, database and migration smoke tests included.

## Run it yourself

You need Docker, a GitHub App of your own, and a Gemini API key.

1. Create a GitHub App (Settings → Developer settings → GitHub Apps): webhook URL `https://<your host>/webhook` with a secret you choose; permissions Pull requests (read/write), Contents (read), Metadata (read); event Pull request. Note the App ID and generate a private key (`.pem`).
2. `cp .env.example .env` and set `GEMINI_API_KEY`, `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY_PATH` (or `GITHUB_APP_PRIVATE_KEY`), `GITHUB_WEBHOOK_SECRET`, `ADMIN_SECRET`.
3. `docker compose up --build -d` (app and PostgreSQL).
4. Make `/webhook` reachable from GitHub (locally: `python scripts/smee_proxy.py https://smee.io/<channel>`), then install the App on a repository and open a pull request.

`GEMINI_MODEL` defaults to `gemini-3.6-flash`; models get retired, so override it if needed.

## Limitations

- Semgrep coverage depends on the open-source rule sets; no finding does not prove safe code.
- Analysis runs as in-process background tasks: a process crash can lose a job, and there is no exactly-once guarantee.
- Gemini and GitHub availability are outside the app's control.
- Reviews are in Turkish by design; other languages are not implemented.

[Privacy](PRIVACY.md) · [Support](SUPPORT.md) · MIT license
