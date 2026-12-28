import numpy as np
import pandas as pd
import pytest

from uplift import config, data

needs_hillstrom = pytest.mark.skipif(
    not data.FILES["hillstrom"]["path"].exists(), reason="run `make data` first"
)
needs_split = pytest.mark.skipif(not data.has_hillstrom_dev(), reason="run `make phase1` first")


def test_split_is_repeatable_even_and_complete():
    groups = pd.Series(["a"] * 101 + ["b"] * 200 + ["c"] * 60)
    one = data.held_back_customers(groups, 0.5, seed=1)
    assert np.array_equal(one, data.held_back_customers(groups, 0.5, seed=1))
    assert not np.array_equal(one, data.held_back_customers(groups, 0.5, seed=2))
    assert len(np.unique(one)) == len(one)
    assert groups[one].value_counts().to_dict() == {"a": 50, "b": 100, "c": 30}


def test_held_back_data_stays_shut_without_a_committed_plan(monkeypatch, tmp_path):
    log = tmp_path / "log.csv"
    monkeypatch.setattr(data, "OPENINGS_LOG", log)
    monkeypatch.setattr(data, "ANALYSIS_PLAN", tmp_path / "missing.md")
    with pytest.raises(PermissionError):
        data.open_held_back("test")
    assert not log.exists()


def test_opening_held_back_data_is_logged(monkeypatch, tmp_path):
    pd.DataFrame({"customer": [1]}).to_parquet(tmp_path / "hillstrom_HELD_BACK.parquet")
    monkeypatch.setattr(config, "WORK_DIR", tmp_path)
    monkeypatch.setattr(data, "OPENINGS_LOG", tmp_path / "log.csv")
    monkeypatch.setattr(data, "committed_plan_version", lambda: "abc123")
    data.open_held_back("first, only")
    lines = (tmp_path / "log.csv").read_text().splitlines()
    assert len(lines) == 2 and "abc123" in lines[1] and "first; only" in lines[1]


@needs_hillstrom
def test_group_table_matches_the_plan():
    table = data.load_hillstrom_raw().groupby("segment").agg(
        n=("visit", "size"), visit=("visit", "mean"),
        bought=("conversion", "mean"), spend=("spend", "mean"),
    )
    shown = {
        g: (int(r.n), round(r.visit * 100, 2), round(r.bought * 100, 2), round(r.spend, 2))
        for g, r in table.iterrows()
    }
    assert shown == {
        "Mens E-Mail": (21307, 18.28, 1.25, 1.42),
        "Womens E-Mail": (21387, 15.14, 0.88, 1.08),
        "No E-Mail": (21306, 10.62, 0.57, 0.65),
    }


@needs_split
def test_development_file_has_no_held_back_customers():
    raw = data.load_hillstrom_raw()
    held = data.held_back_customers(raw["segment"], data.HELD_BACK_SHARE, config.SEED_HILLSTROM_SPLIT)
    dev = data.load_hillstrom_dev()
    assert not set(dev["customer"]) & set(held)
    assert len(dev) + len(held) == len(raw)
