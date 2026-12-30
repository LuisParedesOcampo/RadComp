"""Smoke tests of the Streamlit app with streamlit.testing (no browser needed)."""
import os

import pytest
from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(__file__), "..", "main.py")


def _fill(at):
    """Doses in the empty fields: the app opens without them and clears them with the organ."""
    for suffix, dose, fractions in (
            [("a", 45.0, 25), ("b", 30.0, 10), *((str(n), 20.0, 5) for n in range(3, 7))]):
        for key, value in ((f"dose_{suffix}", dose), (f"frac_{suffix}", fractions)):
            field = next((n for n in at.number_input if n.key == key), None)
            if field is not None and field.value is None:
                field.set_value(value)
    return at.run()


def _run():
    return _fill(_open())


def _organ(at, name):
    at.sidebar.selectbox[0].set_value(name).run()
    return _fill(at)


def _open():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["GOOGLE_ANALYTICS_ID"] = ""
    return at.run()


def _pdf_button(at):
    return next((b for b in at.get("download_button")
                 if "PDF" in b.proto.label), None)


def _metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_opens_in_reirradiation_without_errors():
    at = _run()
    assert not at.exception
    assert at.sidebar.radio[0].value == "Re-irradiation"


def test_no_result_until_the_doses_are_entered():
    for mode in ("Re-irradiation", "Standard Comparison"):
        at = _open()
        at.sidebar.radio[0].set_value(mode).run()
        assert at.number_input(key="dose_a").value is None
        assert any("Enter the dose and the fractions" in i.value for i in at.info)
        assert not any("EQD2" in m.label for m in at.metric)
        assert any("Disclaimer" in h.value for h in at.subheader)
        assert not at.exception


def test_changing_organ_clears_the_doses_and_keeps_the_rest():
    at = _run()
    _organ(at, "Spinal Cord")
    at.number_input(key="months_1_of_2").set_value(12).run()
    at.text_input(key="case_id").set_value("case-7").run()
    at.sidebar.selectbox[0].set_value("Rectum").run()
    assert not at.exception
    assert [at.number_input(key=k).value for k in ("dose_a", "dose_b", "frac_a", "months_1_of_2")] == [None, None, 25, 12]
    assert not any("EQD2" in m.label for m in at.metric)
    _fill(at)
    assert at.text_input(key="case_id").value == "case-7"


def test_abstract_case_in_app():
    at = _run()
    _organ(at, "Spinal Cord")
    at.number_input(key="dose_a").set_value(30.0).run()
    at.number_input(key="frac_a").set_value(10).run()
    at.number_input(key="dose_b").set_value(14.0).run()
    at.number_input(key="frac_b").set_value(1).run()
    assert not at.exception
    assert _metric(at, "Cumulative EQD2") == "93.50 Gy"
    at.checkbox(key="lql_b").check().run()
    assert _metric(at, "Cumulative EQD2") == "68.50 Gy"


def test_three_courses_and_pdf():
    at = _run()
    _organ(at, "Spinal Cord")
    _fill(at.button(key="add_n_courses").click().run())
    at.number_input(key="recovery_1").set_value(25).run()
    assert not at.exception
    titles = [h.value for h in at.subheader if "Course" in h.value]
    assert titles[-1] == "Planned Radiation Course (RT3)"
    assert _pdf_button(at) is not None


@pytest.mark.parametrize("extra", [0, 2])
def test_standard_comparison(extra):
    at = _run()
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    for _ in range(extra):
        _fill(at.button(key="add_n_schedules").click().run())
    assert not at.exception
    assert len([h for h in at.subheader if h.value.startswith("Schedule")]) == 2 + extra


def _fill_intervals(at):
    for ni in at.number_input:
        if ni.key and ni.key.startswith("months_"):
            ni.set_value(12)
    return at.run()


def test_pdf_requires_intervals():
    at = _run()
    assert _pdf_button(at).proto.disabled
    at = _fill_intervals(at)
    assert not at.exception
    assert not _pdf_button(at).proto.disabled


