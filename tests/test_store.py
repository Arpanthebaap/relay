from relay.store import ThreadStore


def test_link_and_get(tmp_path):
    path = str(tmp_path / "threads.json")
    store = ThreadStore(path)

    assert store.get("conv-a") is None

    store.link("conv-a", "conv-b")

    assert store.get("conv-a") == "conv-b"
    assert store.get("conv-b") == "conv-a"


def test_persists_across_instances(tmp_path):
    path = str(tmp_path / "threads.json")
    store1 = ThreadStore(path)
    store1.link("conv-a", "conv-b")

    store2 = ThreadStore(path)

    assert store2.get("conv-a") == "conv-b"
    assert store2.get("conv-b") == "conv-a"
