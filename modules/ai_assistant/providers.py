import json
import os
import time
import uuid

_requests_module = None


def _load_requests():
    """Load `requests` lazily: it is only needed when an AI provider session
    is actually created, and importing it at module load dominated engine
    startup time (urllib3 chain)."""
    global _requests_module
    if _requests_module is None:
        import requests

        _requests_module = requests
    return _requests_module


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
        self.session = session or _load_requests().Session()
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


class RateLimitedError(RuntimeError):
    """The guest endpoint answered HTTP 429 (hourly message cap)."""


def _guest_http_error(resp, what: str):
    detail = (resp.text or "")[:300]
    if resp.status_code == 429:
        return RateLimitedError(f"guest {what} HTTP 429: {detail}")
    return RuntimeError(f"guest {what} HTTP {resp.status_code}: {detail}")


class GuestChatGPTProvider(AIProvider):
    name = "chatgpt-android-guest"

    def __init__(self, base_url=None, device_id=None, session=None, timeout=(15, 180)):
        self.base_url = (base_url or os.environ.get("AI_GUEST_BASE_URL",
                       "https://android.chat.openai.com")).rstrip("/")
        self.device_id = device_id or os.environ.get("AI_GUEST_DEVICE_ID") or str(uuid.uuid4())
        self.session = session or _load_requests().Session()
        self.timeout = timeout
        self._sentinel = None
        self._conduit = None
        self._user_agent = os.environ.get(
            "AI_GUEST_USER_AGENT",
            "ChatGPT/1.2026.321 (Android 14; Pixel 8; sdk=34)",
        )

    def is_configured(self) -> bool:
        return True

    def _headers(self, with_auth=True, accept="text/event-stream"):
        headers = {
            "Content-Type": "application/json",
            "User-Agent": self._user_agent,
            "Accept": accept,
            "OAI-Device-Id": self.device_id,
            "OAI-Client-Type": "android",
            "OAI-App-Brand": "chatgpt_android",
            "OAI-Language": "en-US",
        }
        if with_auth and self._sentinel:
            headers["OpenAI-Sentinel-Chat-Requirements-Token"] = self._sentinel
        if with_auth and getattr(self, "_conduit", None):
            headers["x-conduit-token"] = self._conduit
        return headers

    @staticmethod
    def _find_token(payload):
        if isinstance(payload, dict):
            for key in ("token", "chat_token", "sentinel_token", "sentinel"):
                value = payload.get(key)
                if value:
                    return str(value)
            for value in payload.values():
                found = GuestChatGPTProvider._find_token(value)
                if found:
                    return found
        elif isinstance(payload, list):
            for item in payload:
                found = GuestChatGPTProvider._find_token(item)
                if found:
                    return found
        return None

    def _require_sentinel(self):
        if self._sentinel:
            return
        url = f"{self.base_url}/backend-api/sentinel/chat-requirements"
        resp = self.session.post(
            url, headers=self._headers(with_auth=False, accept="application/json"),
            json={}, timeout=self.timeout,
        )
        if resp.status_code != 200:
            raise _guest_http_error(resp, "chat-requirements")
        self._sentinel = self._find_token(resp.json())
        if not self._sentinel:
            raise RuntimeError("could not obtain sentinel token from guest endpoint")

    def _require_conduit(self, conversation_id, parent_id, model):
        body = {
            "action": "next",
            "fork_from_shared_post": False,
            "parent_message_id": parent_id or "client-created-root",
            "model": model or os.environ.get("AI_GUEST_MODEL", "auto"),
            "timezone_offset_min": int(os.environ.get("AI_GUEST_TZ_OFFSET_MIN", "-210")),
            "timezone": os.environ.get("AI_GUEST_TIMEZONE", "Asia/Tehran"),
            "history_and_training_disabled": True,
            "conversation_mode": {"kind": "primary_assistant"},
            "system_hints": [],
            "supports_buffering": True,
            "supported_encodings": ["v1"],
        }
        if conversation_id:
            body["conversation_id"] = conversation_id
        url = f"{self.base_url}/backend-anon/f/conversation/prepare"
        resp = self.session.post(
            url, headers=self._headers(with_auth=False, accept="application/json"),
            json=body, timeout=self.timeout,
        )
        if resp.status_code != 200:
            raise _guest_http_error(resp, "conversation prepare")
        data = resp.json()
        self._conduit = data.get("conduit_token") or data.get("token")
        if not self._conduit:
            raise RuntimeError("could not obtain conduit token from guest endpoint")

    def _build_body(self, messages, conversation_id, parent_id, model, temperature):
        system_text = ""
        last_user = ""
        transcript = []
        for m in messages:
            role = m.get("role")
            content = m.get("content", "")
            if role == "system":
                system_text = content
            elif role == "user":
                last_user = content
                transcript.append(f"کاربر: {content}")
            elif role == "assistant":
                transcript.append(f"دستیار: {content}")
        if conversation_id:
            # Server-side conversation keeps its own memory.
            full_text = last_user
        elif len(transcript) > 1:
            # Fresh server conversation (first turn or after a rate-limit
            # reset): replay the locally stored history so the assistant
            # keeps its memory across the reset.
            blocks = []
            if system_text:
                blocks.append(system_text)
            blocks.append("[تاریخچه گفتگو]\n" + "\n\n".join(transcript))
            full_text = "\n\n".join(blocks)
        else:
            full_text = f"{system_text}\n\n{last_user}" if system_text else last_user
        message_id = str(uuid.uuid4())
        body = {
            "action": "next",
            "messages": [
                {
                    "id": message_id,
                    "author": {"role": "user"},
                    "create_time": time.time(),
                    "content": {"content_type": "text", "parts": [full_text]},
                    "metadata": {
                        "selected_github_repos": [],
                        "selected_all_github_repos": False,
                        "serialization_metadata": {"custom_symbol_offsets": []},
                    },
                }
            ],
            "parent_message_id": parent_id or "client-created-root",
            "model": model or os.environ.get("AI_GUEST_MODEL", "auto"),
            "timezone_offset_min": int(os.environ.get("AI_GUEST_TZ_OFFSET_MIN", "-210")),
            "timezone": os.environ.get("AI_GUEST_TIMEZONE", "Asia/Tehran"),
            "history_and_training_disabled": True,
            "conversation_mode": {"kind": "primary_assistant"},
            "enable_message_followups": True,
            "system_hints": [],
            "supports_buffering": True,
            "supported_encodings": ["v1"],
            "client_contextual_info": {
                "is_dark_mode": True,
                "time_since_loaded": 5,
                "page_height": 900,
                "page_width": 1440,
                "pixel_ratio": 1,
                "screen_height": 1080,
                "screen_width": 1920,
            },
            "paragen_cot_summary_display_override": "allow",
            "force_parallel_switch": "auto",
        }
        if conversation_id:
            body["conversation_id"] = conversation_id
        return body, message_id

    @staticmethod
    def _is_text_path(path):
        path = str(path or "")
        return path in ("", "/message/content/parts/0") or path.endswith("/message/content/parts/0")

    @staticmethod
    def _flatten_frames(frames):
        flattened = []
        for frame in frames or []:
            if isinstance(frame, dict) and frame.get("o") == "patch" and isinstance(frame.get("v"), list):
                flattened.extend(GuestChatGPTProvider._flatten_frames(frame["v"]))
            elif (
                isinstance(frame, dict)
                and frame.get("o") in ("append", "patch_append")
                and isinstance(frame.get("v"), str)
                and GuestChatGPTProvider._is_text_path(frame.get("p", ""))
            ):
                flattened.append({"text": frame["v"]})
            else:
                flattened.append(frame)
        return flattened

    @staticmethod
    def _parts0_from_message(message_obj):
        if not isinstance(message_obj, dict):
            return None
        content = message_obj.get("content")
        if isinstance(content, dict):
            parts = content.get("parts")
            if isinstance(parts, list) and parts and isinstance(parts[0], str):
                return parts[0]
        return None

    @staticmethod
    def _apply_frames(frames, strip=True):
        text = ""
        message_state = {}

        def set_from_message(msg):
            nonlocal text, message_state
            if isinstance(msg, dict) and msg:
                message_state = msg
                author = msg.get("author")
                role = author.get("role") if isinstance(author, dict) else None
                if role in (None, "assistant"):
                    part0 = GuestChatGPTProvider._parts0_from_message(msg)
                    if part0:
                        text = part0

        def apply(item):
            nonlocal text, message_state
            if not isinstance(item, dict):
                return
            op = item.get("o")
            path = item.get("p", "") or ""
            value = item.get("v")
            if isinstance(value, dict) and isinstance(value.get("message"), dict):
                set_from_message(value["message"])
                return
            if isinstance(value, list) and op in (None, "patch"):
                for sub in value:
                    apply(sub)
                return
            if op in ("append", "patch_append"):
                if isinstance(value, str) and GuestChatGPTProvider._is_text_path(path):
                    text += value
                return
            if op in ("add", "replace", "set"):
                if path == "/message" and isinstance(value, dict):
                    set_from_message(value)
                elif GuestChatGPTProvider._is_text_path(path) and isinstance(value, str):
                    text = value
                elif path == "/message/content/parts" and isinstance(value, list) and value and isinstance(value[0], str):
                    text = value[0]
                elif path == "/message/content" and isinstance(value, dict):
                    parts = value.get("parts")
                    if isinstance(parts, list) and parts and isinstance(parts[0], str):
                        text = parts[0]
                return
            if op:
                return
            if isinstance(item.get("message"), dict):
                part0 = GuestChatGPTProvider._parts0_from_message(item["message"])
                if part0:
                    set_from_message(item["message"])
                    return
                if item["message"]:
                    message_state = item["message"]
            if isinstance(item.get("content"), dict):
                part0 = GuestChatGPTProvider._parts0_from_message(item)
                if part0:
                    text = part0
                return
            for key in ("text", "delta"):
                val = item.get(key)
                if isinstance(val, str) and val:
                    if text and val.startswith(text):
                        text = val
                    elif text and val in text and len(val) > 20:
                        pass
                    else:
                        text += val
                    return
            if isinstance(value, str) and value:
                text += value

        for frame in frames or []:
            apply(frame)
        clean = text.strip() if strip else text
        if clean.startswith("<escape>"):
            clean = clean[len("<escape>"):]
        if clean.endswith("</escape>"):
            clean = clean[: -len("</escape>")]
        return (clean.strip() if strip else clean), message_state

    @staticmethod
    def _reconstruct(frames):
        text, _state = GuestChatGPTProvider._apply_frames(frames)
        return text

    def _stream_conversation(self, messages, temperature=0.2, conversation_id=None, parent_id=None, model=None):
        """Yield incremental text deltas; return (text, conv_id, parent_id)."""
        self._require_sentinel()
        self._require_conduit(conversation_id, parent_id, model)
        body, message_id = self._build_body(messages, conversation_id, parent_id, model, temperature)
        url = f"{self.base_url}/backend-anon/f/conversation"
        resp = self.session.post(
            url, headers=self._headers(), json=body, timeout=self.timeout, stream=True
        )
        if resp.status_code != 200:
            raise _guest_http_error(resp, "conversation")
        frames = []
        new_conv_id = conversation_id
        new_parent = message_id
        sent = ""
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
            if not isinstance(frame, dict):
                continue
            conv = frame.get("conversation_id")
            if conv:
                new_conv_id = conv
            message_obj = frame.get("message") if isinstance(frame.get("message"), dict) else {}
            parent = message_obj.get("id") or frame.get("message_id")
            if parent:
                new_parent = parent
            frames.append(frame)
            text_now, _state = self._apply_frames(frames, strip=False)
            if text_now.startswith(sent) and len(text_now) > len(sent):
                yield text_now[len(sent):]
                sent = text_now
            elif text_now != sent:
                sent = text_now
        text, message_state = self._apply_frames(frames)
        if isinstance(message_state, dict):
            if message_state.get("conversation_id"):
                new_conv_id = message_state["conversation_id"]
            if message_state.get("id"):
                new_parent = message_state["id"]
        capture_path = os.environ.get("AI_GUEST_CAPTURE_FRAMES")
        if capture_path:
            try:
                records = []
                if os.path.exists(capture_path):
                    with open(capture_path, "r", encoding="utf-8") as fh:
                        records = json.load(fh)
                records.append(
                    {
                        "model": model or os.environ.get("AI_GUEST_MODEL", "auto"),
                        "conversation_id": new_conv_id,
                        "parent_id": new_parent,
                        "frames": frames,
                    }
                )
                with open(capture_path, "w", encoding="utf-8") as fh:
                    json.dump(records, fh, ensure_ascii=False)
            except Exception:
                pass
        return text, new_conv_id, new_parent

    def complete(self, messages, temperature=0.2, conversation_id=None, parent_id=None, model=None, **kwargs):
        gen = self._stream_conversation(
            messages, temperature=temperature, conversation_id=conversation_id,
            parent_id=parent_id, model=model, **kwargs
        )
        try:
            while True:
                next(gen)
        except StopIteration as stop:
            return stop.value

    def stream(self, messages, temperature=0.2, conversation_id=None, parent_id=None, model=None, **kwargs):
        gen = self._stream_conversation(
            messages, temperature=temperature, conversation_id=conversation_id,
            parent_id=parent_id, model=model, **kwargs
        )
        try:
            while True:
                yield next(gen)
        except StopIteration as stop:
            value = stop.value
            if isinstance(value, tuple) and len(value) == 3:
                return value[1], value[2]
            return None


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
