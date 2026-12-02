import dataclasses
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

from ai_engineeringroadmap.llm_service.client import (
    ChatMessage,
    EchoClient,
    HttpLLMClient,
    LLMClient,
    answer,
)

# ---------------------------------------------------------------- ChatMessage


def test_chat_message_is_frozen() -> None:
    msg = ChatMessage(content="content1", role="assistant")
    with pytest.raises(dataclasses.FrozenInstanceError):
        # mypy already knows this is illegal, so silence it - we WANT the runtime error
        msg.content = "modified content"  # type: ignore[misc]
    # if the line above raises FrozenInstanceError the test passes; if no error
    # or a different error is raised, the test fails


def test_chat_message_uses_slots() -> None:
    msg = ChatMessage(content="hi", role="user")
    assert not hasattr(msg, "__dict__")
    assert ChatMessage.__slots__ == ("content", "role")


def test_to_dict() -> None:
    # keywords, because the dataclass field order is (content, role)
    msg = ChatMessage(role="user", content="hi")
    assert msg.to_dict() == {"role": "user", "content": "hi"}


# ---------------------------------------------------------------- EchoClient


def test_echo_reverses_last_user_message() -> None:
    messages = [
        ChatMessage(role="system", content="be nice"),
        ChatMessage(role="user", content="first"),
        ChatMessage(role="assistant", content="ok"),
        ChatMessage(role="user", content="second"),
    ]
    assert EchoClient().complete(messages) == "dnoces"


def test_echo_without_user_message_raises() -> None:
    messages = [ChatMessage(role="system", content="be nice")]
    with pytest.raises(ValueError, match="no user message"):
        EchoClient().complete(messages)


# ---------------------------------------------------------------- answer()


class RecordingClient:
    """A fake client: remembers what it was sent instead of calling an LLM."""

    def __init__(self) -> None:
        self.received: list[ChatMessage] = []

    def complete(self, messages: Sequence[ChatMessage]) -> str:
        self.received = list(messages)
        return "recorded"


def test_answer_sends_system_then_user() -> None:
    client = RecordingClient()
    result = answer(client, "what is 2+2?")

    assert result == "recorded"
    assert len(client.received) == 2
    assert [m.role for m in client.received] == ["system", "user"]
    assert client.received[1].content == "what is 2+2?"


def test_answer_works_with_echo_client() -> None:
    assert answer(EchoClient(), "abc") == "cba"


# ---------------------------------------------------------------- HttpLLMClient


def test_http_client_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BASE_URL", "https://llm.test/v1")
    monkeypatch.setenv("LLM_API_KEY", "sk-from-env")
    monkeypatch.setenv("TIME_OUT_SECONDS", "12.5")

    client = HttpLLMClient.from_env()

    assert client.base_url == "https://llm.test/v1"
    assert client.api_key.get_secret_value() == "sk-from-env"
    assert client.timeout_s == 12.5


def test_http_client_repr_hides_key(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "sk-super-secret-123"
    monkeypatch.setenv("LLM_API_KEY", secret)

    client = HttpLLMClient.from_env()

    assert secret not in repr(client)
    assert secret not in str(client)  # str() falls back to __repr__


# ---------------------------------------------------------------- Protocol


@pytest.mark.parametrize("client_cls", [EchoClient, HttpLLMClient])
def test_clients_do_not_inherit_protocol(client_cls: type) -> None:
    # they satisfy LLMClient by shape (structural typing), not by inheritance
    assert LLMClient not in client_cls.__mro__


# ---------------------------------------------------------------- type checking

BAD_ROLE_FILE = Path(__file__).resolve().parent / "typecheck" / "bad_role.py"


def test_bad_role_file_fails_mypy() -> None:
    assert BAD_ROLE_FILE.exists(), f"missing {BAD_ROLE_FILE}"

    result = subprocess.run(
        [sys.executable, "-m", "mypy", str(BAD_ROLE_FILE)],
        capture_output=True,
        text=True,
        check=False,  # we EXPECT a non-zero exit code, so don't raise on it
    )

    assert result.returncode != 0, result.stdout
    # make sure it failed for the RIGHT reason: the bad role on line 3
    assert "bad_role.py:3: error" in result.stdout, result.stdout
    assert "robot" in result.stdout, result.stdout
