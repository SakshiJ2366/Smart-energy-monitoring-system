"""Opens every dashboard page with the test database and checks that it works."""
import pytest
from streamlit.testing.v1 import AppTest

from src import config

pytestmark = pytest.mark.database
PAGES = sorted((config.PROJECT_ROOT / "pages").glob("*.py"))


def open_page(name):
    app = AppTest.from_file(str(next(p for p in PAGES if name in p.name)), default_timeout=60).run()
    assert not app.exception and not app.error
    return app


def metrics(app):
    return {m.label: m.value for m in app.metric}


@pytest.mark.parametrize("name", [p.stem for p in PAGES])
def test_page_opens(test_database, name):
    assert open_page(name).title


def test_home_totals(test_database):
    values = metrics(open_page("Home"))
    assert values["Total energy"] == "315.85 kWh"
    assert values["Estimated bill"] == "₹2,526.80"
    assert values["Highest day"] == "20.87 kWh"


def test_live_page_does_not_call_old_data_live(test_database):
    app = open_page("Live")
    assert "No live connection" in app.warning[0].value
    assert not app.success


def test_appliance_filter(test_database):
    app = open_page("Appliance_Analysis")
    app.sidebar.multiselect[0].select("A005").run()
    assert not app.exception
    assert metrics(app)["Highest energy user"] == "Refrigerator"


def test_changing_the_rate_changes_the_bill(test_database):
    app = open_page("Electricity_Bill")
    app.number_input[0].set_value(10.0).run()
    assert not app.exception
    assert metrics(app)["Estimated bill"] == "₹3,158.50"


def test_calculator_matches_the_original_app(test_database):
    assert metrics(open_page("Calculator"))["Estimated bill"] == "₹552.00"
