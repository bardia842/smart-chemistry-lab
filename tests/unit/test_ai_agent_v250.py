"""v2.5.0 agent upgrade: no repeated engine blocks, exact hypothetical pH,
deterministic predict/titrate/export actions, line-level dedupe."""

from engine.engine_main import Engine


class StaticProvider:
    name = "fake-static"

    def __init__(self, text):
        self.text = text

    def complete(self, messages, temperature=0.2, **kwargs):
        return self.text, "conv-1", "par-1"

    def stream(self, messages, temperature=0.2, **kwargs):
        yield self.text
        return "conv-1", "par-1"


def make_engine(tmp_path, text):
    eng = Engine(str(tmp_path / "ai.db"), provider=StaticProvider(text))
    eng.handle("lab.reset", {
        "acid": {"name": "Hydrochloric acid", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
        "base": {"name": "Sodium hydroxide", "concentration": 0.1, "kind": "strong"},
        "indicator": "universal",
    })
    return eng


def test_finalize_does_not_repeat_curve_analysis_when_model_said_it(tmp_path):
    text = (
        "## منحنی تیتراسیون\n\n"
        "- بیشینه شیب منحنی در حجم **24.790 mL** رخ می‌دهد (pH 3.375) و مقدار آن **9.196 pH/mL** است.\n"
    )
    eng = make_engine(tmp_path, text)
    result = eng.handle("ai.ask", {"question": "منحنی را توضیح بده"})
    markdown = result["markdown"]
    # the engine must not append its own copy on top of the model's
    assert markdown.count("بیشینه شیب منحنی") == 1
    assert "## تحلیل منحنی" not in markdown


def test_finalize_appends_curve_analysis_once_when_model_omits_it(tmp_path):
    eng = make_engine(tmp_path, "پاسخ کوتاه آزمایشی.")
    result = eng.handle("ai.ask", {"question": "آزمایش را توضیح بده"})
    markdown = result["markdown"]
    assert markdown.count("## تحلیل منحنی") == 1
    assert markdown.count("بیشینه شیب منحنی") == 1


def test_hypothetical_ph_with_zwnj_gets_exact_engine_prediction(tmp_path):
    eng = make_engine(tmp_path, "پاسخ آزمایشی.")
    eng.handle("lab.addBase", {"volume_ml": 2.0})
    # «میلی‌لیتر» with a real ZWNJ (U+200C) — the exact user phrasing that
    # used to make parse_delta_ml return None.
    question = "اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟"
    result = eng.handle("ai.ask", {"question": question})
    sim = eng.controller.simulation
    expected_after = f"{sim.ph_at(4.0):.3f}"
    expected_before = f"{sim.ph_at(2.0):.3f}"
    markdown = result["markdown"]
    assert markdown.count("## پیش‌بینی موتور علمی") == 1
    assert expected_after in markdown
    assert expected_before in markdown
    by_type = {a["type"]: a for a in result["actions"]}
    assert by_type["predict_ph"]["volume_after_ml"] == 4.0
    assert abs(by_type["predict_ph"]["ph_after"] - sim.ph_at(4.0)) < 1e-9
    assert by_type["add_titrant"]["target_volume_ml"] == 4.0
    assert by_type["add_titrant"]["volume_ml"] == 2.0


def test_imperative_question_offers_real_titrant_action(tmp_path):
    eng = make_engine(tmp_path, "کارت انجامش آماده است.")
    result = eng.handle("ai.ask", {"question": "خودت انجام بده؛ یک میلی‌لیتر اضافه کن"})
    by_type = {a["type"]: a for a in result["actions"]}
    assert "add_titrant" in by_type
    assert by_type["add_titrant"]["volume_ml"] == 1.0
    assert by_type["add_titrant"]["target_volume_ml"] == 1.0


def test_repeated_equation_lines_collapse_to_one(tmp_path):
    text = (
        "معادله واکنش:\n\n"
        "HCl + NaOH -> NaCl + H2O\n"
        "*HCl* + *NaOH* -> *NaCl* + *H2O*\n\n"
        "تحلیل انجام شد."
    )
    eng = make_engine(tmp_path, text)
    result = eng.handle("ai.ask", {"question": "معادله را بنویس"})
    assert result["markdown"].count("NaCl") == 1


def test_report_question_adds_export_report_action(tmp_path):
    eng = make_engine(tmp_path, "گزارش آماده است.")
    result = eng.handle("ai.ask", {"question": "از این گفتگو یک گزارش دانلود کن"})
    assert {"type": "export_report"} in result["actions"]


def test_nonconsecutive_repeated_paragraph_collapses(tmp_path):
    block = "تحلیل منحنی نشان می‌دهد شیب در نقطه هم‌ارزی بیشینه است و باید با دقت ثبت شود."
    text = f"{block}\n\nمتن میانی پاسخ.\n\n{block}\n\nپایان پاسخ."
    eng = make_engine(tmp_path, text)
    result = eng.handle("ai.ask", {"question": "توضیح بده"})
    assert result["markdown"].count("تحلیل منحنی نشان می‌دهد") == 1


def test_save_current_dedupes_identical_history_entries(tmp_path):
    eng = make_engine(tmp_path, "پاسخ آزمایشی.")
    first = eng.handle("history.saveCurrent", {})
    second = eng.handle("history.saveCurrent", {})
    assert first["id"] == second["id"]
    listed = eng.handle("history.list", {})
    experiments = listed.get("experiments") or []
    assert len(experiments) == 1


def test_ai_ask_does_not_create_history_experiments(tmp_path):
    eng = make_engine(tmp_path, "پاسخ آزمایشی.")
    before = eng.handle("history.list", {}).get("experiments") or []
    eng.handle("ai.ask", {"question": "سلام"})
    eng.handle("ai.ask", {"question": "اگر ۲ میلی‌لیتر بیشتر اضافه کنم pH چقدر می‌شود؟"})
    after = eng.handle("history.list", {}).get("experiments") or []
    assert len(after) == len(before)