def test_short_interval_warning_with_recovery():
    at = _run()
    at.number_input(key="recovery_1").set_value(30).run()
    at.number_input(key="months_1_of_2").set_value(3).run()
    assert not at.exception
    assert any("shorter than 6 months" in w.value for w in at.warning)


def test_lql_does_not_change_the_comparison_with_the_limit():
    at = _run()
    _organ(at, "Spinal Cord")
    at.number_input(key="dose_b").set_value(10.0).run()
    at.number_input(key="frac_b").set_value(1).run()
    at.number_input(key="months_1_of_2").set_value(12).run()
    before = _limit_metric(at)
    assert before.delta.startswith("Ratio 1.07")
    budget = at.dataframe[0].value
    at.checkbox(key="lql_b").check().run()
    assert not at.exception
    assert _metric(at, "Cumulative EQD2") == "63.75 Gy"
    assert _limit_metric(at).delta == before.delta
    assert at.dataframe[0].value.equals(budget)


def test_lql_not_offered_below_both_thresholds():
    at = _run()
    _organ(at, "Brain (Healthy Tissue)")
    at.number_input(key="dose_b").set_value(30.0).run()
    at.number_input(key="frac_b").set_value(10).run()
    assert not [c for c in at.checkbox if c.key == "lql_b"]


def test_volume_limit_caption_in_comparison():
    at = _run()
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    _organ(at, "Lung (Healthy Tissue)")
    captions = [c.value for c in at.sidebar.caption]
    assert any("V20 ≤ 30% of the organ volume" in c for c in captions)
    _organ(at, "OARs (General)")
    assert not any("None" in c.value for c in at.sidebar.caption)


def test_published_recovery_shown_for_spinal_cord():
    at = _run()
    _organ(at, "Spinal Cord")
    assert any("Enter the months to see" in c.value for c in at.main.caption)
    at.number_input(key="months_1_of_2").set_value(14).run()
    assert not at.exception
    assert any("Published values for 14 months" in c.value and "**50%**" in c.value
               and "**76%**" in c.value for c in at.main.caption)
    # No se rellena automáticamente
    assert at.number_input(key="recovery_1").value == 0


def test_no_suggestion_without_consensus():
    at = _run()
    _organ(at, "Rectum")
    assert not any("Published values for" in c.value for c in at.main.caption)
    assert any("No published consensus" in m.value for m in at.main.markdown)


def test_recovery_only_in_previous_courses():
    at = _run()
    _fill(at.button(key="add_n_courses").click().run())
    assert not at.exception
    keys = [n.key for n in at.main.number_input if (n.key or "").startswith("recovery_")]
    assert keys == ["recovery_1", "recovery_2"]
    at.number_input(key="recovery_2").set_value(40).run()
    assert any("RT2 > RT1" in w.value for w in at.main.warning)
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    assert not at.exception
    assert not any((n.key or "").startswith("recovery_") for n in at.number_input)



def _save_button(at):
    return next(b for b in at.get("download_button") if "JSON" in b.proto.label)


def test_load_case_restores_inputs():
    # AppTest no simula file_uploader: se cargan los valores como lo hace la app
    from case_io import parse_case
    from clinical_data import clinical_data, reirradiation_types
    state = {"ab_Spinal Cord": 2.0, "dose_a": 30.0, "frac_a": 10,
             "dose_b": 14.0, "frac_b": 1, "lql_b": True, "recovery_1": 0,
             "reirradiation_type": list(reirradiation_types)[0], "months_1_of_2": 12}
    from case_io import build_case
    loaded = parse_case(build_case(state, "Re-irradiation", "Spinal Cord", 2),
                        clinical_data, reirradiation_types)
    at = _run()
    for key, value in {**loaded, "_dose_organ": loaded["organ"]}.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception
    assert at.sidebar.selectbox(key="organ").value == "Spinal Cord"
    assert _metric(at, "Cumulative EQD2") == "68.50 Gy"
    assert not _pdf_button(at).proto.disabled


def test_save_button_present_in_both_modes():
    at = _run()
    assert _save_button(at) is not None
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    assert not at.exception
    assert _save_button(at) is not None


