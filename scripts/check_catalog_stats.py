#!/usr/bin/env python3
"""Catalog statistics consistency check for the A01/A02/A03 physicochemical profile.

Reads the data embedded in a01-a02-profile/index.html (window.__DATA__) and checks
that every published breakdown is internally consistent:

* joint-distribution totals per catalog equal the embedded catalog sizes (N)
* Lipinski rule-of-five violation buckets (0, 1, 2+) sum to each catalog size
* MW and LogP histograms plus the unplotted out-of-range counts equal each catalog size
* HBD and HBA histograms equal each catalog size
* the header constants (CAT_A01, CAT_A02) equal the row counts in the download README

It also reports, without failing, the difference between the profile dataset and the
downloadable-catalog counts shown in the profile header, because that difference is a
business decision (which snapshot the page should describe), not an arithmetic error.

Usage: python3 scripts/check_catalog_stats.py [--profile PATH] [--readme PATH]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGS = ("A01", "A02", "A03")


def load_profile(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    marker = "window.__DATA__="
    start = text.find(marker)
    if start < 0:
        raise SystemExit(f"FAIL: {path} has no embedded window.__DATA__")
    data, _ = json.JSONDecoder().raw_decode(text[start + len(marker):])
    return data, text


def decode_joint(joint: dict) -> list[tuple[int, int, int, int, int, int, int]]:
    rows = []
    key = 0
    for i, delta in enumerate(joint["k"]):
        key += delta
        hba = key % 100
        rest = (key - hba) // 100
        hbd = rest % 10
        rest = (rest - hbd) // 10
        lp = rest % 100
        mw = (rest - lp) // 100
        rows.append((mw, lp, hbd, hba, joint["a"][i], joint["b"][i], joint["c"][i]))
    return rows


def readme_rows(path: Path) -> dict[str, int]:
    rows: dict[str, int] = {}
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"TimTec_(A0[12])_catalog_SDF\.zip\s+(\d+)", line)
        if m:
            rows[m.group(1)] = int(m.group(2))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", type=Path, default=ROOT / "a01-a02-profile" / "index.html")
    ap.add_argument("--readme", type=Path, default=None, help="optional local copy of downloads README.txt")
    args = ap.parse_args()

    data, text = load_profile(args.profile)
    errors: list[str] = []
    notes: list[str] = []

    n = {c: int(data["N"][c]) for c in CATALOGS}
    rows = decode_joint(data["J"])

    totals = {c: 0 for c in CATALOGS}
    viol = {c: [0, 0, 0] for c in CATALOGS}
    tm = round(500 / 10)
    tl = round(5 / 0.5)
    for mw, lp, hbd, hba, a, b, c3 in rows:
        failures = (mw > tm) + (lp > tl) + (hbd > 5) + (hba > 10)
        for cat, count in zip(CATALOGS, (a, b, c3)):
            totals[cat] += count
            viol[cat][min(failures, 2)] += count

    for cat in CATALOGS:
        if totals[cat] != n[cat]:
            errors.append(f"{cat}: joint distribution totals {totals[cat]:,} but N is {n[cat]:,}")
        if sum(viol[cat]) != n[cat]:
            errors.append(f"{cat}: Lipinski buckets sum to {sum(viol[cat]):,} but N is {n[cat]:,}")
        stats = data.get("stats", {}).get(cat, {})
        if stats and int(stats.get("valid", n[cat])) != n[cat]:
            errors.append(f"{cat}: stats.valid {stats.get('valid')} != N {n[cat]}")

    all_viol = [sum(viol[c][j] for c in CATALOGS) for j in range(3)]
    all_n = sum(n.values())
    if sum(all_viol) != all_n:
        errors.append(f"all catalogs: Lipinski buckets sum to {sum(all_viol):,} but N is {all_n:,}")

    # Histograms plus unplotted outliers.
    ov = data.get("ov", {})
    for key, ovkey in (("hmw", "mw"), ("hlp", "lp")):
        for cat in CATALOGS:
            drawn = sum(data[key][cat])
            outside = sum(ov.get(ovkey, {}).get(cat, [0, 0]))
            if drawn + outside != n[cat]:
                errors.append(
                    f"{cat}: {key} drawn {drawn:,} + outside range {outside:,} = {drawn + outside:,}, N is {n[cat]:,}"
                )
    for key in ("hhbd", "hhba"):
        for cat in CATALOGS:
            if sum(data[key][cat]) != n[cat]:
                errors.append(f"{cat}: {key} sums to {sum(data[key][cat]):,}, N is {n[cat]:,}")

    # Header constants vs downloadable catalog counts.
    consts = {}
    for name in ("CAT_A01", "CAT_A02"):
        m = re.search(rf"\b{name}\s*=\s*(\d+)", text)
        if not m:
            errors.append(f"header constant {name} not found")
        else:
            consts[name] = int(m.group(1))
    if args.readme:
        rd = readme_rows(args.readme)
        for name, cat in (("CAT_A01", "A01"), ("CAT_A02", "A02")):
            if cat in rd and name in consts and rd[cat] != consts[name]:
                errors.append(f"{name} {consts[name]:,} != download README {cat} rows {rd[cat]:,}")

    if "CAT_A01" in consts and consts["CAT_A01"] != n["A01"]:
        notes.append(
            f"NOTE: profile A01 dataset has {n['A01']:,} records; header shows downloadable A01 "
            f"{consts['CAT_A01']:,} (difference {n['A01'] - consts['CAT_A01']:+,}). "
            "Lipinski buckets and histograms follow the profile dataset."
        )
    if "CAT_A02" in consts and consts["CAT_A02"] != n["A02"]:
        notes.append(f"NOTE: profile A02 dataset {n['A02']:,} vs header {consts['CAT_A02']:,}")

    print(f"Profile dataset: A01 {n['A01']:,} + A02 {n['A02']:,} + A03 {n['A03']:,} = {all_n:,}")
    print(
        "Lipinski buckets (all catalogs): 0 violations {:,}, 1 violation {:,}, 2+ {:,} (sum {:,})".format(
            *all_viol, sum(all_viol)
        )
    )
    mw_out = sum(sum(ov.get("mw", {}).get(c, [0, 0])) for c in CATALOGS)
    lp_out = sum(sum(ov.get("lp", {}).get(c, [0, 0])) for c in CATALOGS)
    print(f"Unplotted out-of-range counts: MW {mw_out:,}, LogP {lp_out:,}")
    for line in notes:
        print(line)
    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    print("OK: profile statistics are internally consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
