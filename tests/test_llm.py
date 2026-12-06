import pytest

from refkeeper.llm import ChatClient, LLMError


def test_complete_sends_model_messages_and_key(model_server):
    client = ChatClient("sk-test", "model-a", model_server.base_url)
    assert "quenching" in client.complete("Reply with search terms.", "detonation limits")
    request = model_server.requests[0]
    assert request["path"] == "/v1/chat/completions"
    assert request["auth"] == "Bearer sk-test"
    assert request["body"] == {
        "model": "model-a",
        "messages": [
            {"role": "system", "content": "Reply with search terms."},
            {"role": "user", "content": "detonation limits"},
        ],
    }


def test_no_authorization_header_without_key(model_server):
    ChatClient("", "local-model", model_server.base_url).complete("search terms", "x")
    assert model_server.requests[0]["auth"] is None


def test_rejected_key_is_explained(model_server):
    model_server.status = 401
    with pytest.raises(LLMError) as error:
        ChatClient("bad", "model-a", model_server.base_url).complete("s", "u")
    assert "API key was rejected" in str(error.value)
    assert "Incorrect API key provided." in str(error.value)


def test_unreachable_service_is_explained():
    client = ChatClient("k", "m", "http://127.0.0.1:9/v1", timeout=2)
    with pytest.raises(LLMError, match="Could not reach"):
        client.complete("s", "u")


def test_list_models_is_sorted(model_server):
    assert ChatClient("k", "", model_server.base_url).list_models() == ["model-a", "model-b"]
