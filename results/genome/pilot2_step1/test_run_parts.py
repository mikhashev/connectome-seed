import json

import pytest

import run


def test_parts_are_saved_and_reused(tmp_path):
    calls = []

    def task(x):
        calls.append(x)
        if x == 3:
            raise RuntimeError("boom")
        return {"value": x, 0.1: "key"}

    job = (tmp_path, "one", "sign", task, 1)
    first = run._part_task(job)
    assert first == run._part_task(job) == {"value": 1, "0.1": "key"} and calls == [1]
    with pytest.raises(RuntimeError, match="other code"):
        run._part_task((tmp_path, "one", "changed", task, 1))
    with pytest.raises(RuntimeError, match="boom"):          # a failed task leaves no part
        run._part_task((tmp_path, "three", "sign", task, 3))
    assert [p.name for p in tmp_path.iterdir()] == ["one.json"]


def test_signature_follows_code_sizes_and_seed(tmp_path, monkeypatch):
    base = run.signature(([1, 2], 3), 0)
    assert base != run.signature(([1, 2], 3), 1) and base != run.signature(([1, 3], 3), 0)
    monkeypatch.setattr(run, "HERE", tmp_path)
    (tmp_path / "a.py").write_text("x = 1")
    one = run.signature(([1], 1), 0)
    (tmp_path / "test_a.py").write_text("anything")
    assert run.signature(([1], 1), 0) == one
    narrow = run.signature(([1], 1), 0, ("b.py",))
    (tmp_path / "a.py").write_text("x = 2")
    assert run.signature(([1], 1), 0, ("b.py",)) == narrow          # not one of its files
    (tmp_path / "b.py").write_text("y = 1")
    assert run.signature(([1], 1), 0, ("b.py",)) != narrow
    assert run.signature(([1], 1), 0) != one


@pytest.mark.parametrize("pairs, sign, accepted", [(200, "s", True), (3, "s", False),
                                                   (200, "other", False)])
def test_controls_accept_only_the_registered_reference(tmp_path, pairs, sign, accepted):
    (tmp_path / "r_star.json").write_text(json.dumps(
        {"r_star": {"a": 0.3}, "pairs": [{}] * pairs, "signature": sign}))
    if accepted:
        assert run.read_r_star(tmp_path, "s") == {"a": 0.3}
    else:
        with pytest.raises(SystemExit, match="REFUSED"):
            run.read_r_star(tmp_path, "s")


def test_free_memory_is_read():
    free = run.free_memory_gb()
    assert free is None or 0 < free < 4096
