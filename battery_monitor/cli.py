"""CLI: python3 -m battery_monitor.cli <command>

Commands:
  simulate            run the built-in profile and print a summary
  analyse FILE.csv    replay a log with columns t_s,current_ma,voltage,temp_c
  ocv VOLTAGE         SoC estimate from a rested voltage
  health              SoH / remaining-life estimate from cycle count
"""
import argparse
import csv
import sys

from .alerts import check_alerts
from .coulomb import CoulombCounter
from .degradation import DegradationModel
from .ocv import soc_from_ocv
from .simulator import simulate


def cmd_simulate(args) -> int:
    rows, counter = simulate(capacity_mah=args.capacity, start_soc=args.start_soc)
    print(f"simulated {len(rows)} samples over {rows[-1]['t_s'] / 60:.0f} min")
    for r in rows[:: max(1, len(rows) // 8)]:
        print(f"  t={r['t_s']:6.0f}s  I={r['current_ma']:+7.0f} mA  "
              f"V={r['voltage']:.3f}  SoC={r['soc_percent']:5.1f}%  T={r['temp_c']:.1f} C")
    last = rows[-1]
    print(f"final SoC {last['soc_percent']:.1f}%  remaining {counter.remaining_mah:.0f} mAh")
    print(f"discharged {counter.discharged_mah:.0f} mAh, charged {counter.charged_mah:.0f} mAh, "
          f"EFC this run {counter.equivalent_full_cycles:.3f}")
    for a in check_alerts(last):
        print("ALERT:", a)
    return 0


def cmd_analyse(args) -> int:
    counter = CoulombCounter(args.capacity, args.start_soc)
    alerts, n, last = [], 0, None
    try:
        fh = open(args.file, newline="")
    except OSError as e:
        print(f"error: cannot open {args.file}: {e}", file=sys.stderr)
        return 1
    with fh:
        for row in csv.DictReader(fh):
            try:
                t = float(row["t_s"]); i = float(row["current_ma"])
                v = float(row["voltage"]) if row.get("voltage") else None
                temp = float(row["temp_c"]) if row.get("temp_c") else None
            except (KeyError, TypeError, ValueError) as e:
                print(f"error: bad row {row!r}: {e}", file=sys.stderr)
                return 1
            soc = counter.update_at(t, i)
            last = {"soc_percent": soc, "voltage": v, "current_ma": i, "temp_c": temp}
            alerts += check_alerts(last)
            n += 1
    if n == 0:
        print("error: no data rows", file=sys.stderr)
        return 1
    print(f"{n} samples, final SoC {counter.soc_percent:.1f}%, "
          f"remaining {counter.remaining_mah:.0f} mAh, "
          f"EFC {counter.equivalent_full_cycles:.3f}")
    print(f"{len(alerts)} alert(s)")
    for a in alerts[:10]:
        print("ALERT:", a)
    return 0


def cmd_ocv(args) -> int:
    print(f"{args.voltage:.2f} V (rested) -> about {soc_from_ocv(args.voltage):.0f}% SoC")
    return 0


def cmd_health(args) -> int:
    m = DegradationModel(args.capacity)
    soh = m.soh_percent(args.cycles, age_days=args.age_days, avg_temp_c=args.temp)
    print(f"SoH {soh:.1f}%  usable {m.usable_capacity_mah(args.cycles, age_days=args.age_days, avg_temp_c=args.temp):.0f} mAh "
          f"of {args.capacity:.0f} mAh rated")
    print(f"cycle-fade EOL (80% SoH) at about {m.cycles_until_eol(args.temp):.0f} EFC at {args.temp:.0f} C")
    for a in check_alerts({"soh_percent": soh}):
        print("ALERT:", a)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="battery-monitor", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simulate"); s.add_argument("--capacity", type=float, default=3000)
    s.add_argument("--start-soc", type=float, default=90); s.set_defaults(fn=cmd_simulate)
    a = sub.add_parser("analyse"); a.add_argument("file")
    a.add_argument("--capacity", type=float, default=3000)
    a.add_argument("--start-soc", type=float, default=100); a.set_defaults(fn=cmd_analyse)
    o = sub.add_parser("ocv"); o.add_argument("voltage", type=float); o.set_defaults(fn=cmd_ocv)
    h = sub.add_parser("health"); h.add_argument("--capacity", type=float, default=3000)
    h.add_argument("--cycles", type=float, required=True)
    h.add_argument("--age-days", type=float, default=0)
    h.add_argument("--temp", type=float, default=25); h.set_defaults(fn=cmd_health)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
