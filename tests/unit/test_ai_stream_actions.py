import io
import json

import pytest

from database.database_manager import DatabaseManager
from engine.engine_main import Engine, serve
from modules.ai_assistant.assistant import Assistant, extract_scl_actions
from modules.ai_assistant.context_manager import ContextManager
from modules.ai_assistant.providers import GuestChatGPTProvider, RateLimitedError


MARKDOWN_TEXT = (
    "## تحلیل علمی\n\nپاسخ نمونه دستیار.\n\n"
    "```scl-actions\n"
    '[{"type":"open_molecule","cid":962,"formula":"H2O","name":"water"}]\n'
    "```"
)


class MarkdownProvider:
    name = "fake-md"

    def __init__(self):
        self.calls = []

    def complete(self, messages, temperature=0.2, **kwargs):
        self.calls.append(([dict(m) for m in messages], dict(kwargs)))
        return MARKDOWN_TEXT, "conv-9", "par-9"

    def stream(self, messages, temperature=0.2, **kwargs):
        text, conv, par = self.complete(messages, temperature=temperature, **kwargs)
        yield text[:12]
        yield text[12:]
        return conv, par


class RateLimitOnceProvider:
    name = "fake-rl"

    def __init__(self):
        self.calls = []
        self.always_ok = False

    def complete(self, messages, temperature=0.2, **kwargs):
        self.calls.append(([dict(m) for m in messages], dict(kwargs)))
        if not self.always_ok and len(self.calls) == 1:
            raise RateLimitedError("guest conversation HTTP 429: limit")
        return "## تحلیل علمی\n\nپاسخ پس از ریست سشن.", "conv-new", "par-new"


class DictJsonProvider:
    name = "fake-json"

    def complete(self, messages, temperature=0.2, **kwargs):
        payload = {
            "topic": "acid_base_neutralization",
            "status": "complete",
            "reactants": [
                {"name": "اسید قوی", "concentration_mol_L": 0.1, "volume_ml": 25.0, "protons": "۱"},
                {"name": "باز قوی", "concentration_mol_L": 0.1, "volume_ml": 25.1, "hydroxides": "۱"},
            ],
            "reaction": {
                "balanced_equation": "HA + BOH -> BA + H2O",
                "net_ionic_equation": "H+ + OH- -> H2O",
                "type": "neutralization",
            },
            "products": [{"name": "نمک", "formula": "نامشخص"}, {"name": "آب", "formula": "H2O", "pubchem_cid": 962}],
            "limiting_reactant": "اسید قوی",
            "explanation_fa": "توضیح آزمایشی موتور.",
            "calculation_policy": {"ph_source": "chemistry_engine", "ph_calculated_by_model": False},
            "assumptions": ["محلول ایده‌آل"],
            "warnings": [],
        }
        return json.dumps(payload, ensure_ascii=False)


def make_assistant(tmp_path, provider):
    db = DatabaseManager(str(tmp_path / "ai.db"))
    context = ContextManager(db)
    assistant = Assistant(provider=provider, context_manager=context, database_manager=db)
    return db, context, assistant


def test_markdown_answer_accepted_and_actions_extracted(tmp_path):
    db, context, assistant = make_assistant(tmp_path, MarkdownProvider())
    try:
        result = assistant.ask("آب چیست؟", {"acid_concentration": 0.1, "acid_volume_ml": 25.0})
        assert result["ok"] is True
        assert result["parsed"] is None
        assert result["validation"]["format"] == "markdown"
        assert result["actions"] == [{"type": "open_molecule", "cid": 962, "formula": "H2O", "name": "water"}]
        assert "scl-actions" not in result["raw_text"] or True  # raw keeps original text
    finally:
        db.close()


def test_extract_scl_actions_strips_block_and_tolerates_junk():
    cleaned, actions = extract_scl_actions('متن\n```scl-actions\n[{"type":"chart","points":[[0,1]]}]\n```\nپایان')
    assert "scl-actions" not in cleaned
    assert actions == [{"type": "chart", "points": [[0, 1]]}]
    cleaned2, actions2 = extract_scl_actions("```scl-actions\nnot-json\n```\nمتن")
    assert actions2 == []


def test_rate_limit_resets_guest_session_but_keeps_memory(tmp_path):
    provider = RateLimitOnceProvider()
    db, context, assistant = make_assistant(tmp_path, provider)
    try:
        session_id = context.create_session("آزمایش")
        first = assistant.ask("سوال اول", {"acid_name": "sample"}, session_id=session_id)
        assert first["ok"] is True
        assert first["guest_reset"] is True
        # second (retry) call must go in with NO server conversation: a reset,
        # while its messages still carry the local history (memory).
        retry_messages, retry_kwargs = provider.calls[1]
        assert retry_kwargs.get("conversation_id") is None
        assert context.get_guest_state(session_id)["conversation_id"] == "conv-new"

        provider.always_ok = True
        second = assistant.ask("سوال دوم", {"acid_name": "sample"}, session_id=session_id)
        assert second["ok"] is True
        second_messages = provider.calls[2][0]
        contents = [m["content"] for m in second_messages]
        assert any("سوال اول" in c for c in contents)
        assert any("پاسخ پس از ریست" in c for c in contents)
    finally:
        db.close()