def _limit_metric(at):
    return next((m for m in at.metric if m.label.startswith("Re-irradiation limit")), None)


def test_limit_shown_next_to_cumulative_eqd2():
    at = _run()
    _organ(at, "Spinal Cord")
    at.number_input(key="dose_a").set_value(30.0).run()
    at.number_input(key="frac_a").set_value(10).run()
    at.number_input(key="dose_b").set_value(14.0).run()
    at.number_input(key="frac_b").set_value(1).run()
    at.number_input(key="months_1_of_2").set_value(12).run()
    metric = _limit_metric(at)
    assert metric.label == "Re-irradiation limit (Dmax)"
    assert metric.value == ":red[67.75 Gy EQD2]"
    # 93.50 / 67.75 = 1.38 -> rojo
    assert metric.delta == "Ratio 1.38 · 25.75 Gy above the limit"
    from streamlit.proto.Metric_pb2 import Metric as MetricProto
    assert metric.proto.color == MetricProto.MetricColor.RED


def test_mean_dose_limit_is_pointed_out():
    from clinical_data import MEAN_DOSE_NOTICE, reirradiation_constraints
    mean = [o for o, c in reirradiation_constraints.items() if c["metric"] == "Dmean"]
    assert mean == ["Liver", "Lung (Healthy Tissue)", "Heart", "Kidney"]
    at = _run()
    _organ(at, "Liver")
    assert not at.exception
    assert any(MEAN_DOSE_NOTICE in i.value for i in at.info)
    assert _limit_metric(at).label == "Re-irradiation limit (Dmean, MEAN dose)"
    assert "MEAN" in at.number_input(key="dose_a").label
    assert not any("both kidneys" in i.value for i in at.info)
    _organ(at, "Kidney")
    assert not at.exception
    assert any(MEAN_DOSE_NOTICE in i.value and "both kidneys together" in i.value for i in at.info)
    _organ(at, "Spinal Cord")
    assert not any(MEAN_DOSE_NOTICE in i.value for i in at.info)
    assert "MEAN" not in at.number_input(key="dose_a").label


def test_limit_not_shown_without_constraint():
    at = _run()
    _organ(at, "Tumor (General)")
    assert _limit_metric(at) is None
    _organ(at, "OARs (General)")
    assert _limit_metric(at) is None


def test_limit_not_shown_when_category_does_not_require_it():
    from clinical_data import reirradiation_types
    no_cumulative = next(k for k, v in reirradiation_types.items() if not v["cumulative"])
    at = _run()
    _organ(at, "Spinal Cord")
    at.sidebar.selectbox(key="reirradiation_type").set_value(no_cumulative).run()
    assert not at.exception
    assert _limit_metric(at) is None


def test_course_colors_are_unique_and_avoid_traffic_light_hues():
    import ast
    import colorsys

    with open(APP, encoding="utf-8") as source:
        tree = ast.parse(source.read())
    constants = {node.targets[0].id: ast.literal_eval(node.value)
                 for node in tree.body
                 if isinstance(node, ast.Assign)
                 and getattr(node.targets[0], "id", None) in ("COURSE_COLORS", "MAX_COURSES")}
    colors = constants["COURSE_COLORS"]
    assert len(set(colors)) == len(colors) == constants["MAX_COURSES"]
    for color in colors:
        rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        hue = colorsys.rgb_to_hsv(*rgb)[0] * 360
        assert 190 <= hue <= 320, f"{color} is too close to green, amber or red"


@pytest.mark.parametrize("mode, add_key", [
    ("Re-irradiation", "add_n_courses"), ("Standard Comparison", "add_n_schedules")])
def test_six_colored_columns(mode, add_key):
    at = _run()
    at.sidebar.radio[0].set_value(mode).run()
    for _ in range(4):
        _fill(at.button(key=add_key).click().run())
    assert not at.exception
    styles = next(h.proto.body for h in at.get("html") if "course_card_1" in h.proto.body)
    assert "course_card_6" in styles


def _limit(at):
    """(label, value) of the limit shown next to the cumulative EQD2, or None."""
    return next(((m.label, m.value) for m in at.metric if " limit (" in m.label), None)


