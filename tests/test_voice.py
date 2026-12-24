import asyncio
import time
from contextlib import asynccontextmanager
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend import main, services

client = TestClient(main.app)


class FakeSession:
    def __init__(self):
        self.heard = asyncio.Event()

    async def send_realtime_input(self, audio):
        self.heard.set()

    async def receive(self):
        await self.heard.wait()
        self.heard.clear()
        part = NS(inline_data=NS(data=b"\x01\x00"))
        yield NS(server_content=NS(
            interrupted=False, turn_complete=True, model_turn=NS(parts=[part]),
            input_transcription=NS(text="Hello"), output_transcription=NS(text="Hi")))


def test_call_streams_audio_and_saves_transcript(monkeypatch):
    saved = []

    @asynccontextmanager
    async def connect(**kwargs):
        yield FakeSession()

    monkeypatch.setattr(services, "live_llm", lambda: NS(aio=NS(live=NS(connect=connect))))
    monkeypatch.setattr(services, "memories", lambda uid: [])
    monkeypatch.setattr(main.auth, "verify", lambda token: "u1")
    monkeypatch.setattr(services, "history", lambda uid: [])
    monkeypatch.setattr(services, "save", lambda *args: saved.append(args) or 1)
    monkeypatch.setattr(services, "remember", lambda *args: None)
    with client.websocket_connect("/call", headers={"origin": "http://testserver"}) as ws:
        ws.send_json({"token": "t"})
        assert ws.receive_json() == {"type": "ready"}
        ws.send_bytes(b"\x00\x00")
        assert ws.receive_bytes() == b"\x01\x00"
        assert ws.receive_json() == {"type": "turn", "user": "Hello", "companion": "Hi"}
        for _ in range(100):
            if len(saved) == 2:
                break
            time.sleep(0.02)
        # The test client cancels the server on exit, so hang up first and let it finish.
        ws.close()
        time.sleep(0.3)
    assert saved == [("u1", "user", "Hello", "voice"), ("u1", "companion", "Hi", "voice")]


def test_call_from_another_site_rejected():
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/call", headers={"origin": "http://evil.example"}):
            pass


def test_live_client_uses_an_api_version_that_serves_calls(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_LIVE_API_VERSION", raising=False)
    services.live_llm.cache_clear()
    assert services.live_llm()._api_client._http_options.api_version == "v1beta"
    services.live_llm.cache_clear()


def test_voice_and_style_choice(monkeypatch):
    from backend import voice

    monkeypatch.setattr(services, "memories", lambda uid: [])
    monkeypatch.setattr(services, "history", lambda uid: [])
    chosen = lambda config: config.speech_config.voice_config.prebuilt_voice_config.voice_name
    assert chosen(voice.live_config("u1", "Puck", "calm")) == "Puck"
    assert chosen(voice.live_config("u1", "unknown", "calm")) == "Aoede"
    assert "unhurried" in voice.live_config("u1", "Puck", "calm").system_instruction
