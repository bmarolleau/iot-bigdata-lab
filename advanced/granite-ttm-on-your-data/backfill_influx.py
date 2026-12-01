#!/usr/bin/env python3
"""Backfill a structured temperature time series into InfluxDB 2.x.

Optional advanced exercise (see the README in this folder): instead of waiting
for the Node-RED generator to produce ~1,000 points, write them in one go. The
signal is the same as the Node-RED node "Structured temperature generator":

    temp = 30 + 5 * sin(2*pi*n / 96) + Gaussian noise (sd 0.5)
           + drift of 0.04 degC per sample once the fault has started

The series ends "now" and goes back in time, so it appears at the end of the
`-1d` range used by the Flux queries of the lab.

Standard library only. Examples:

    python3 backfill_influx.py                       # 1000 points, 1 s apart
    python3 backfill_influx.py --fault-start 1.0     # healthy machine only
    python3 backfill_influx.py --out points.lp       # write line protocol to a file
    python3 backfill_influx.py --dry-run             # print a few lines, send nothing
"""
import argparse
import math
import os
import random
import sys
import time
import urllib.error
import urllib.request

PERIOD = 96          # samples per cycle (= forecast horizon of the 512-96 TTM model)
BASE_TEMP = 30.0     # degC
AMPLITUDE = 5.0      # degC
NOISE_SD = 0.5       # degC
DRIFT_PER_SAMPLE = 0.04  # degC added per sample once the fault has started
BATCH = 5000


def make_points(n_points, interval, end_ts, fault_start_fraction, seed):
    """Return a list of (timestamp_s, temp, humidity, object_temp)."""
    rng = random.Random(seed)
    fault_start = int(n_points * fault_start_fraction)
    start_ts = end_ts - (n_points - 1) * interval
    points = []
    for n in range(n_points):
        drift = DRIFT_PER_SAMPLE * (n - fault_start) if n >= fault_start else 0.0
        temp = (BASE_TEMP + AMPLITUDE * math.sin(2 * math.pi * n / PERIOD)
                + rng.gauss(0, NOISE_SD) + drift)
        humidity = 60 + 8 * math.cos(2 * math.pi * n / PERIOD) + rng.gauss(0, 1.0)
        object_temp = temp - 6 + rng.gauss(0, 0.3)
        points.append((start_ts + n * interval, temp, humidity, object_temp))
    return points


def to_line_protocol(points, measurement, device, location):
    """InfluxDB line protocol, timestamps in seconds (use precision=s)."""
    lines = []
    for ts, temp, humidity, object_temp in points:
        lines.append(
            "{m},deviceId={d},location={l} temp={t:.3f},humidity={h:.3f},objectTemp={o:.3f} {ts}".format(
                m=measurement, d=device, l=location, t=temp, h=humidity, o=object_temp, ts=ts
            )
        )
    return lines


def write_batch(url, org, bucket, token, lines):
    endpoint = "{}/api/v2/write?org={}&bucket={}&precision=s".format(
        url.rstrip("/"), urllib.request.quote(org), urllib.request.quote(bucket)
    )
    req = urllib.request.Request(
        endpoint,
        data="\n".join(lines).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": "Token " + token,
            "Content-Type": "text/plain; charset=utf-8",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--points", type=int, default=1000, help="number of points (default 1000)")
    p.add_argument("--interval", type=int, default=1, help="seconds between points (default 1)")
    p.add_argument("--fault-start", type=float, default=0.85,
                   help="fraction of the series after which the drift starts; 1.0 = no fault (default 0.85)")
    p.add_argument("--seed", type=int, default=42, help="random seed (default 42)")
    p.add_argument("--device", default="machine-forecast", help="deviceId tag (default machine-forecast)")
    p.add_argument("--location", default="factory-zone-a", help="location tag (default factory-zone-a)")
    p.add_argument("--measurement", default="iot_sensors", help="measurement name (default iot_sensors)")
    p.add_argument("--url", default=os.environ.get("INFLUXDB_URL", "http://localhost:8086"))
    p.add_argument("--org", default=os.environ.get("INFLUXDB_ORG", "bigdata-org"))
    p.add_argument("--bucket", default=os.environ.get("INFLUXDB_BUCKET", "iot"))
    p.add_argument("--token", default=os.environ.get("INFLUXDB_TOKEN", "iot-lab-token"))
    p.add_argument("--out", help="write the line protocol to this file instead of sending it")
    p.add_argument("--dry-run", action="store_true", help="print the first lines and exit")
    args = p.parse_args()

    if args.points < 1 or args.interval < 1 or not 0.0 <= args.fault_start <= 1.0:
        p.error("--points and --interval must be >= 1, and --fault-start must be between 0 and 1")

    points = make_points(args.points, args.interval, int(time.time()), args.fault_start, args.seed)
    lines = to_line_protocol(points, args.measurement, args.device, args.location)

    if args.dry_run:
        print("\n".join(lines[:5]))
        print("... ({} lines in total)".format(len(lines)))
        return 0

    if args.out:
        with open(args.out, "w") as f:
            f.write("\n".join(lines) + "\n")
        print("Wrote {} lines to {}".format(len(lines), args.out))
        return 0

    try:
        for i in range(0, len(lines), BATCH):
            write_batch(args.url, args.org, args.bucket, args.token, lines[i:i + BATCH])
    except urllib.error.HTTPError as e:
        print("InfluxDB rejected the write: HTTP {} {}\n{}".format(e.code, e.reason, e.read().decode()[:300]),
              file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print("Cannot reach InfluxDB at {}: {}\nIs the container running (docker compose ps)?".format(
            args.url, e.reason), file=sys.stderr)
        return 1

    print("Wrote {} points to bucket '{}' (deviceId={}), from {} UTC to now.".format(
        len(lines), args.bucket, args.device,
        time.strftime("%H:%M:%S", time.gmtime(points[0][0]))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
