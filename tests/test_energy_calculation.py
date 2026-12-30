import pytest

from src.energy_calculation import calculate_cost, calculate_energy, calculate_power


def test_power_uses_the_power_factor():
    assert calculate_power(230, 2) == 460
    assert calculate_power(230, 5, 0.95) == pytest.approx(1092.5)


def test_one_kilowatt_for_one_hour_is_one_unit():
    assert calculate_energy(1000, 3600) == 1


def test_example_from_the_original_project():
    """230 V x 2 A for 5 hours a day over 30 days at 8 rupees: 69 kWh and 552 rupees."""
    energy = calculate_energy(calculate_power(230, 2), 5 * 3600) * 30
    assert energy == pytest.approx(69)
    assert calculate_cost(energy, 8) == pytest.approx(552)


def test_zero_use_costs_nothing():
    assert calculate_cost(calculate_energy(0, 300), 8) == 0


@pytest.mark.parametrize("function, values", [
    (calculate_power, (-230, 2)), (calculate_power, (230, -2)), (calculate_power, (230, 2, 0)),
    (calculate_power, (230, 2, 1.1)), (calculate_energy, (-1, 60)), (calculate_energy, (1, -60)),
    (calculate_cost, (-1, 8)), (calculate_cost, (1, -8))])
def test_impossible_values_are_refused(function, values):
    with pytest.raises(ValueError):
        function(*values)
