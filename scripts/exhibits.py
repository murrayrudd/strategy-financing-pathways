"""Rebuild journal tables and figures from versioned records and check the printed values."""
from collections import Counter, defaultdict
import csv
from datetime import date
import gzip
import json
import os
from pathlib import Path
import shutil
from statistics import median
import tempfile

from .upstream import ROOT

OCTOBER = ROOT / "sources" / "october"
PUBLISHED = ROOT / "tables"
JUNE = ROOT / "june"
HORIZON = "2033-06-30"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerows(rows)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def attainment_table():
    records = read_json(OCTOBER / "attainment.json")
    counts = {(record["policy"], record["horizon"]): record for record in records}
    check(len(records) == len(counts) == 16, "Table 3 needs eight policies at both horizons")
    fields = ("cash_service", "preferred_continuity", "common_preservation", "joint_success", "bitcoin_growth")
    families = (("common", "Common"), ("dual", "Dual"), ("capped", "Capped dual"), ("retire", "Retirement"))
    rows = []
    for months in (3, 12):
        for family, name in families:
            policy = f"{family}_{months}m"
            row = [f"{name} {months}m"]
            for horizon in ("2031-06-30", HORIZON):
                record = counts[policy, horizon]
                check(record["n"] == 2000, f"Table 3 denominator differs for {policy} at {horizon}")
                row.extend(f"{record[field]:,}" for field in fields)
            rows.append(row)
    return rows


def scenario_table():
    raw = read_json(OCTOBER / "scenario-discovery.json")
    fits = {r["failure_of"]: r for r in raw["displayed"]}
    total = Counter(r["failure_of"] for r in raw["all_settings"])
    passed = Counter(r["failure_of"] for r in raw["all_settings"] if r["validation_screen_pass"])
    cost = fits["preferred_continuity"]["rules"][1]["annual_legal_budget"]["hi"]
    trend = fits["common_preservation"]["rules"][0]["cagr"]["hi"]
    conditions = [
        ("cash_service", "Cash service", "Two fitted regions with low precision"),
        ("preferred_continuity", "Preferred continuity", f"Zero allowance or finite annual capacity ≤${cost / 1e9:.2f}bn"),
        ("common_preservation", "Common backing", f"Underlying annual Bitcoin trend ≤{trend:.2%}"),
    ]
    check(len(fits["cash_service"]["rules"]) == 2, "Cash-service fitted regions")
    rows = []
    for key, title, condition in conditions:
        fit = fits[key]
        row = [title, condition]
        for population in ("holdout", "challenge"):
            group = fit[population]
            density = 100 * group["hits"] / group["inside"]
            coverage = 100 * group["hits"] / group["failures"]
            row.append(f"{density:.1f} / {coverage:.1f}")
        rows.append([*row, f"{passed[key]} / {total[key]}"])
    return rows


def distribution_table():
    data = read_json(OCTOBER / "distribution-screens.json")
    cells = {(r["phase"], r["distribution_mode"], r["policy"]): r for r in data}
    screens = [
        ("calendar_allowance", "Annual allowance"), ("rolling_allowance", "Rolling allowance"),
        ("no_exogenous_allowance", "No added allowance"), ("net_asset_screen", "Net assets"),
        ("net_asset_screen_20", "Net assets, 20% haircut"),
    ]
    rows = []
    for key, label in screens:
        row = [label]
        for phase, n in (("main", 125), ("challenge", 128)):
            for policy in ("common_12m", "retire_12m", "retire_protected_12m"):
                record = cells[phase, key, policy]
                check(record["n"] == n, "Distribution-screen denominator")
                row.append(str(record["joint_success"]))
        rows.append(row)
    return rows


def board_table():
    groups = defaultdict(dict)
    with gzip.open(JUNE / "records" / "primary_groups.jsonl.gz", "rt", encoding="utf-8") as stream:
        for line in stream:
            for row in json.loads(line)["group"]["rows"]:
                if row["horizon"] != HORIZON:
                    continue
                cell = groups[row["authority"], row["forecast"], row["policy"]]
                check(row["id"] not in cell, "Duplicate June endpoint")
                cell[row["id"]] = (row["cash_service"], row["joint_success"], row["path_sha256"])
    first = next(iter(groups.values()))
    check(len(groups) == 8 and len(first) == 125, "June design")
    rows = []
    for auth, name in (("pooled", "Pooled"), ("june", "June 2026 rules")):
        for forecast, label in (("informed", "Informed"), ("fixed50", "50%")):
            row = [name, label]
            for policy in ("common_12m", "retire_12m"):
                cell = groups[auth, forecast, policy]
                check(cell.keys() == first.keys() and all(cell[k][2] == first[k][2] for k in cell),
                      "June comparisons use the same external futures")
                row.extend([str(sum(r[0] for r in cell.values())), str(sum(r[1] for r in cell.values()))])
            rows.append(row)
    return rows


