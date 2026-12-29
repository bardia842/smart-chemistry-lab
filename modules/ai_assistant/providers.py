import json
import os
import time
import uuid

import requests


class AIProvider:
    name = "abstract"

    def is_configured(self) -> bool:
        raise NotImplementedError

    def complete(self, messages, temperature=0.2, **kwargs):
        raise NotImplementedError

    def stream(self, messages, temperature=0.2, **kwargs):
        text = self.complete(messages, temperature=temperature, **kwargs)
        yield text


class OpenAICompatibleProvider(AIProvider):
    name = "openai-compatible"

    def __init__(self, api_url=None, api_key=None, model=None, session=None):
        self.api_url = api_url or os.environ.get("AI_API_URL", "https://api.openai.com/v1/chat/completions")
        self.api_key = api_key if api_key is not None else os.environ.get("AI_API_KEY", "")
        self.model = model or os.environ.get("AI_MODEL", "gpt-4o-mini")
        self.session = session or requests.Session()
        self.timeout = (10, 120)

    def is_configured(self) -> bool:
        return bool(self.api_key) and bool(self.api_url)

    def _headers(self):
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def complete(self, messages, temperature=0.2, json_mode=False, **kwargs):
        if not self.is_configured():
            raise RuntimeError("OpenAICompatibleProvider not configured: set AI_API_URL and AI_API_KEY")
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        resp = self.session.post(
            self.api_url, headers=self._headers(), json=payload, timeout=self.timeout
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def stream(self, messages, temperature=0.2, **kwargs):
        if not self.is_configured():
            raise RuntimeError("OpenAICompatibleProvider not configured")
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        resp = self.session.post(
            self.api_url, headers=self._headers(), json=payload, timeout=self.timeout, stream=True
        )
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line[len("data:"):].strip()
            if data == "[DONE]":
                break
            try:
                event = json.loads(data)
            except json.JSONDecodeError:
                continue
            delta = event.get("choices", [{}])[0].get("delta", {}).get("content")
            if delta:
                yield delta


class GuestChatGPTProvider(AIProvider):
    name = "chatgpt-android-guest"

    def __init__(self, base_url=None, device_id=None, session=None, timeout=(15, 180)):
        self.base_url = (base_url or os.environ.get("AI_GUEST_BASE_URL",
                       "https://android.chat.openai.com")).rstrip("/")
        self.device_id = device_id or os.environ.get("AI_GUEST_DEVICE_ID") or f"device-{uuid.uuid4()}"
        self.session = session or requests.Session()
        self.timeout = timeout
        self._sentinel = None
        self._user_agent = (
            "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0 Mobile"
        )

    def is_configured(self) -> bool:
        return True

    def _headers(self, with_auth=True):
        headers = {
            "Content-Type": "application/json",
            "User-Agent": self._user_agent,
            "Accept": "application/json, text/event-stream",
            "OAI-Device-Id": self.device_id,
        }
        if with_auth and self._sentinel:
            headers["Authorization"] = f"Bearer {self._sentinel}"
        return headers

    def _require_sentinel(self):
        if self._sentinel:
            return
        url = f"{self.base_url}/backend-anon/chat-requirements"
        resp = self.session.post(
            url, headers=self._headers(with_auth=False), json={}, timeout=self.timeout
        )
        resp.raise_for_status()
        data = resp.json()
        self._sentinel = (
            data.get("token")
            or data.get("chat_token")
            or data.get("sentiel_token")
            or data.get("sentinel")
        )
        if not self._sentinel:
            raise RuntimeError("could not obtain sentinel token from guest endpoint")

    def _build_body(self, messages, conversation_id, parent_id, model, temperature):
        system_text = ""
        history = []
        last_user = None
        for m in messages:
            role = m.get("role")
            content = m.get("content", "")
            if role == "system":
                system_text = content
            elif role == "user":
                last_user = content
            else:
                history.append({"role": role, "content": content})
        message_id = str(uuid.uuid4())
        body = {
            "messages": [
                {
                    "id": message_id,
                    "author": {"role": "user"},
                    "content": {"content_type": "text", "parts": [last_user]},
                    "metadata": {"serialization_metadata": {}},
                }
            ],
            "parent_message_id": parent_id or str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "model": model or "text-davinci-002-render-sha",
            "system_message": system_text,
            "temperature": temperature,
            "history": history,
            "timezone_offset_min": 0,
            "supported_encodings": ["utf-8"],
        }
        return body, message_id

    @staticmethod
    def _reconstruct(frames):
        snapshot = ""
        parts = []
        for frame in frames:
            ftype = frame.get("type") or frame.get("message", {}).get("status")
            content = (
                frame.get("text")
                or frame.get("delta")
                or frame.get("message", {}).get("content", {}).get("parts", [None])[0]
                or frame.get("content", {}).get("parts", [None])[0]
            )
            if content is None:
                continue
            if ftype == "snapshot":
                snapshot = content
            else:
                parts.append(content)
        return (snapshot + "".join(parts)).strip() or snapshot.strip()

    def complete(self, messages, temperature=0.2, conversation_id=None, parent_id=None, model=None, **kwargs):
        self._require_sentinel()
        body, message_id = self._build_body(messages, conversation_id, parent_id, model, temperature)
        url = f"{self.base_url}/backend-api/conversation"
        resp = self.session.post(
            url, headers=self._headers(), json=body, timeout=self.timeout, stream=True
        )
        resp.raise_for_status()
        frames = []
        new_conv_id = conversation_id
        new_parent = message_id
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            data = line[len("data:"):].strip()
            if data == "[DONE]":
                break
            try:
                frame = json.loads(data)
            except json.JSONDecodeError:
                continue
            conv = frame.get("conversation_id")
            if conv:
                new_conv_id = conv
            parent = frame.get("message", {}).get("id")
            if parent:
                new_parent = parent
            frames.append(frame)
        text = self._reconstruct(frames)
        return text, new_conv_id, new_parent

    def stream(self, messages, temperature=0.2, conversation_id=None, parent_id=None, model=None, **kwargs):
        text, conv, parent = self.complete(
            messages, temperature=temperature, conversation_id=conversation_id,
            parent_id=parent_id, model=model, **kwargs
        )
        yield text


def get_provider(mode: str = None):
    mode = (mode or os.environ.get("AI_MODE", "auto")).lower()
    guest = GuestChatGPTProvider()
    openai = OpenAICompatibleProvider()
    if mode == "openai":
        return openai
    if mode == "guest":
        return guest
    if openai.is_configured():
        return openai
    return guest
