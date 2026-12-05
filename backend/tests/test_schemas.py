import pytest
from pydantic import ValidationError

from schemas import TriageCreate

GOOD = {"patient_name": "Ravi", "age": 40, "heart_rate": 75, "systolic_bp": 120, "temperature": 36.8}


def test_valid_payload_passes():
    assert TriageCreate(**GOOD).patient_name == "Ravi"


def test_name_is_stripped():
    assert TriageCreate(**{**GOOD, "patient_name": "  Ravi  "}).patient_name == "Ravi"


@pytest.mark.parametrize("name", ["", "   ", "1234", "!!!"])
def test_bad_names_rejected(name):
    with pytest.raises(ValidationError):
        TriageCreate(**{**GOOD, "patient_name": name})


@pytest.mark.parametrize(
    "field,value",
    [
        ("age", -1), ("age", 111),
        ("heart_rate", 29), ("heart_rate", 221),
        ("systolic_bp", 49), ("systolic_bp", 261),
        ("temperature", 31.9), ("temperature", 43.1),
        ("temperature", float("nan")), ("temperature", float("inf")),
    ],
)
def test_out_of_range_vitals_rejected(field, value):
    with pytest.raises(ValidationError):
        TriageCreate(**{**GOOD, field: value})


@pytest.mark.parametrize("field,value", [("age", 0), ("age", 110), ("heart_rate", 30), ("temperature", 43.0)])
def test_boundaries_are_inclusive(field, value):
    assert TriageCreate(**{**GOOD, field: value})


def test_limits_match_training_bounds():
    import train
    from schemas import VITAL_LIMITS

    for name, (lo, hi) in train.BOUNDS.items():
        assert VITAL_LIMITS[name][:2] == (lo, hi)
