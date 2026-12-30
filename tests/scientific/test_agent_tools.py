from modules.virtual_lab.simulation import AcidSpec, BaseSpec, LabSimulation, curve_derivative, max_slope_point, parse_delta_ml


def make_simulation():
    simulation = LabSimulation(
        AcidSpec(name="HCl", concentration_mol_l=0.1, volume_ml=25.0, kind="strong"),
        BaseSpec(name="NaOH", concentration_mol_l=0.1, kind="strong"),
        "universal",
    )
    simulation.reset()
    return simulation


def test_parse_delta_ml_persian_question():
    assert parse_delta_ml("اگر دو میلی لیتر باز بیشتر اضافه کنم چه می شود؟") == 2.0
    assert parse_delta_ml("add 1.5 ml") == 1.5
    assert parse_delta_ml("وضعیت آزمایش را توضیح بده") is None


def test_ph_if_added_at_equivalence_is_neutral():
    simulation = make_simulation()
    assert abs(simulation.ph_if_added(0.0) - simulation.current_ph()) < 1e-9
    assert abs(simulation.ph_if_added(simulation.equivalence_ml) - 7.0) < 0.05


def test_derivative_peaks_near_equivalence():
    simulation = make_simulation()
    curve = simulation.curve(points=220)
    points = list(zip(curve["volume_added_ml"], curve["ph"]))
    derivative = curve_derivative(points)
    peak = max_slope_point(points)
    assert len(derivative) == len(points)
    assert abs(peak["volume_ml"] - simulation.equivalence_ml) < 1.0
    assert peak["slope"] > 1.0


def test_agent_snapshot_prediction_and_measurements():
    simulation = make_simulation()
    simulation.add_base(10.0)
    snapshot = simulation.agent_snapshot("اگر 2 ml باز بیشتر اضافه کنم چه اتفاقی می افتد؟")
    assert snapshot["prediction"] is not None
    assert snapshot["prediction"]["volume_before_ml"] == 10.0
    assert snapshot["prediction"]["volume_after_ml"] == 12.0
    assert snapshot["measured_points_recent"]
    assert snapshot["curve_sample"]
    assert snapshot["max_slope"]["slope"] > 0


def test_parse_delta_ml_with_zwnj_and_persian_digits():
    # Real-world phrasing: «۲ میلی‌لیتر» with U+200C نيم‌فاصله inside the unit.
    assert parse_delta_ml("اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم؟") == 2.0
    assert parse_delta_ml("یک میلی‌لیتر اضافه کن") == 1.0
    assert parse_delta_ml("اگر ۱۰ میلی‌لیتر اضافه شود") == 10.0


def test_agent_snapshot_ph_scenarios_are_engine_exact():
    simulation = make_simulation()
    simulation.add_base(2.0)
    snapshot = simulation.agent_snapshot("وضعیت را بگو")
    by_extra = {s["extra_ml"]: s for s in snapshot["ph_scenarios"]}
    assert abs(by_extra[2.0]["ph"] - simulation.ph_at(4.0)) < 1e-9
    assert by_extra[2.0]["volume_ml"] == 4.0
    assert snapshot["remaining_to_equivalence_ml"] == 23.0
    assert snapshot["excess_species"] == "acid"
    assert snapshot["suggested_next_ml"] == 2.0
    assert abs(snapshot["equivalence_ph"] - 7.0) < 0.05


def test_agent_snapshot_scenario_reaches_equivalence_exactly():
    simulation = make_simulation()
    snapshot = simulation.agent_snapshot("وضعیت را بگو")
    eq = [s for s in snapshot["ph_scenarios"] if abs(s["volume_ml"] - simulation.equivalence_ml) < 1e-9]
    assert eq and abs(eq[0]["ph"] - 7.0) < 0.05


def test_parse_target_volume_ml_absolute_phrasing():
    from modules.virtual_lab.simulation import parse_target_volume_ml

    assert parse_target_volume_ml("حجم باز را به ۱۰ میلی‌لیتر برسان") == 10.0
    assert parse_target_volume_ml("باز را به 5 ml برسان") == 5.0
    # delta phrasing without a reach verb is not an absolute target
    assert parse_target_volume_ml("اگر ۲ میلی‌لیتر بیشتر اضافه کنم؟") is None
    assert parse_target_volume_ml("وضعیت آزمایش را توضیح بده") is None


def test_agent_snapshot_absolute_target_prediction():
    simulation = make_simulation()
    simulation.add_base(2.0)
    snapshot = simulation.agent_snapshot("حجم باز را به ۱۰ میلی‌لیتر برسان")
    prediction = snapshot["prediction"]
    assert prediction["absolute"] is True
    assert prediction["volume_after_ml"] == 10.0
    assert prediction["extra_ml"] == 8.0
    assert abs(prediction["ph_after"] - simulation.ph_at(10.0)) < 1e-9
