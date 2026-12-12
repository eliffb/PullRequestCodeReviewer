from app import reviewer

FINDING = {"file": "a.py", "line": 1, "rule_id": "r", "severity": "high", "message": "m", "cwe": "", "owasp": ""}
# a raw newline inside a string, as Gemini returns for code examples
RAW = '{"explanations": [{"index": 0, "description": "d", "recommendation": "use:\n```python\nx = 1\n```"}]}'


def test_raw_newlines_inside_strings_are_accepted():
    for text in (RAW, "[" + RAW + "]"):
        assert reviewer._load_explanations(text)["explanations"][0]["description"] == "d"


def test_explanation_survives_raw_newlines(monkeypatch):
    monkeypatch.setattr(reviewer, "call_llm", lambda *a, **k: RAW)
    result = reviewer.explain_security_findings([FINDING], "+x = 1")
    assert result["vulnerabilities"][0]["description"] == "d"


def test_non_json_is_rejected():
    assert reviewer._load_explanations("not json") is None
