import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setenv("HUNARSETU_DB", str(tmp_path / "test.db"))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    import db, seed
    db.init()
    seed.seed()