def note_schedule():
    def display_date(value):
        day = date.fromisoformat(value)
        return f"{day:%b} {day.day}, {day.year}"
    return [
        [r["instrument"], f"{r['principal_usd'] / 1e6:,.3f}", f"{100 * float(r['coupon_rate']):g}%",
         display_date(r["holder_put_nominal"]), display_date(r["maturity_nominal"])]
        for r in read_json(OCTOBER / "debt_terms.json")
    ]


def quarter_and_break_even(target):
    source = read_rows(ROOT / "sources" / "quarter-end.csv")
    rows = [["date", "bitcoin_held", "basic_sats", "assumed_diluted_sats",
             "change_basic_percent", "change_assumed_diluted_percent"]]
    initial = None
    for row in source:
        units = int(row["bitcoin_held"])
        basic = int(row["class_a_thousands"]) + int(row["class_b_thousands"])
        check(basic == int(row["basic_thousands"]), "Basic share reconciliation")
        diluted = int(row["assumed_diluted_thousands"])
        ratios = [units * 1e8 / (1000 * n) for n in (basic, diluted)]
        check([round(r) for r in ratios] == [int(row["reported_basic_sats"]), int(row["reported_diluted_sats"])],
              "Computed and filed share ratios differ")
        if initial is None:
            initial = ratios
        change = [f"{100 * (v / start - 1):.1f}" for v, start in zip(ratios, initial)]
        rows.append([row["date"], units, *[round(v) for v in ratios], *change])
    save_csv(target / "september-quarter.csv", rows)
    opening = read_json(OCTOBER / "opening.json")
    bps = opening["btc"] / opening["basic_common_shares_rounded"]
    spot = opening["bitcoin_spot_usd_rounded"]
    quote = read_json(OCTOBER / "rdm_protocol.json")["price_anchor_usd"]
    costs = read_json(ROOT / "sources" / "transaction-costs.json")
    net = (1 - costs["common_issue_cost"]) * (1 - costs["bitcoin_buy_cost"])
    price = bps * spot / net
    check(round(price, 2) == 135.16, "Opening break-even issue price")
    save_csv(target / "opening-accretion.csv", [
        ["opening_sats_per_share", "bitcoin_spot_usd", "common_quote_usd", "sats_bought_per_new_share",
         "break_even_common_issue_price_usd"], [round(bps * 1e8), spot, quote, round(net * quote / spot * 1e8), f"{price:.2f}"]
    ])


def path_examples(target):
    source = read_json(OCTOBER / "path-examples.json")
    opening = read_json(OCTOBER / "opening.json")
    initial = opening["btc"] / opening["basic_common_shares_rounded"]
    closest = source["closest_accumulation"]
    shortfall = (1 - closest["Bitcoin_per_economic_share"] / initial) * 100
    check(round(shortfall, 3) == .084, "Accumulation near miss")
    rows = [["case", "policy_or_valuation", "measure", "value", "unit"]]
    for row in source["main_0000"]:
        rows.append([row["id"], row["policy"], "common backing", f"{row['common_backing_per_share']:.2f}", "USD per share"])
        rows.append([row["id"], row["policy"], "Bitcoin backing", round(row["Bitcoin_per_economic_share"] * 1e8), "satoshis per share"])
    rows.append([closest["id"], closest["policy"], "shortfall from opening accumulation", f"{shortfall:.3f}", "percent"])
    for row in source["protected_retirement"]:
        miss = row["operating_shortfall"]
        rows.append([row["id"], row["structure"], "operating shortfall " + miss["date"], f"{miss['amount_usd']:.2f}", "USD"])
    note = read_json(JUNE / "results" / "main_0032_first_shortfall.json")
    for name in ("requested", "unrestricted", "reserve", "shortfall"):
        rows.append(["main_0032", "common_12m", f"{name} at {note['date']} put", f"{note[name]:.2f}", "USD"])
    save_csv(target / "path-examples.csv", rows)


