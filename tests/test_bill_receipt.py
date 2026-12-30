"""Checks the printable bill without a database."""
import pandas as pd

from src.bill_receipt import as_document, build_receipt

HOME = {"household_name": "Test <b>Home</b>", "flat_number": "D-1", "household_id": "H001"}
TOTALS = pd.DataFrame({"appliance_name": ["Fan", "Laptop"], "energy_kwh": [100.0, 25.5], "cost": [800.0, 204.0]})
DAILY = pd.DataFrame({"summary_date": pd.to_datetime(["2026-10-01", "2026-10-02"]), "energy_kwh": [25.5, 100.0]})


def build():
    return build_receipt(HOME, TOTALS, DAILY, "1 Oct 2026", "2 Oct 2026", 8.0, "3 Oct 2026")


def test_amounts_and_highest_day():
    bill = build()
    assert "<strong>₹1,004.00</strong>" in bill
    assert "125.50 units × ₹8.00" in bill
    assert "<td>Fan</td><td>100.00</td><td>₹8.00</td><td>₹800.00</td>" in bill
    assert "<b>2 Oct 2026</b>" in bill


def test_says_it_is_not_an_official_bill():
    assert "Not an official bill" in build()


def test_names_cannot_add_html():
    assert "Test &lt;b&gt;Home&lt;/b&gt;" in build()


def test_download_is_a_complete_page():
    page = as_document(build())
    assert page.startswith("<!DOCTYPE html>") and page.endswith("</html>")
