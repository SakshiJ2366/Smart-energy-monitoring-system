# Smart Energy Monitoring System
# Energy and Electricity Bill Calculation

voltage = 230
current = 2
time_hours = 5

# Calculate power
power = voltage * current

# Calculate energy in kWh
energy = (power * time_hours) / 1000

# Electricity tariff (example)
rate = 8

# Calculate estimated bill
bill = energy * rate

print("SMART ENERGY MONITORING SYSTEM")
print("--------------------------------")
print("Voltage:", voltage, "V")
print("Current:", current, "A")
print("Power:", power, "W")
print("Time:", time_hours, "hours")
print("Energy Consumption:", energy, "kWh")
print("Electricity Rate: Rs.", rate, "per unit")
print("Estimated Electricity Bill: Rs.", bill)