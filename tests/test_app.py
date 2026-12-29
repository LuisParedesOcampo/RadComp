"""Smoke tests of the Streamlit app with streamlit.testing (no browser needed)."""
import os

import pytest
from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(__file__), "..", "main.py")


def _run():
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


def test_abstract_case_in_app():
    at = _run()
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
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
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    at.button(key="add_n_courses").click().run()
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
        at.button(key="add_n_schedules").click().run()
    assert not at.exception
    assert len([h for h in at.subheader if h.value.startswith("Schedule")]) == 2 + extra


def _fill_intervals(at):
    for ni in at.number_input:
        if ni.key and ni.key.startswith("interval_"):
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
    at.number_input(key="interval_1").set_value(3).run()
    assert not at.exception
    assert any("shorter than 6 months" in w.value for w in at.warning)


def test_lql_offered_for_constraint_ab():
    # Cerebro: α/β 3 en la tabla general, 2 en el límite de reirradiación.
    # 5 Gy/fx no supera dT = 6 Gy (α/β 3) pero sí dT = 4 Gy (α/β 2).
    at = _run()
    at.sidebar.selectbox[0].set_value("Brain (Healthy Tissue)").run()
    at.number_input(key="dose_b").set_value(25.0).run()
    at.number_input(key="frac_b").set_value(5).run()
    assert not at.exception
    before = _metric(at, "Cumulative EQD2")
    at.checkbox(key="lql_b").check().run()
    assert not at.exception
    # La EQD2 del curso con α/β 3 no cambia (sigue LQ)
    assert _metric(at, "Cumulative EQD2") == before
    assert any("re-irradiation constraint" in c.value for c in at.caption)


def test_lql_not_offered_below_both_thresholds():
    at = _run()
    at.sidebar.selectbox[0].set_value("Brain (Healthy Tissue)").run()
    at.number_input(key="dose_b").set_value(30.0).run()
    at.number_input(key="frac_b").set_value(10).run()
    assert not [c for c in at.checkbox if c.key == "lql_b"]


def test_volume_limit_caption_in_comparison():
    at = _run()
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    at.sidebar.selectbox[0].set_value("Lung (Healthy Tissue)").run()
    captions = [c.value for c in at.sidebar.caption]
    assert any("V20 ≤ 30% of the organ volume" in c for c in captions)
    at.sidebar.selectbox[0].set_value("OARs (General)").run()
    assert not any("None" in c.value for c in at.sidebar.caption)


def test_published_recovery_shown_for_spinal_cord():
    at = _run()
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    assert any("Enter the time intervals" in c.value for c in at.main.caption)
    at.number_input(key="interval_1").set_value(14).run()
    assert not at.exception
    assert any("Published values for 14 months" in c.value and "**50%**" in c.value
               and "**76%**" in c.value for c in at.main.caption)
    # No se rellena automáticamente
    assert at.number_input(key="recovery_1").value == 0


def test_no_suggestion_without_consensus():
    at = _run()
    at.sidebar.selectbox[0].set_value("Rectum").run()
    assert not any("Published values for" in c.value for c in at.main.caption)
    assert any("No published consensus" in m.value for m in at.main.markdown)


def test_recovery_only_in_previous_courses():
    at = _run()
    at.button(key="add_n_courses").click().run()
    assert not at.exception
    keys = [n.key for n in at.main.number_input if (n.key or "").startswith("recovery_")]
    assert keys == ["recovery_1", "recovery_2"]
    at.number_input(key="recovery_2").set_value(40).run()
    assert any("RT2 > RT1" in w.value for w in at.main.warning)
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    assert not at.exception
    assert not any((n.key or "").startswith("recovery_") for n in at.number_input)


def test_constraint_caution_with_recovery():
    at = _run()
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    assert not any("without a recovery discount" in c.value for c in at.main.caption)
    at.number_input(key="recovery_1").set_value(25).run()
    assert any("without a recovery discount" in c.value for c in at.main.caption)


def _save_button(at):
    return next(b for b in at.get("download_button") if "JSON" in b.proto.label)


