# Dataset Analysis Report

**Sakshi Home, Flat D-1102: 1 to 30 October 2026**

The dataset is **simulated**. A program created these readings; they did not come from an ESP32, an electricity meter or a real home.

## 1. Main findings

- The home used **315.85 kWh** in 30 days, costing about **₹2,526.80** at ₹8 per unit. That is an average of 10.53 kWh (₹84.23) per day.
- The **air conditioner used 56.7%** of the electricity. With the refrigerator and water heater, it makes up 84.0%.
- **Six days were high-use days:** 8, 13, 14, 15, 24, 25 October. The air conditioner was the main cause each time.
- **Three days look like a fault or forgotten appliance:** 8 October (AC), 19 October (water heater) and 27 October (refrigerator).
- The data is clean: nothing is missing or duplicated, and the energy and cost calculations are correct.

## 2. Size and data types

The file has **69,120 rows** and **14 columns**. The row count makes sense: 30 days × 288 readings per day × 8 appliances = 69,120.

One row means: *one appliance, during one 5-minute period*.

## 3. What each column means

| Column | Data type | Meaning | Values in the file |
|---|---|---|---|
| `household_id` | Text | Short code for the home. Always H001. | H001 |
| `household_name` | Text | Name of the home. Always Sakshi Home. | Sakshi Home |
| `flat_number` | Text | Flat number. Always D-1102. | D-1102 |
| `timestamp` | Text (converted to date-time for analysis) | Date and time of the reading, every 5 minutes. | 8,640 different values |
| `appliance_id` | Text | Short code for the appliance, A001 to A008. | 8 different values |
| `appliance_name` | Text | Name of the appliance. | 8 different values |
| `voltage` | Decimal number (float64) | Electrical "pressure" of the supply, in volts (V). About 230 V in India. | 223 to 237.6 |
| `current` | Decimal number (float64) | Flow of electricity into the appliance, in amperes (A). | 0 to 9.022 |
| `power` | Decimal number (float64) | How fast the appliance is using electricity at that time, in watts (W). | 0 to 2052.64 |
| `energy_kwh` | Decimal number (float64) | Electricity used in that 5 minutes. 1 kWh is 1 "unit" on a bill. | 0 to 0.171053 |
| `daily_usage_hours` | Decimal number (float64) | Hours the appliance was ON that whole day. The same value repeats on every row for that day. | 0 to 19.08 |
| `electricity_rate` | Decimal number (float64) | Price of one unit. Always ₹8. | 8 |
| `estimated_cost` | Decimal number (float64) | Cost of that 5 minutes of use, in ₹. | 0 to 1.36842 |
| `status` | Text | ON if the appliance is working, OFF if not. | 2 different values |

**Power and energy are different.** Power is like the speed of a car; energy is like the distance travelled. A 2,000 W water heater running for half an hour uses 1 kWh.

## 4. First 10 records

| household_id | household_name | flat_number | timestamp | appliance_id | appliance_name | voltage | current | power | energy_kwh | daily_usage_hours | electricity_rate | estimated_cost | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A001 | Fan | 231.2 | 0.0 | 0.0 | 0.0 | 9.25 | 8.0 | 0.0 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A002 | Air Conditioner | 231.2 | 7.0454 | 1547.45 | 0.128954 | 5.17 | 8.0 | 1.031632 | ON |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A003 | Television | 231.2 | 0.0106 | 1.23 | 0.000103 | 2.5 | 8.0 | 0.000824 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A004 | Lights | 231.2 | 0.0 | 0.0 | 0.0 | 5.33 | 8.0 | 0.0 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A005 | Refrigerator | 231.2 | 0.7851 | 145.21 | 0.012101 | 10.0 | 8.0 | 0.096808 | ON |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A006 | Washing Machine | 231.2 | 0.0088 | 1.02 | 8.5e-05 | 0.0 | 8.0 | 0.00068 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A007 | Water Heater | 231.2 | 0.0 | 0.0 | 0.0 | 0.58 | 8.0 | 0.0 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:00:00 | A008 | Laptop | 231.2 | 0.0067 | 0.77 | 6.4e-05 | 1.67 | 8.0 | 0.000512 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:05:00 | A001 | Fan | 231.4 | 0.0 | 0.0 | 0.0 | 9.25 | 8.0 | 0.0 | OFF |
| H001 | Sakshi Home | D-1102 | 2026-10-01 00:05:00 | A002 | Air Conditioner | 231.4 | 6.9292 | 1523.25 | 0.126938 | 5.17 | 8.0 | 1.015504 | ON |

