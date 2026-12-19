"""Smoke tests of the Streamlit app with streamlit.testing (no browser needed)."""
import os

import pytest
from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(__file__), "..", "main.py")


def _run():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["GOOGLE_ANALYTICS_ID"] = ""
    return at.run()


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
    at.sidebar.number_input(key="recovery_1").set_value(25).run()
    assert not at.exception
    titles = [h.value for h in at.subheader if "Course" in h.value]
    assert titles[-1] == "Planned Radiation Course (RT3)"
    assert len(at.get("download_button")) == 1


@pytest.mark.parametrize("extra", [0, 2])
def test_standard_comparison(extra):
    at = _run()
    at.sidebar.radio[0].set_value("Standard Comparison").run()
    for _ in range(extra):
        at.button(key="add_n_schedules").click().run()
    assert not at.exception
    assert len([h for h in at.subheader if h.value.startswith("Schedule")]) == 2 + extra
