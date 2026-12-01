# Advanced (optional): forecast your own temperature data with Granite TTM

This folder is **not part of the main lab**. It is a follow-up to Section 9 of the main [README](../../README.md), for students or instructors who have completed IBM's Lab 1 and want to replace the workshop's electricity-demand dataset with the `temp` measurements of their own IoT pipeline.

Expect about 1 to 1.5 hours, including data collection. It is a small Python exercise on its own.

| File | Purpose |
|---|---|
| [`generator_flow.json`](./generator_flow.json) | Node-RED flow: a structured temperature generator (cycle + noise + optional drift fault) |
| [`backfill_influx.py`](./backfill_influx.py) | Writes the same signal directly into InfluxDB (standard library only) |
| [`granite_ttm_forecast.ipynb`](./granite_ttm_forecast.ipynb) | Notebook modelled on the workshop's Labs 1 and 2, reading a CSV exported from InfluxDB |

## Why not the Section 6.4 generator?

It produces uniform random values. There is nothing to forecast in pure noise. This generator uses
`temp = 30 + 5 · sin(2π · n / 96) + noise (σ = 0.5)`, plus a drift of 0.04 °C per sample after you click *Start fault*.

## Step 1. Generate about 1,000 points

The `512-96` TTM model reads 512 points and predicts 96, so you need at least **608 consecutive points**, and more to also test a fault window.

**Option A: Node-RED (about 17 minutes).** Import [`generator_flow.json`](./generator_flow.json) (Menu, Import). Connect the output of *Structured temperature generator* to the MQTT publish node of your flow, with your own unique topic. Its `deviceId` is `machine-forecast`. Enable the inject *Structured 1 s (disabled)* and deploy. After about 14 minutes, click *Start fault (drift)* and let it run at least 96 more seconds. This sends about 1,000 messages to the shared public broker, so keep your unique topic.

**Option B: backfill (instant).** From this folder, with the Compose environment running:

```bash
python3 backfill_influx.py                     # 1,000 points, 1 s apart, fault after 85 %
python3 backfill_influx.py --fault-start 1.0   # healthy machine, no fault
```

Defaults match [`.env.example`](../../.env.example). Otherwise pass `--token`, `--org`, `--bucket`, or set `INFLUXDB_TOKEN`, `INFLUXDB_ORG`, `INFLUXDB_BUCKET`. The backfill ends "now", and the query below reads the last day.

## Step 2. Export a regular series to CSV

A plain query returns one row per field with irregular timestamps. Aggregate into fixed windows and pivot, in the InfluxDB Data Explorer (Script editor):

```flux
from(bucket: "iot")
  |> range(start: -1d)
  |> filter(fn: (r) => r["_measurement"] == "iot_sensors")
  |> filter(fn: (r) => r["deviceId"] == "machine-forecast")
  |> filter(fn: (r) => r["_field"] == "temp")
  |> aggregateWindow(every: 1s, fn: mean, createEmpty: false)
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> keep(columns: ["_time", "temp"])
```

Download the result as CSV and save it as `influx_export.csv` next to the notebook. InfluxDB writes an *annotated CSV* (`#group`, `#datatype`, `#default` header lines); the notebook skips them. Keep `every:` equal to your sampling interval.

## Step 3. Run the notebook

Python 3.11 or 3.12, or Google Colab (upload the CSV in the *Files* panel). The first cell installs `granite-tsfm` (same pinned version as the workshop) and the model is downloaded from Hugging Face, so an internet connection is required. See the [workshop pre-work](https://ibm-granite-community.github.io/granite-timeseries-workshop/pre-work/).

The notebook inspects and regularizes the series, forecasts 96 points from the previous 512, compares predicted and actual values (MAE, RMSE, two naive baselines), and draws a forecast ± 3σ band to flag points that look abnormal.

## Results from a test run

Backfilled data, 1,000 points, drift starting at point 850:

| Window | TTM MAE (°C) | Last-value MAE | Repeat-previous-96 MAE |
|---|---|---|---|
| Normal | 0.60 | 4.66 | 0.63 |
| Fault | 2.09 | 6.32 | 1.93 |

On a clean periodic signal, repeating the previous cycle is hard to beat, and TTM did not beat it on the fault window. Report what you observe instead of assuming that the foundation model always wins. In the fault window, 52 of 96 points fell outside the band, with 0 outside it in the normal window.

## Discussion

1. After how many points does the actual temperature leave the band? Is that early enough to act at your sampling interval?
2. Change 3σ to 2σ and 5σ. What happens to false alarms and to detection? Who pays for each kind of error?
3. Would a fixed 40 °C threshold have detected the fault earlier or later than the band?

## Troubleshooting

| Symptom | Check |
|---|---|
| `Columns {...} not found` | The query needs `pivot` and `keep(columns: ["_time", "temp"])`. |
| `Need at least 608 points` | Collect more data. |
| Flat forecast | The series has no cycle (for example the Section 6.4 generator). |
| Large gap in the interval check | Messages were lost on the public broker. Use the backfill. |
| `ORIGIN_FAULT is too late` | You need at least 96 points after the origin. |
| Empty CSV | The range reads the last day only, and `deviceId` must be `machine-forecast`. |
