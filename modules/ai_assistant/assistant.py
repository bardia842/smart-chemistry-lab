import json

from .context_manager import ContextManager
from .providers import get_provider
from ..virtual_lab.simulation import kw_at_temperature, solve_acid_base_ph


class Assistant:
    def __init__(self, provider=None, context_manager=None, database_manager=None):
        self.provider = provider or get_provider()
        self.context_manager = context_manager or ContextManager(database_manager)
        self.db = database_manager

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
        try:
            result = self.provider.complete(
                messages,
                temperature=0.2,
                conversation_id=guest.get("conversation_id"),
                parent_id=guest.get("parent_id"),
            )
        except Exception as exc:
            return {
                "session_id": session_id,
                "ok": False,
                "error": f"provider failure: {exc}",
                "raw_text": "",
                "parsed": None,
                "validation": {"ok": False, "errors": [str(exc)]},
                "internal_computation": self._compute_internal(experiment_context),
            }
        if isinstance(result, tuple):
            text, conv_id, parent_id = result
            self.context_manager.set_guest_state(session_id, conv_id, parent_id)
        else:
            text = result
        parsed = self._safe_parse(text)
        validation = self.validate(parsed)
        if self.db is not None:
            self.context_manager.add_assistant_message(
                session_id, text, model=getattr(self.provider, "model", self.provider.name), validated=validation["ok"]
            )
        internal = self._compute_internal(experiment_context)
        return {
            "session_id": session_id,
            "ok": validation["ok"],
            "raw_text": text,
            "parsed": parsed,
            "validation": validation,
            "internal_computation": internal,
        }

    def stream_ask(self, question: str, experiment_context: dict = None, session_id: str = None):
        if experiment_context is None:
            experiment_context = {}
        if session_id is None:
            session_id = self.context_manager.create_session()
        if self.db is not None:
            self.context_manager.add_user_message(session_id, question)
        messages = self.context_manager.build_messages(experiment_context, question, session_id=session_id)
        guest = self.context_manager.get_guest_state(session_id)
        collected = []
        for chunk in self.provider.stream(
            messages,
            temperature=0.2,
            conversation_id=guest.get("conversation_id"),
            parent_id=guest.get("parent_id"),
        ):
            collected.append(chunk)
            yield chunk
        full = "".join(collected)
        if isinstance(full, tuple):
            full, conv_id, parent_id = full
            self.context_manager.set_guest_state(session_id, conv_id, parent_id)
        parsed = self._safe_parse(full)
        validation = self.validate(parsed)
        if self.db is not None:
            self.context_manager.add_assistant_message(
                session_id, full, model=getattr(self.provider, "model", self.provider.name), validated=validation["ok"]
            )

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
