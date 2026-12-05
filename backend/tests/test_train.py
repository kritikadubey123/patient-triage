import pytest

import train


def row(**kw):
    base = {"age": 30, "heart_rate": 72, "systolic_bp": 118, "temperature": 36.7}
    base.update(kw)
    return base


import pandas as pd


def score(**kw):
    return train.severity_score(pd.Series(row(**kw)))


def test_normal_vitals_score_zero():
    assert score() == 0


def test_each_vital_adds_points():
    assert score(heart_rate=135) == 3
    assert score(systolic_bp=75) == 3
    assert score(temperature=40.5) == 3


def test_extreme_age_adds_one():
    assert score(age=80) == 1
    assert score(age=2) == 1


@pytest.mark.parametrize("s,label", [(0, 0), (1, 0), (2, 1), (4, 1), (5, 2), (10, 2)])
def test_score_to_label_thresholds(s, label):
    assert train.score_to_label(s) == label


def test_dataset_is_reproducible():
    a = train.generate_dataset(n=300, seed=7)
    b = train.generate_dataset(n=300, seed=7)
    assert a.equals(b)


def test_dataset_respects_bounds_and_has_all_classes():
    df = train.generate_dataset(n=2000, seed=3)
    for col, (lo, hi) in train.BOUNDS.items():
        assert df[col].between(lo, hi).all()
    assert set(df["label"].unique()) == {0, 1, 2}


def test_pipeline_separates_obvious_cases(bundle):
    pipe = bundle["pipeline"]
    critical = pd.DataFrame([[82, 145, 70, 40.5]], columns=train.FEATURES)
    healthy = pd.DataFrame([[30, 72, 118, 36.7]], columns=train.FEATURES)
    assert train.LABELS[int(pipe.predict(critical)[0])] == "Critical"
    assert train.LABELS[int(pipe.predict(healthy)[0])] == "Standard"


def test_main_trains_and_saves_loadable_model(tmp_path, monkeypatch, capsys):
    import joblib

    out = tmp_path / "model.pkl"
    monkeypatch.setattr(train, "MODEL_PATH", out)
    monkeypatch.setattr(train, "N_SAMPLES", 600)
    original = train.generate_dataset
    monkeypatch.setattr(train, "generate_dataset", lambda: original(n=1200))
    train.main()
    artifact = joblib.load(out)
    assert artifact["features"] == train.FEATURES
    assert artifact["labels"] == train.LABELS
    assert "Sanity check -> Critical" in capsys.readouterr().out
