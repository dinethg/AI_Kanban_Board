import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "kanban.db"
    monkeypatch.setenv("KANBAN_DB", str(db_file))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    import backend.app.main as main
    main = importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client, db_file