def timing_check(target):
    primary, alternative = {}, {}
    for filename, rows_by_id in [("primary_groups.jsonl.gz", primary), ("timing_groups.jsonl.gz", alternative)]:
        with gzip.open(JUNE / "records" / filename, "rt", encoding="utf-8") as stream:
            for line in stream:
                for r in json.loads(line)["group"]["rows"]:
                    if r["horizon"] != HORIZON:
                        continue
                    if rows_by_id is primary and (r["authority"], r["forecast"]) != ("june", "fixed50"):
                        continue
                    key = (r["policy"], r["id"])
                    check(key not in rows_by_id, "Duplicate timing comparison")
                    rows_by_id[key] = r
    check(primary.keys() == alternative.keys() and len(primary) == 250, "June timing pairs")
    reported = read_rows(JUNE / "results" / "timing_paired.csv")
    rows = [["policy", "outcome", "baseline", "revised", "paired_gains", "paired_losses"]]
    for policy in ("common_12m", "retire_12m"):
        cases = [k for k in primary if k[0] == policy]
        for outcome in ("cash_service", "joint_success"):
            before = [primary[k][outcome] for k in cases]
            after = [alternative[k][outcome] for k in cases]
            check(all(primary[k]["path_sha256"] == alternative[k]["path_sha256"] for k in cases), "Timing path identity")
            gain = sum((not x) and y for x,y in zip(before,after))
            loss = sum(x and (not y) for x,y in zip(before,after))
            published = next(r for r in reported if (r["horizon"],r["policy"],r["outcome"]) == (HORIZON,policy,outcome))
            check((sum(after),gain,loss) == tuple(int(published[k]) for k in ("total","gain","loss")), "Timing results differ")
            rows.append([policy, outcome, sum(before), sum(after), gain, loss])
    save_csv(target / "timing-check.csv", rows)


def audit_matched_funding():
    pairs = read_rows(OCTOBER / "matched-funding.csv")
    points = [(float(r["BPS_change_satoshis"]), float(r["common_backing_change_dollars"])) for r in pairs]
    cohort = read_json(OCTOBER / "funding-cohort.json")
    half = next(r for r in cohort["policies"] if r["policy"] == "replay_STRC_50pct")
    check(len({r["future_id"] for r in pairs}) == len(points) == half["paired_common_survivors"] == 90,
          "Matched-funding survivor count")
    check(half["n"] - half["cash_service"] == 2 and half["n"] == cohort["all_mixes_matched_futures"] == 92,
          "Matched-funding alternative failures")
    quadrants = Counter((x > 0, x == 0, y > 0) for x,y in points)
    check(quadrants == {(True, False, True):33, (True, False, False):29,
                        (False, False, False):26, (False, True, False):2}, "Figure 5 signed changes")
    return {"matched": half["n"], "shared_survivors": len(points),
            "median_change_sats": round(median(x for x,y in points)),
            "median_change_backing_usd": round(median(y for x,y in points), 2)}


def rebuild(destination):
    from .plots import render_all
    from .quarter_flows import quarter_cash_bridge
    with tempfile.TemporaryDirectory(prefix="journal-exhibits-", dir=destination.parent) as temp:
        stage = Path(temp) / "output"
        tables = stage / "tables"
        tables.mkdir(parents=True)
        calculations = {
            "3": (2, attainment_table()),
            "4": (1, scenario_table()),
            "5": (2, distribution_table()),
            "6": (2, board_table()),
            "A2": (1, note_schedule()),
        }
        for source in sorted(PUBLISHED.glob("table-*.csv")):
            label = source.stem.removeprefix("table-")
            if label in calculations:
                header_rows, computed = calculations[label]
                with source.open(encoding="utf-8",newline="") as stream:
                    reference = list(csv.reader(stream))
                check(computed == reference[header_rows:], f"Journal Table {label} differs from the manuscript")
                save_csv(tables / source.name, [*reference[:header_rows], *computed])
            else:
                shutil.copyfile(source, tables / source.name)
        quarter_and_break_even(tables)
        sources, uses = quarter_cash_bridge()
        cash_rows = [["side", "item", "usd_thousands"]]
        for side, flows in (("source", sources), ("use_or_balance_change", uses)):
            cash_rows.extend((side, item, amount) for item, amount in flows.items())
        save_csv(tables / "quarter-cash-bridge.csv", cash_rows)
        path_examples(tables)
        timing_check(tables)
        summary = audit_matched_funding()
        render_all(stage / "figures")
        (stage / "verification.json").write_text(json.dumps({
            "recalculated_tables":list(calculations), "archived_descriptive_tables":["1","2","A1","B1","B2"],
            "june_futures_per_cell":125, "matched_funding":summary
        }, indent=2) + "\n",encoding="utf-8")
        if destination.exists():
            raise FileExistsError(destination)
        os.rename(stage, destination)
    print(f"Rebuilt six figures and verified five numerical tables. Ten manuscript tables available in {tables.name}/ under {destination}.")