The first 8 rows are the 8 appliances at 00:00. Row 9 starts the next reading, at 00:05.

## 5. Missing values and duplicates

| Check | Found |
|---|---|
| Missing values, all 14 columns | 0 |
| Fully duplicated rows | 0 |
| Same appliance recorded twice at the same time | 0 |

## 6. Household and appliances

The file contains 1 household: **Sakshi Home**, ID **H001**, Flat **D-1102**. It has 8 appliances:

| ID | Appliance | Average power when ON (W) | Highest power (W) | Average power when OFF (W) | Average hours ON per day |
|---|---|---|---|---|---|
| A001 | Fan | 62 | 76 | 0.0 | 12.1 |
| A002 | Air Conditioner | 840 | 1,600 | 3.0 | 7.0 |
| A003 | Television | 94 | 103 | 1.2 | 3.5 |
| A004 | Lights | 48 | 73 | 0.0 | 5.2 |
| A005 | Refrigerator | 141 | 212 | 3.5 | 10.6 |
| A006 | Washing Machine | 229 | 513 | 1.0 | 0.4 |
| A007 | Water Heater | 1,999 | 2,053 | 0.0 | 0.7 |
| A008 | Laptop | 53 | 59 | 0.8 | 3.6 |

Some appliances use a little power even when OFF. This is called **standby power**.

## 7. Consumption and cost by appliance

![Bar chart of electricity used by each appliance](charts/chart_appliance_consumption.png)

| Appliance | Energy (kWh) | Share | Cost (₹) |
|---|---|---|---|
| Air Conditioner | 179.02 | 56.7% | 1,432.19 |
| Refrigerator | 46.33 | 14.7% | 370.66 |
| Water Heater | 39.99 | 12.7% | 319.89 |
| Fan | 22.61 | 7.2% | 180.85 |
| Television | 10.70 | 3.4% | 85.58 |
| Lights | 7.60 | 2.4% | 60.84 |
| Laptop | 6.14 | 1.9% | 49.15 |
| Washing Machine | 3.45 | 1.1% | 27.63 |
| **Total** | **315.85** | **100%** | **2,526.80** |

Long running hours do not always mean a big bill. The fan runs longer each day than the air conditioner but uses only 22.61 kWh, against 179.02 kWh, because its power is much lower.

## 8. Daily and monthly consumption

![Column chart of electricity used on each day](charts/chart_daily_consumption.png)

| Measure | Value |
|---|---|
| Monthly total | 315.85 kWh, ₹2,526.80 |
| Average day | 10.53 kWh |
| Middle (median) day | 9.22 kWh |
| Highest day | 14 October: 20.87 kWh |
| Lowest day | 11 October: 2.06 kWh |
| Average weekday | 10.20 kWh |
| Average weekend day | 11.44 kWh |

| Date | Day | Energy (kWh) | Cost (₹) | Note |
|---|---|---|---|---|
| 1 Oct | Thu | 8.40 | 67.16 |  |
| 2 Oct | Fri | 9.30 | 74.36 |  |
| 3 Oct | Sat | 12.18 | 97.45 |  |
| 4 Oct | Sun | 12.35 | 98.80 |  |
| 5 Oct | Mon | 7.67 | 61.32 |  |
| 6 Oct | Tue | 8.40 | 67.19 |  |
| 7 Oct | Wed | 10.12 | 81.00 |  |
| 8 Oct | Thu | 15.49 | 123.94 | High |
| 9 Oct | Fri | 8.62 | 68.99 |  |
| 10 Oct | Sat | 3.53 | 28.20 | Very low |
| 11 Oct | Sun | 2.06 | 16.50 | Very low |
| 12 Oct | Mon | 5.72 | 45.78 |  |
| 13 Oct | Tue | 16.89 | 135.12 | High |
| 14 Oct | Wed | 20.87 | 166.99 | High |
| 15 Oct | Thu | 19.66 | 157.29 | High |
| 16 Oct | Fri | 10.95 | 87.57 |  |
| 17 Oct | Sat | 12.61 | 100.92 |  |
| 18 Oct | Sun | 11.59 | 92.69 |  |
| 19 Oct | Mon | 12.75 | 101.97 |  |
| 20 Oct | Tue | 9.03 | 72.24 |  |
| 21 Oct | Wed | 5.44 | 43.52 |  |
| 22 Oct | Thu | 5.53 | 44.25 |  |
| 23 Oct | Fri | 8.78 | 70.24 |  |
| 24 Oct | Sat | 17.50 | 140.01 | High |
| 25 Oct | Sun | 19.68 | 157.46 | High |
| 26 Oct | Mon | 9.64 | 77.14 |  |
| 27 Oct | Tue | 9.15 | 73.19 |  |
| 28 Oct | Wed | 7.74 | 61.94 |  |
| 29 Oct | Thu | 5.21 | 41.72 |  |
| 30 Oct | Fri | 8.98 | 71.84 |  |

