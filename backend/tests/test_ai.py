import json
import sqlite3


def test_ai_test_endpoint_returns_answer(client, monkeypatch):
    test_client, _ = client
    import backend.app.main as main

    captured_payload = {}

    async def fake_openrouter_call(payload):
        captured_payload["payload"] = payload
        return {"choices": [{"message": {"content": "4"}}]}

    monkeypatch.setattr(main, "_call_openrouter", fake_openrouter_call)
    response = test_client.get("/ai/test")
    assert response.status_code == 200
    result = response.json()
    assert result["query"] == main.AI_TEST_PROMPT
    assert result["answer"] == "4"
    assert captured_payload["payload"]["messages"][0]["content"] == main.AI_TEST_PROMPT
    assert result["openrouter_response"]["choices"][0]["message"]["content"] == "4"


def test_ai_test_requires_api_key(client, monkeypatch):
    test_client, _ = client
    import backend.app.main as main

    monkeypatch.setattr(main, "OPENROUTER_API_KEY", None)
    response = test_client.get("/ai/test")
    assert response.status_code == 500
    assert response.json()["detail"] == "OpenRouter API key is not configured"


def test_ai_structured_endpoint_applies_updates(client, monkeypatch):
    test_client, db_file = client
    import backend.app.main as main

    captured_payload = {}

    async def fake_structured_call(payload):
        captured_payload["payload"] = payload
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "text": "Moved card 1",
                                "kanban_updates": {
                                    "cards": [
                                        {
                                            "id": "card-1",
                                            "column_id": "col-done",
                                            "position": 0,
                                        }
                                    ]
                                },
                            }
                        )
                    }
                }
            ]
        }

    monkeypatch.setattr(main, "_call_openrouter", fake_structured_call)
    response = test_client.post("/ai/structured", json={"prompt": "Move card 1 to done"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["response_text"] == "Moved card 1"
    done_column = next(col for col in payload["board"]["columns"] if col["id"] == "col-done")
    assert any(card["id"] == "card-1" for card in done_column["cards"])

    with sqlite3.connect(db_file) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT role, message FROM ai_conversations ORDER BY created_at").fetchall()
    assert len(rows) == 2
    assert rows[0]["role"] == "user"
    assert "Move card 1" in rows[0]["message"]
    assert rows[1]["role"] == "assistant"
    assert "Moved card 1" in rows[1]["message"]

    user_message = captured_payload["payload"]["messages"][-1]
    assert user_message["role"] == "user"
    assert '"board_state"' in user_message["content"]


def test_ai_structured_returns_error_when_openrouter_has_no_choices(client, monkeypatch):
    test_client, _ = client
    import backend.app.main as main

    async def fake_structured_call(payload):
        return {"choices": []}

    monkeypatch.setattr(main, "_call_openrouter", fake_structured_call)
    response = test_client.post("/ai/structured", json={"prompt": "No options"})
    assert response.status_code == 502
    assert response.json()["detail"] == "OpenRouter returned no choices"
