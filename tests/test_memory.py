from types import SimpleNamespace as NS

from backend import memory, services
from benchmark.store import Store


def setup(monkeypatch, changes=None, embed=None):
    store = Store()
    monkeypatch.setattr(services, "db", lambda: store)
    model = NS(generate_content=lambda **kwargs: NS(parsed=changes), embed_content=embed)
    monkeypatch.setattr(services, "llm", lambda: NS(models=model))
    return store


def add(store, uid, content):
    store.table("memories").insert({"user_id": uid, "content": content, "active": True}).execute()


def contents(uid):
    return [m["content"] for m in services.memories(uid)]


def test_newer_fact_retires_old_one_only_for_its_owner(monkeypatch):
    store = setup(monkeypatch, NS(add=["Works at a bookshop."], replaces=[1, 2]))
    add(store, "a", "Works at a bakery.")
    add(store, "b", "Likes tea.")
    services.remember("a", "I moved jobs", 9)
    assert contents("a") == ["Works at a bookshop."] and contents("b") == ["Likes tea."]
    assert len(store.tables["memories"]) == 3  # the old fact is kept, only hidden


def test_nothing_is_retired_without_a_replacement(monkeypatch):
    store = setup(monkeypatch, NS(add=[], replaces=[1]))
    add(store, "a", "Has a dog.")
    services.remember("a", "hmm", 9)
    assert contents("a") == ["Has a dog."]


def test_recall_finds_an_old_relevant_fact(monkeypatch):
    def embed(contents, **kwargs):
        return NS(embeddings=[NS(values=[float("dog" in c), 1.0 - float("dog" in c)]) for c in contents])

    store = setup(monkeypatch, embed=embed)
    add(store, "a", "Has a dog called Bruno.")
    for number in range(40):
        add(store, "a", f"Likes thing {number}.")
    found = [f["content"] for f in memory.recall("a", "my dog")]
    assert "Has a dog called Bruno." in found and len(found) <= 16


def test_recall_still_works_if_search_fails(monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("quota")

    store = setup(monkeypatch, embed=broken)
    for number in range(40):
        add(store, "a", f"Fact {number}.")
    assert [f["content"] for f in memory.recall("a", "x")][-1] == "Fact 39."