@pytest.mark.parametrize("organ, minimum, normal, reirradiation", [
    ("Small Bowel", 12, "[70 Gy", "[90 Gy"),
    ("Spinal Cord", 6, "[50 Gy", "[67.75 Gy"),
    ("Brainstem", 6, "[54 Gy", "[100 Gy"),
    ("Carotid Artery", 6, "[76 Gy", "[120 Gy"),
    ("Lung (Healthy Tissue)", 6, "[20 Gy", "[22 Gy"),
])
def test_limit_depends_on_months_and_recovery(organ, minimum, normal, reirradiation):
    at = _run()
    _organ(at, organ)
    # Sin meses no hay semáforo; la advertencia se ve antes de escribir el %
    assert _limit(at) is None and not at.dataframe
    assert any("Enter the months from the last course" in w.value for w in at.warning)
    assert any("the limit will be stricter" in c.value for c in at.main.caption)
    at.number_input(key="months_1_of_2").set_value(minimum - 1).run()
    assert _limit(at)[0].startswith("Normal limit") and normal in _limit(at)[1]
    at.number_input(key="months_1_of_2").set_value(minimum).run()
    assert _limit(at)[0].startswith("Re-irradiation limit") and reirradiation in _limit(at)[1]
    at.number_input(key="recovery_1").set_value(25).run()
    assert normal in _limit(at)[1]
    assert any("count it twice" in i.value for i in at.info)
    # Con otro curso cambia el tratamiento planificado: los meses se piden de nuevo
    _fill(at.button(key="add_n_courses").click().run())
    assert at.number_input(key="months_1_of_3").value is None and _limit(at) is None
    assert not at.exception


def test_short_interval_note_in_every_organ():
    at = _run()
    for organ in ("Spinal Cord", "Rectum", "Heart"):
        _organ(at, organ)
        assert any("If less than 6 months" in c.value for c in at.main.caption), organ


def test_impossible_months_are_not_compared():
    for organ in ("Spinal Cord", "Carotid Artery", "Liver"):
        at = _run()
        _organ(at, organ)
        _fill(at.button(key="add_n_courses").click().run())
        at.number_input(key="months_1_of_3").set_value(12).run()
        at.number_input(key="months_2_of_3").set_value(13).run()
        assert not at.exception
        assert _limit(at) is None
        assert any("RT2 > RT1" in e.value for e in at.main.error)
        at.number_input(key="months_2_of_3").set_value(12).run()
        assert _limit(at) is not None and not any("RT2 > RT1" in e.value for e in at.main.error)


@pytest.mark.parametrize("organ, first, planned, expected", [
    # (dosis, fracciones): curso planificado por encima del límite normal, con la suma en verde
    ("Esophagus", (5, 5), (80, 40), "Planned course above the normal limit"),
    ("Small Bowel", (5, 5), (75, 38), "Planned course above the normal limit"),
    ("Spinal Cord", (5, 5), (56, 28), "Planned course above the normal limit"),
    # Condiciones de la médula: curso previo > 98 Gy₂ y SBRT > 25 Gy EQD2
    ("Spinal Cord", (50, 25), (5, 5), "Conditions of the limit not met"),
    ("Spinal Cord", (8, 1), (18, 3), "Conditions of the limit not met"),
    ("Spinal Cord", (30, 10), (12, 5), "Within the limit in use"),
    # Suma por debajo del límite normal: las condiciones no aplican
    ("Spinal Cord", (25, 25), (20, 5), "Within the limit in use"),
])
def test_what_the_sum_does_not_show(organ, first, planned, expected):
    at = _run()
    _organ(at, organ)
    for suffix, (dose, fractions) in (("a", first), ("b", planned)):
        at.number_input(key=f"dose_{suffix}").set_value(float(dose))
        at.number_input(key=f"frac_{suffix}").set_value(fractions)
    at.number_input(key="months_1_of_2").set_value(14)
    at.run()
    assert not at.exception
    ratio = float(_limit_metric(at).delta.split()[1])
    assert ratio < 0.9
    assert any(expected in b.value for b in [*at.success, *at.warning, *at.error])
