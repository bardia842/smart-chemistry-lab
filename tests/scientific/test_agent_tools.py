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
