from types import SimpleNamespace as NS

from backend import services
from benchmark import cases, run


def test_harness_runs_offline(monkeypatch, tmp_path):
    def stream(**kwargs):
        yield NS(text="Bruno!")

    model = NS(generate_content=lambda **kwargs: NS(parsed=NS(add=["User's dog is Bruno."], replaces=[])), generate_content_stream=stream,
               embed_content=lambda contents, **kwargs: NS(embeddings=[NS(values=[1.0, float("Bruno" in c or "dog" in c)]) for c in contents]))
    monkeypatch.setattr(services, "llm", lambda: NS(models=model))
    monkeypatch.setattr(services, "db", services.db)  # restored after the run replaces it
    results = run.main(pause=0, out=tmp_path)
    assert len(results) == len(cases.CASES) and not any(r["error"] for r in results)
    assert results[0]["passed"] and results[0]["learned"] == ["User's dog is Bruno."]
    needle = next(r for r in results if r["category"] == "needle" and "dog" in r["question"])
    assert "User's dog is Bruno." in needle["learned"] and len(needle["learned"]) <= 16


def test_checks_can_fail():
    assert cases.hinglish("Arre yaar, kya hua aaj?") and not cases.hinglish("That sounds hard.")
    assert not cases.lacks(cases.ASSISTANT)("How can I help you today?")
    assert not cases.short("One two. Three four. Five six. Seven eight.")
