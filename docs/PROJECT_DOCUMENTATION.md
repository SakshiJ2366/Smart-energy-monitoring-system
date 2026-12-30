# How everything works

## Calculations

These formulas are in `src/energy_calculation.py`.

| Step | Formula | Example |
|---|---|---|
| Power (W) | voltage × current × power factor | 230 V × 5 A × 0.95 = 1,092.5 W |
| Energy (kWh) | power × seconds ÷ 3600 ÷ 1000 | 1,092.5 W for 5 minutes = 0.091 kWh |
| Cost (₹) | energy × rate | 0.091 kWh × ₹8 = ₹0.73 |

**Power factor** is the share of the current that does useful work. It is 1 for a heater and lower for motors and electronics. Each appliance has one value for ON and one for standby, stored in the `appliances` table.

**The bill** is all the energy in the chosen period × the rate. It leaves out fixed charges, taxes and slab rates.

## Checking readings

`src/data_validation.py` checks every ESP32 reading before it is stored:

- nothing is missing, and numbers really are numbers
- no value is negative or impossibly high
- the household and appliance exist and belong together
- the time is valid and not in the future
- power matches voltage × current × power factor, and energy matches power × time

A bad reading is not stored. The reason is shown in the terminal and saved in `logs/monitoring.log`.

Duplicates are blocked by the database, which allows one reading per appliance at any moment.

## Alerts

The rules are in `src/alerts.py`, with their limits at the top of the file.

| Alert | When it appears |
|---|---|
| High daily consumption | The home used more than 1.5 times a typical day |
| High appliance consumption | An appliance used over 2 times its typical day, and at least 1 kWh extra |
| Ran too long | It ran without a break for longer than its limit in the `appliances` table |
| Used at an unusual time | It was on for 2 hours or more at hours when it is used on 5% or fewer of similar days |
| Power above maximum | A reading was above the appliance's normal maximum |

A "typical day" is the median: the middle value when all days are put in order. A few extreme days do not change it much.

**Why the refrigerator does not cause false alerts:** its compressor normally runs for less than 30 minutes at a time. Only a run of more than 2 hours raises an alert.

**Limits to know about:**

- Daily comparisons need at least 7 complete days.
- Unusual-time alerts need 9 other similar days. The dataset has only 8 weekend days, so this rule works only on weekdays for now.
- A hot day can raise alerts for the AC even when nothing is wrong.

## Energy-saving tips

`src/recommendations.py` creates tips from the stored readings. Each tip shows its reason and a saving for 30 days. Some tips need an assumption, for example that a BLDC fan uses half the electricity. The tip then says so.

Do not add the savings together, because some overlap.

## Dashboard pages

| Page | Shows |
|---|---|
| Home Overview | Main totals, daily chart, hourly pattern |
| Live Monitoring | Newest readings, marked as live only if a Wokwi reading arrived in the last minute |
| Appliance Analysis | Energy, cost and hours for each appliance |
| Electricity Bill | Estimated bill, with a rate you can change |
| Alerts | Unusual use, with severity and advice |
| Energy-Saving Tips | Suggestions and possible savings |
| Bill Calculator | The original calculator: type any values |
| Bill Receipt | The estimated bill laid out like a printed bill, with a download button |
| Project Learning | The goal, results, skills learned and interview questions |

Changing the rate on the bill page affects only that page. **Save as the household rate** also uses it for future readings. Costs already stored keep their old rate.

## Not built yet

- A connection to a real ESP32 with real sensors
- Alerts by email or phone
- Slab rates, fixed charges and taxes
- User accounts and login
- Switching appliances on and off remotely
