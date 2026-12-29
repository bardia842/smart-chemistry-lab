import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("AI_MODE", "guest")

from database.database_manager import DatabaseManager
from modules.ai_assistant.assistant import Assistant
from modules.ai_assistant.context_manager import ContextManager
from modules.ai_assistant.providers import GuestChatGPTProvider

CANDIDATE_MODELS = [
    os.environ.get("AI_GUEST_MODEL", ""),
    "auto",
    "gpt-4o-mini",
    "text-davinci-002-render-sha",
]


def try_models():
    errors = []
    seen = []
    for model in CANDIDATE_MODELS:
        if not model or model in seen:
            continue
        seen.append(model)
        provider = GuestChatGPTProvider()
        messages = [
            {"role": "system", "content": "تو دستیار شیمی هستی. پاسخ را بسیار کوتاه بده."},
            {"role": "user", "content": "فقط بنویس: اتصال برقرار است"},
        ]
        try:
            result = provider.complete(messages, model=model)
        except Exception as exc:
            errors.append(f"model={model}: {exc}")
            print(f"[ai-live] model {model!r} failed: {exc}")
            continue
        text = result[0] if isinstance(result, tuple) else result
        if text and text.strip():
            print(f"[ai-live] connectivity OK with model {model!r}: {text.strip()[:200]!r}")
            return model, text, errors
        errors.append(f"model={model}: empty response")
    return None, "", errors


def main():
    result_path = Path("ai_live_result.json")
    payload = {"ok": False, "stage": "start"}
    model, _probe_text, probe_errors = try_models()
    if model is None:
        payload.update({"stage": "connectivity", "errors": probe_errors})
        result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print("[ai-live] FAIL: guest endpoint connectivity failed")
        for error in probe_errors:
            print(f" - {error}")
        return 1
    payload.update({"stage": "connectivity", "model": model, "probe_errors": probe_errors})

    os.environ["AI_GUEST_MODEL"] = model
    tmp_dir = Path(tempfile.mkdtemp(prefix="smart-chemistry-lab-ai-"))
    db = DatabaseManager(str(tmp_dir / "ai_live.db"))
    try:
        context = ContextManager(db)
        provider = GuestChatGPTProvider()
        assistant = Assistant(provider=provider, context_manager=context, database_manager=db)
        session_id = context.create_session("live-ai-test")
        experiment = {
            "acid_name": "sample acid",
            "acid_concentration": 0.1,
            "acid_volume_ml": 25.0,
            "base_name": "sample base",
            "base_concentration": 0.1,
            "base_volume_ml": 10.0,
            "temperature_c": 25.0,
        }
        first = assistant.ask("خنثی‌سازی اسید و باز چیست؟ در یک جمله کوتاه پاسخ بده.", experiment, session_id=session_id)
        print(f"[ai-live] first turn ok={first.get('ok')} raw_len={len(first.get('raw_text') or '')}")
        time.sleep(2)
        second = assistant.ask("در پیام قبلی من دقیقاً چه پرسیدم؟ همان پرسش را تکرار کن.", experiment, session_id=session_id)
        print(f"[ai-live] second turn ok={second.get('ok')} raw_len={len(second.get('raw_text') or '')}")
        print(f"[ai-live] first raw: {(first.get('raw_text') or '')[:300]!r}")
        print(f"[ai-live] second raw: {(second.get('raw_text') or '')[:300]!r}")

        history = db.list_chat_messages(session_id)
        roles = [message.role for message in history]
        guest_state = context.get_guest_state(session_id)
        payload.update(
            {
                "stage": "memory",
                "session_id": session_id,
                "first_ok": bool(first.get("ok")),
                "second_ok": bool(second.get("ok")),
                "first_text_len": len(first.get("raw_text") or ""),
                "second_text_len": len(second.get("raw_text") or ""),
                "history_roles": roles,
                "user_turns": roles.count("user"),
                "assistant_turns": roles.count("assistant"),
                "guest_conversation_id_present": bool(guest_state.get("conversation_id")),
                "guest_parent_id_present": bool(guest_state.get("parent_id")),
            }
        )
        memory_ok = (
            payload["first_text_len"] > 0
            and payload["second_text_len"] > 0
            and payload["user_turns"] >= 2
            and payload["assistant_turns"] >= 2
        )
        payload["ok"] = bool(memory_ok)
        result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[ai-live] memory_ok={memory_ok} payload={json.dumps(payload, ensure_ascii=False)}")
        return 0 if memory_ok else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
