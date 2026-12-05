"""Shared fixtures. Uses a throw-away SQLite file and a small, fast model."""
import os
import tempfile

# Must be set BEFORE `database` is imported anywhere.
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp}/test.db"

import pytest
from fastapi.testclient import TestClient

import train
from main import app


@pytest.fixture(scope="session")
def bundle():
    """Train a small model once for the whole test session (no .pkl needed)."""
    df = train.generate_dataset(n=1500, seed=1)
    pipeline = train.build_pipeline()
    pipeline.fit(df[train.FEATURES], df["label"])
    return {"pipeline": pipeline, "features": train.FEATURES, "labels": train.LABELS}


@pytest.fixture()
def client(bundle):
    with TestClient(app) as c:
        app.state.model_bundle = bundle
        yield c


@pytest.fixture()
def patient():
    return {"patient_name": "Ravi", "age": 40, "heart_rate": 75, "systolic_bp": 120, "temperature": 36.8}


CRITICAL = {"patient_name": "Critical Cathy", "age": 82, "heart_rate": 145, "systolic_bp": 70, "temperature": 40.5}
STANDARD = {"patient_name": "Standard Sam", "age": 30, "heart_rate": 72, "systolic_bp": 118, "temperature": 36.7}