def test_load_case_restores_inputs():
    # AppTest no simula file_uploader: se cargan los valores como lo hace la app
    from case_io import parse_case
    from clinical_data import clinical_data, reirradiation_types
    state = {"ab_Spinal Cord": 2.0, "dose_a": 30.0, "frac_a": 10,
             "dose_b": 14.0, "frac_b": 1, "lql_b": True, "recovery_1": 0,
             "reirradiation_type": list(reirradiation_types)[0], "interval_1": 12}
    from case_io import build_case
    loaded = parse_case(build_case(state, "Re-irradiation", "Spinal Cord", 2),
                        clinical_data, reirradiation_types)
    at = _run()
    for key, value in loaded.items():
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
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    at.number_input(key="dose_a").set_value(30.0).run()
    at.number_input(key="frac_a").set_value(10).run()
    at.number_input(key="dose_b").set_value(14.0).run()
    at.number_input(key="frac_b").set_value(1).run()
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
    assert mean == ["Liver"]
    at = _run()
    at.sidebar.selectbox[0].set_value("Liver").run()
    assert not at.exception
    assert any(MEAN_DOSE_NOTICE in i.value for i in at.info)
    assert _limit_metric(at).label == "Re-irradiation limit (Dmean, MEAN dose)"
    assert "MEAN" in at.number_input(key="dose_a").label
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    assert not any(MEAN_DOSE_NOTICE in i.value for i in at.info)
    assert "MEAN" not in at.number_input(key="dose_a").label


def test_limit_not_shown_without_constraint():
    at = _run()
    at.sidebar.selectbox[0].set_value("Tumor (General)").run()
    assert _limit_metric(at) is None
    at.sidebar.selectbox[0].set_value("OARs (General)").run()
    assert _limit_metric(at) is None


def test_limit_not_shown_when_category_does_not_require_it():
    from clinical_data import reirradiation_types
    no_cumulative = next(k for k, v in reirradiation_types.items() if not v["cumulative"])
    at = _run()
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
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
        at.button(key=add_key).click().run()
    assert not at.exception
    styles = next(h.proto.body for h in at.get("html") if "course_card_1" in h.proto.body)
    assert "course_card_6" in styles


def test_pelvic_limit_depends_on_the_answer():
    at = _run()

    def question():
        return next((r for r in at.radio if (r.key or "").startswith("long_interval_")), None)

    def limit():
        return next((m.value for m in at.metric if m.label.startswith("Re-irradiation limit")), None)

    def warned(text):
        return any(text in w.value for w in at.warning)

    assert question() is None  # solo en los órganos que la necesitan
    at.sidebar.selectbox[0].set_value("Small Bowel").run()
    assert question().value is None and limit() is None
    assert warned("Answer the question") and not at.dataframe
    question().set_value("No").run()
    assert "[70 Gy" in limit()
    question().set_value("Yes").run()
    assert "[90 Gy" in limit()
    # Los meses del informe no cambian el límite, pero avisan si contradicen la respuesta
    at.number_input(key="interval_1").set_value(6).run()
    assert "[90 Gy" in limit() and warned("you answered Yes")
    at.number_input(key="interval_1").set_value(12).run()
    assert not warned("Check the interval")
    # Con otro curso cambia cuál es el último tratamiento: se vuelve a preguntar
    at.button(key="add_n_courses").click().run()
    assert question().value is None and limit() is None
    assert not at.exception


def test_pelvic_maximum_is_not_combined_with_recovery():
    at = _run()
    at.sidebar.selectbox[0].set_value("Rectum").run()
    # La advertencia se ve antes de escribir el %
    assert any("If you enter a recovery percentage" in c.value and "80 Gy" in c.value for c in at.main.caption)
    next(r for r in at.radio if r.key.startswith("long_interval_")).set_value("Yes").run()

    def limit():
        return next(m.value for m in at.metric if m.label.startswith("Re-irradiation limit"))

    assert "[100 Gy" in limit()
    at.number_input(key="recovery_1").set_value(25).run()
    assert "[80 Gy" in limit()
    assert any("count it twice" in i.value for i in at.info)
    assert not any("without a recovery discount" in c.value for c in at.main.caption)
    at.number_input(key="recovery_1").set_value(0).run()
    assert "[100 Gy" in limit()
    at.sidebar.selectbox[0].set_value("Spinal Cord").run()
    assert not any("If you enter a recovery percentage" in c.value for c in at.main.caption)


def test_short_interval_note_in_every_organ():
    at = _run()
    for organ in ("Spinal Cord", "Rectum", "Heart"):
        at.sidebar.selectbox[0].set_value(organ).run()
        assert any("If less than 6 months" in c.value for c in at.main.caption), organ
