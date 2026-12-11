from app import demo_limits


def test_owner_allowlist(monkeypatch):
    monkeypatch.delenv("ALLOWED_OWNERS", raising=False)
    assert demo_limits.owner_allowed("anyone")
    monkeypatch.setenv("ALLOWED_OWNERS", "EliFB, other")
    assert demo_limits.owner_allowed("elifb") and demo_limits.owner_allowed("OTHER")
    assert not demo_limits.owner_allowed("stranger")


def test_daily_cap(monkeypatch):
    demo_limits.reset_for_tests()
    monkeypatch.setenv("DAILY_PR_CAP", "2")
    assert [demo_limits.take_daily_budget() for _ in range(3)] == [True, True, False]
    monkeypatch.setenv("DAILY_PR_CAP", "0")
    assert demo_limits.take_daily_budget()
    demo_limits.reset_for_tests()


def test_run_pr_review_ignores_foreign_owner_without_side_effects(monkeypatch):
    import asyncio

    from app import main

    monkeypatch.setenv("ALLOWED_OWNERS", "mine")
    called = []
    monkeypatch.setattr(main, "ensure_installation", lambda *a, **k: called.append("db"))
    out = asyncio.run(main._run_pr_review(1, "stranger", "r", 1))
    assert out["status"] == "ignored" and out["reason"] == "owner_not_allowed" and not called
