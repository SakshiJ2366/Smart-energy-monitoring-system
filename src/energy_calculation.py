"""Power, energy and cost formulas. Every other module uses these."""


def calculate_power(voltage, current, power_factor=1.0):
    """Power in watts = volts x amps x power factor.

    The power factor (0 to 1) is the share of the current that does useful work.
    """
    if voltage < 0 or current < 0:
        raise ValueError("Voltage and current cannot be negative.")
    if not 0 < power_factor <= 1:
        raise ValueError("Power factor must be above 0 and at most 1.")
    return voltage * current * power_factor


def calculate_energy(power_w, seconds):
    """Energy in kWh. Example: 1000 W for 3600 seconds is 1 kWh."""
    if power_w < 0 or seconds < 0:
        raise ValueError("Power and time cannot be negative.")
    return power_w * seconds / 3600 / 1000


def calculate_cost(energy_kwh, rate):
    """Cost in INR = energy in kWh x price of one kWh."""
    if energy_kwh < 0 or rate < 0:
        raise ValueError("Energy and rate cannot be negative.")
    return energy_kwh * rate