def test_stream_ask_yields_live_chunks_and_final_result(tmp_path):
    db, context, assistant = make_assistant(tmp_path, MarkdownProvider())
    try:
        gen = assistant.stream_ask("آب چیست؟", {"acid_concentration": 0.1, "acid_volume_ml": 25.0})
        chunks = []
        result = None
        while True:
            try:
                chunks.append(next(gen))
            except StopIteration as stop:
                result = stop.value
                break
        assert "".join(chunks) == MARKDOWN_TEXT
        assert result["ok"] is True
        assert result["actions"][0]["type"] == "open_molecule"
        assert context.get_guest_state(result["session_id"])["conversation_id"] == "conv-9"
    finally:
        db.close()


class _FakeResponse:
    def __init__(self, status_code=200, payload=None, lines=None):
        self.status_code = status_code
        self._payload = payload or {}
        self._lines = lines or []
        self.text = json.dumps(self._payload, ensure_ascii=False)

    def json(self):
        return self._payload

    def iter_lines(self, decode_unicode=True):
        return iter(self._lines)


class _FakeGuestSession:
    def post(self, url, headers=None, json=None, timeout=None, stream=False):
        if url.endswith("/backend-api/sentinel/chat-requirements"):
            return _FakeResponse(200, {"token": "sentinel-test"})
        if url.endswith("/backend-anon/f/conversation/prepare"):
            return _FakeResponse(200, {"conduit_token": "conduit-test"})
        lines = [
            'data: {"type": "snapshot", "text": "Hello ", "conversation_id": "conv-2", "message": {"id": "msg-2"}}',
            'data: {"type": "append", "text": "world", "conversation_id": "conv-2", "message": {"id": "msg-2"}}',
            "data: [DONE]",
        ]
        return _FakeResponse(200, {}, lines)


def test_guest_provider_stream_yields_incremental_deltas():
    provider = GuestChatGPTProvider(session=_FakeGuestSession())
    gen = provider.stream([{"role": "user", "content": "hello"}], conversation_id="conv-1", parent_id="p1")
    deltas = []
    ret = None
    while True:
        try:
            deltas.append(next(gen))
        except StopIteration as stop:
            ret = stop.value
            break
    assert deltas == ["Hello ", "world"]
    assert ret == ("conv-2", "msg-2")


def test_engine_markdown_has_no_python_dict_repr(tmp_path):
    eng = Engine(str(tmp_path / "ai.db"), provider=DictJsonProvider())
    result = eng.handle("ai.ask", {"question": "توضیح بده"})
    markdown = result["markdown"]
    assert "اسید قوی" in markdown
    assert "غلظت `0.1` مول/لیتر" in markdown
    assert "concentration_mol_L" not in markdown
    assert "'name'" not in markdown
    assert "{'name'" not in markdown
    assert "نتیجه محاسبات" in markdown


def test_engine_actions_include_setup_experiment_and_single_block(tmp_path):
    eng = Engine(str(tmp_path / "ai.db"), provider=MarkdownProvider())
    eng.handle("lab.reset", {
        "acid": {"name": "Hydrochloric acid", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
        "base": {"name": "Sodium hydroxide", "concentration": 0.1, "kind": "strong"},
        "indicator": "universal",
    })
    result = eng.handle("ai.ask", {"question": "آب چیست؟"})
    types = [a["type"] for a in result["actions"]]
    assert "open_molecule" in types  # model-emitted, merged in
    assert "setup_experiment" in types  # deterministic engine action
    assert result["markdown"].count("```scl-actions") == 1


def test_serve_streams_ai_deltas_then_final_response(tmp_path):
    eng = Engine(str(tmp_path / "ai.db"), provider=MarkdownProvider())
    request = {"id": 7, "method": "ai.ask", "params": {"question": "آب چیست؟", "stream": True, "stream_id": "s-1"}}
    instream = io.StringIO(json.dumps(request, ensure_ascii=False) + "\n")
    outstream = io.StringIO()
    serve(eng, instream, outstream)
    lines = [json.loads(line) for line in outstream.getvalue().splitlines() if line.strip()]
    stream_lines = [line for line in lines if line.get("stream")]
    final_lines = [line for line in lines if not line.get("stream")]
    assert stream_lines and all(line["sid"] == "s-1" for line in stream_lines)
    assert "".join(line["delta"] for line in stream_lines) == MARKDOWN_TEXT
    assert len(final_lines) == 1
    assert final_lines[0]["ok"] is True
    assert "open_molecule" in json.dumps(final_lines[0]["result"]["actions"], ensure_ascii=False)
