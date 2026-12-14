import io
import json


def test_missing_gemini_key_shows_friendly_message(client):
    page = client.get("/assistant")
    response = client.post("/api/assistant", json={"question": "What should I bring?"})

    assert page.status_code == 200
    assert b"AI not configured" in page.data
    assert response.status_code == 200
    assert response.json["configured"] is False
    assert "AI not configured" in response.json["message"]


def test_configured_assistant_calls_gemini(monkeypatch, app, client):
    from app import ai

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps({"candidates": [{"content": {"parts": [{"text": "Bring court shoes."}]}}]}).encode()

    def fake_urlopen(request, timeout):
        assert "key=test-key" in request.full_url
        assert timeout == 12
        return FakeResponse()

    monkeypatch.setattr(ai, "urlopen", fake_urlopen)
    app.config["GEMINI_API_KEY"] = "test-key"

    response = client.post("/api/assistant", json={"question": "What should I bring?"})

    assert response.status_code == 200
    assert response.json["message"] == "Bring court shoes."