## 9. High-use and unusual days

### High-use days

A day is marked high if it used more than 1.5 times the median day: 1.5 × 9.22 = **13.83 kWh**. This limit is a choice made for this analysis, not an official standard.

| Date | Energy (kWh) | AC energy (kWh) | AC hours |
|---|---|---|---|
| 8 October | 15.49 | 11.56 | 13.8 |
| 13 October | 16.89 | 11.87 | 13.2 |
| 14 October | 20.87 | 14.62 | 16.0 |
| 15 October | 19.66 | 14.84 | 16.2 |
| 24 October | 17.50 | 11.51 | 12.2 |
| 25 October | 19.68 | 14.16 | 15.6 |

### Unusual appliance use

Here each appliance is compared with its own median day.

| Date | Appliance | Energy that day (kWh) | Median day (kWh) | What happened |
|---|---|---|---|---|
| 8 October | Air Conditioner | 11.56 | 4.79 | The air conditioner ran without a break from 09:00 to 18:00 on a weekday. On no other weekday was it ON between 09:00 and 13:00. |
| 19 October | Water Heater | 6.99 | 1.08 | The water heater ran for 3 hours without a break, from 09:00 to 12:00. Its normal run is 30 minutes or less. |
| 27 October | Refrigerator | 3.01 | 1.46 | The compressor ran for about 12 hours without a break. Its normal run is 25 minutes or less. |

**Daily totals can hide faults.** 27 October used 9.15 kWh in total, which looks normal, although the refrigerator used double its usual amount. The alert system should check each appliance as well as the daily total.

### Very low days

Only 10 and 11 October used less than half the median. Most appliances stayed off, as if the family was away.

## 10. Are the calculations correct?

```
energy (kWh) = power (W) × (5 ÷ 60) hours ÷ 1000
cost (₹)     = energy (kWh) × 8
```

**Example, row 2 (air conditioner):** 1547.45 W × 5/60 ÷ 1000 = 0.128954 kWh, and 0.128954 × 8 = ₹1.031632. Both match the file.

| Check on all 69,120 rows | Rows with an error | Largest difference |
|---|---|---|
| Energy | 0 | 0.0000005 kWh (rounding only) |
| Cost | 0 | none |

The monthly totals agree too: 315.85 kWh × ₹8 = ₹2,526.80.

**Power cannot be checked from this file alone.** It also needs the power factor, which is not a column. The power factors, and a passing power check, are in `data_validation_report.md`.

## 11. Keep in mind for the next steps

- **Do not add up `daily_usage_hours`.** It repeats on every row. Take one value per appliance per day.
- **Refrigerator OFF does not mean unplugged.** Its compressor switches on and off all day.
- **OFF does not mean zero power,** because of standby use.
- **An ESP32 will send only live readings.** `daily_usage_hours` here is the finished total for the day, so a live system must build it up as the day goes on.
- **These patterns were designed into the simulation.** They are good for testing charts and alerts, but they are not evidence about a real home.

## 12. Pandas code to try yourself

Run this from the project folder. It only reads the CSV.

```python
import pandas as pd

df = pd.read_csv("data/household_energy_data.csv", parse_dates=["timestamp"])
df["date"] = df["timestamp"].dt.date

print(df.head(10))                                               # first 10 records
print(df.shape)                                                  # rows and columns
print(df.dtypes)                                                 # data types
print(df.isna().sum())                                           # missing values
print(df.duplicated().sum())                                     # duplicate rows
print(df.duplicated(["timestamp", "appliance_id"]).sum())        # repeated readings
print(df.groupby("appliance_name")[["energy_kwh", "estimated_cost"]].sum())
print(df.groupby("date")[["energy_kwh", "estimated_cost"]].sum())
print(df["energy_kwh"].sum(), df["estimated_cost"].sum())        # monthly totals

# check the calculations
print((df["energy_kwh"] - df["power"] * (5 / 60) / 1000).abs().max())
print((df["estimated_cost"] - df["energy_kwh"] * df["electricity_rate"]).abs().max())
```
