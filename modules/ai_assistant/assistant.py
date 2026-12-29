import json
import re

from .context_manager import ContextManager
from .providers import RateLimitedError, get_provider
from ..virtual_lab.simulation import kw_at_temperature, solve_acid_base_ph

_SCL_ACTIONS_RE = re.compile(r"```scl-actions\s*\n(.*?)```", re.DOTALL)


def extract_scl_actions(text):
    """Split a ```scl-actions JSON block out of model markdown.

    Returns (cleaned_text, actions). Actions are dicts with a "type" key the
    desktop UI turns into applyable cards (add material, set up experiment,
    draw chart, open molecule)."""
    if not text:
        return text or "", []
    actions = []

    def _repl(match):
        try:
            data = json.loads(match.group(1).strip())
        except (TypeError, ValueError):
            return ""
        if isinstance(data, dict):
            data = [data]
        if isinstance(data, list):
            actions.extend(a for a in data if isinstance(a, dict) and a.get("type"))
        return ""

    cleaned = _SCL_ACTIONS_RE.sub(_repl, text)
    tmp = cleaned.strip()
    tmp = re.sub(r"\n{3,}", "\n\n", tmp)
    return tmp, actions


class Assistant:
    def __init__(self, provider=None, context_manager=None, database_manager=None):
        self.provider = provider or get_provider()
        self.context_manager = context_manager or ContextManager(database_manager)
        self.db = database_manager

    def _failure(self, session_id, experiment_context, exc, guest_reset=False):
        return {
            "session_id": session_id,
            "ok": False,
            "error": str(exc),
            "raw_text": "",
            "parsed": None,
            "validation": {"ok": False, "errors": [str(exc)]},
            "internal_computation": self._compute_internal(experiment_context),
            "actions": [],
            "guest_reset": guest_reset,
        }

    def _reset_guest(self, session_id):
        """Drop the server-side guest conversation after a 429.

        Local memory is untouched: build_messages replays the full DB history
        and the provider injects that transcript into the fresh conversation,
        so the assistant keeps context across the reset."""
        self.context_manager.set_guest_state(session_id, None, None)
        return {"conversation_id": None, "parent_id": None}

    def _finish(self, session_id, experiment_context, full_text, guest_reset=False):
        cleaned, actions = extract_scl_actions(full_text or "")
        parsed = self._safe_parse(cleaned)
        if isinstance(parsed, dict):
            validation = self.validate(parsed)
        elif cleaned.strip():
            validation = {"ok": True, "errors": [], "format": "markdown"}
        else:
            validation = {"ok": False, "errors": ["empty response"]}
        if self.db is not None:
            self.context_manager.add_assistant_message(
                session_id, full_text or "",
                model=getattr(self.provider, "model", self.provider.name),
                validated=validation["ok"],
            )
        return {
            "session_id": session_id,
            "ok": validation["ok"],
            "error": None,
            "raw_text": full_text or "",
            "parsed": parsed,
            "validation": validation,
            "internal_computation": self._compute_internal(experiment_context),
            "actions": actions,
            "guest_reset": guest_reset,
        }

    def ask(self, question: str, experiment_context: dict = None, session_id: str = None):
        if experiment_context is None:
            experiment_context = {}
        if session_id is None:
            session_id = self.context_manager.create_session(
                experiment_context.get("project_name", "session")
            )
        if self.db is not None:
            self.context_manager.add_user_message(session_id, question)
        messages = self.context_manager.build_messages(experiment_context, question, session_id=session_id)
        guest = self.context_manager.get_guest_state(session_id)
        guest_reset = False
        try:
            result = self.provider.complete(
                messages,
                temperature=0.2,
                conversation_id=guest.get("conversation_id"),
                parent_id=guest.get("parent_id"),
            )
        except RateLimitedError as exc:
            guest = self._reset_guest(session_id)
            guest_reset = True
            try:
                result = self.provider.complete(
                    messages, temperature=0.2,
                    conversation_id=None, parent_id=None,
                )
            except RateLimitedError as exc2:
                return self._failure(session_id, experiment_context, f"RATE_LIMITED: {exc2}", guest_reset=True)
            except Exception as exc2:  # noqa: BLE001
                return self._failure(session_id, experiment_context, exc2, guest_reset=True)
        except Exception as exc:  # noqa: BLE001
            return self._failure(session_id, experiment_context, exc)
        if isinstance(result, tuple):
            text, conv_id, parent_id = result
            self.context_manager.set_guest_state(session_id, conv_id, parent_id)
        else:
            text = result
        return self._finish(session_id, experiment_context, text, guest_reset=guest_reset)

    def stream_ask(self, question: str, experiment_context: dict = None, session_id: str = None):
        """Yield text deltas as the provider produces them.

        Returns the same result dict as ask() (via StopIteration value)."""
        if experiment_context is None:
            experiment_context = {}
        if session_id is None:
            session_id = self.context_manager.create_session(
                experiment_context.get("project_name", "session")
            )
        if self.db is not None:
            self.context_manager.add_user_message(session_id, question)
        messages = self.context_manager.build_messages(experiment_context, question, session_id=session_id)
        guest = self.context_manager.get_guest_state(session_id)
        guest_reset = False
        chunks = []
        stream_ret = None
        yielded = False
        rate_limited_exc = None
        for attempt in (0, 1):
            try:
                stream_fn = getattr(self.provider, "stream", None)
                if not callable(stream_fn):
                    raise NotImplementedError("provider has no stream")
                gen = stream_fn(
                    messages, temperature=0.2,
                    conversation_id=guest.get("conversation_id"),
                    parent_id=guest.get("parent_id"),
                )
                while True:
                    try:
                        chunk = next(gen)
                    except StopIteration as stop:
                        stream_ret = stop.value
                        break
                    yielded = True
                    chunks.append(chunk)
                    yield chunk
                break
            except NotImplementedError:
                try:
                    res = self.provider.complete(
                        messages, temperature=0.2,
                        conversation_id=guest.get("conversation_id"),
                        parent_id=guest.get("parent_id"),
                    )
                except RateLimitedError as exc:
                    if attempt == 0 and not yielded:
                        guest = self._reset_guest(session_id)
                        guest_reset = True
                        continue
                    rate_limited_exc = exc
                    break
                if isinstance(res, tuple):
                    text = res[0]
                    stream_ret = (res[1], res[2])
                else:
                    text = res
                yielded = True
                chunks.append(text)
                yield text
                break
            except RateLimitedError as exc:
                if yielded or attempt == 1:
                    rate_limited_exc = exc
                    break
                guest = self._reset_guest(session_id)
                guest_reset = True
                continue
        full = "".join(chunks)
        if isinstance(stream_ret, tuple) and len(stream_ret) == 2:
            self.context_manager.set_guest_state(session_id, stream_ret[0], stream_ret[1])
        if rate_limited_exc is not None:
            failure = self._failure(
                session_id, experiment_context,
                f"RATE_LIMITED: {rate_limited_exc}", guest_reset=True,
            )
            failure["raw_text"] = full
            if self.db is not None and full.strip():
                self.context_manager.add_assistant_message(
                    session_id, full,
                    model=getattr(self.provider, "model", self.provider.name),
                    validated=False,
                )
            return failure
        return self._finish(session_id, experiment_context, full, guest_reset=guest_reset)

    @staticmethod
    def _safe_parse(text):
        if not text:
            return None
        candidate = text.strip()
        if candidate.startswith("```"):
            candidate = candidate.split("```", 2)[1]
            if candidate.startswith("json"):
                candidate = candidate[4:]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            start = candidate.find("{")
            if start == -1:
                return None
            try:
                parsed, _end = json.JSONDecoder().raw_decode(candidate[start:])
                return parsed
            except json.JSONDecodeError:
                pass
            end = candidate.rfind("}")
            if end != -1 and end > start:
                try:
                    return json.loads(candidate[start:end + 1])
                except json.JSONDecodeError:
                    return None
            return None

    @staticmethod
    def validate(parsed) -> dict:
        errors = []
        if not isinstance(parsed, dict):
            return {"ok": False, "errors": ["response is not a JSON object"]}
        required = ["topic", "status", "reactants", "reaction", "products",
                    "limiting_reactant", "explanation_fa", "calculation_policy", "assumptions", "warnings"]
        for key in required:
            if key not in parsed:
                errors.append(f"missing key: {key}")
        if parsed.get("status") not in ("complete", "partial", "incomplete", None):
            errors.append("invalid status value")
        if not isinstance(parsed.get("reactants"), list):
            errors.append("reactants must be a list")
        if not isinstance(parsed.get("products"), list):
            errors.append("products must be a list")
        reaction = parsed.get("reaction")
        if not isinstance(reaction, dict) or not reaction.get("balanced_equation"):
            errors.append("reaction.balanced_equation missing")
        policy = parsed.get("calculation_policy")
        if isinstance(policy, dict) and policy.get("ph_calculated_by_model") is True:
            errors.append("model must not compute pH; set ph_calculated_by_model=false")
        return {"ok": len(errors) == 0, "errors": errors}

    def _compute_internal(self, experiment_context: dict) -> dict:
        try:
            acid_moles = float(experiment_context.get("acid_concentration", 0)) * \
                float(experiment_context.get("acid_volume_ml", 0)) / 1000.0
            base_moles = float(experiment_context.get("base_concentration", 0)) * \
                float(experiment_context.get("base_volume_ml", 0)) / 1000.0
            total_vol = (float(experiment_context.get("acid_volume_ml", 0)) +
                         float(experiment_context.get("base_volume_ml", 0))) / 1000.0
            if total_vol <= 0:
                return {"ph": None, "source": "chemistry_engine", "note": "volumes not provided"}
            ph = solve_acid_base_ph(
                acid_moles / total_vol,
                base_moles / total_vol,
                acid_kind=experiment_context.get("acid_kind", "strong"),
                acid_kas=experiment_context.get("acid_kas"),
                base_kind=experiment_context.get("base_kind", "strong"),
                base_kb=experiment_context.get("base_kb"),
                kw=kw_at_temperature(float(experiment_context.get("temperature_c", 25.0) or 25.0)),
            )
            return {"ph": ph, "source": "chemistry_engine"}
        except Exception:  # noqa: BLE001
            return {"ph": None, "source": "chemistry_engine", "note": "insufficient data"}
