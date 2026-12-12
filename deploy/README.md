# Live demo deployment

https://secpr.elifbarlik.dev: webhook receiver for the SecPR-TR GitHub App, installed only on the demo repository.

- `compose.yml`: API + PostgreSQL, memory/CPU/pid limits, no host ports.
- `secpr.caddy`: TLS, 1 MB body cap, and only the webhook, health check and landing page are exposed.
- `ALLOWED_OWNERS` and `DAILY_PR_CAP` (`app/demo_limits.py`) bound the spend: PRs from other owners are ignored before any
  LLM call, and the number of analyses per day is capped globally on top of `HOURLY_PR_LIMIT` per installation.
- Secrets: `.env` and `secrets/github-app.pem` on the server only.
