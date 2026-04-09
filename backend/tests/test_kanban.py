import importlib
import os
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
    import backend.app.main as main
    main = importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client, db_file


def test_board_is_seeded_and_file_created(client):
    test_client, db_file = client
    assert db_file.exists()
    response = test_client.get("/kanban")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "board-1"
    assert len(payload["columns"]) == 5


def test_create_and_delete_card(client):
    test_client, _ = client
    create_resp = test_client.post(
        "/kanban/cards",
        json={"column_id": "col-review", "title": "New Idea", "details": "Persist this note."},
    )
    assert create_resp.status_code == 200
    payload = create_resp.json()
    review_column = next(col for col in payload["columns"] if col["id"] == "col-review")
    assert any(card["title"] == "New Idea" for card in review_column["cards"])

    card_id = review_column["cards"][-1]["id"]
    delete_resp = test_client.delete(f"/kanban/cards/{card_id}")
    assert delete_resp.status_code == 204
    refreshed = test_client.get("/kanban").json()
    review_column = next(col for col in refreshed["columns"] if col["id"] == "col-review")
    assert all(card["id"] != card_id for card in review_column["cards"])


def test_move_card_between_columns(client):
    test_client, _ = client
    move_resp = test_client.patch("/kanban/cards/card-1", json={"column_id": "col-done"})
    assert move_resp.status_code == 200
    payload = move_resp.json()
    done_column = next(col for col in payload["columns"] if col["id"] == "col-done")
    assert any(card["id"] == "card-1" for card in done_column["cards"])


def test_rename_column(client):
    test_client, _ = client
    rename_resp = test_client.patch("/kanban/columns/col-backlog", json={"title": "Backlog +"})
    assert rename_resp.status_code == 200
    payload = rename_resp.json()
    backlog_column = next(col for col in payload["columns"] if col["id"] == "col-backlog")
    assert backlog_column["title"] == "Backlog +"
