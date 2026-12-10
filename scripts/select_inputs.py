"""Recover the journal's compact extracts from the pinned October release ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from .upstream import ROOT, obtain_archive


def as_json(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def extract(archive):
    output = {}
    hashes = {}
    with ZipFile(archive) as bundle:
        def read(relative):
            path = "model/" + relative
            data = bundle.read(path)
            hashes[path] = hashlib.sha256(data).hexdigest()
            return data

        def records(relative):
            return json.loads(read(relative))

        for name in ("opening.json", "rdm_protocol.json", "debt_terms.json", "preferred_terms.json"):
            output[name] = read("data/" + name)
        for original, local in (
            ("figure_7_regret_objectives.csv", "regret.csv"),
            ("figure_5_matched_funding.csv", "matched-funding.csv"),
        ):
            output[local] = read("publication/figure_data/" + original)

        robustness = records("results/analysis/robustness_summary.json")
        ratios = records("analysis/bitcoin_per_share_analysis.json")
        accretion = {(r["policy"], r["horizon"]): r for r in ratios["original_summary"]
                     if r["phase"] == "main" and r["structure"] == "continuation"}
        counts = []
        for row in robustness:
            if row["phase"] == "main" and row["structure"] == "continuation":
                keep = {k: row[k] for k in ("policy", "horizon", "n", "cash_service", "preferred_continuity",
                                            "common_preservation", "joint_success")}
                matched = accretion[(row["policy"], row["horizon"])]
                if (row["n"], row["cash_service"]) != (matched["n"], matched["cash_service"]):
                    raise ValueError("Incompatible attainment and accumulation denominators")
                keep["bitcoin_growth"] = matched["cash_and_BPS_growth"]
                counts.append(keep)
        output["attainment.json"] = as_json(counts)
        output["shared-survival.json"] = as_json([
            {key: row[key] for key in ("phase", "structure", "horizon", "n")}
            for row in ratios["original_shared_survivor_domains"]
        ])

        fitted = records("results/analysis/scenario_discovery.json")
        selected = [row for row in fitted if (row["horizon"], row["policy"], row["structure"])
                    == ("2033-06-30", "common_12m", "continuation")]
        output["scenario-discovery.json"] = as_json({
            "all_settings": [{key: r[key] for key in ("key", "failure_of", "validation_screen_pass")} for r in fitted],
            "displayed": [{k: r[k] for k in ("failure_of", "rules", "holdout", "challenge")} for r in selected],
        })
        screens = records("results/technical_revision/capacity_outcome_counts.json")
        output["distribution-screens.json"] = as_json([
            {key: r[key] for key in ("phase", "distribution_mode", "policy", "n", "joint_success")}
            for r in screens if r["structure"] == "continuation" and r["horizon"] == "2033-06-30"
            and r["policy"] in ("common_12m", "retire_12m", "retire_protected_12m")
        ])
        funding = records("results/technical_revision/matched_funding_summary.json")
        cohort = next(r for r in funding if (r["phase"], r["horizon"], r["structure"]) ==
                      ("main", "2033-06-30", "continuation"))
        output["funding-cohort.json"] = as_json({
            k: cohort[k] for k in ("selected_futures", "reference_survivors", "all_mixes_matched_futures", "policies")
        })
        full_main = "model/results/rdm/main.jsonl"
        digest = hashlib.sha256()
        example = []
        closest = None
        with bundle.open(full_main) as stream:
            for line in stream:
                digest.update(line)
                case = json.loads(line)
                for row in case["rows"]:
                    if row["horizon"] != "2033-06-30" or row["structure"] != "continuation" or not row["cash_service"]:
                        continue
                    points = {key: row[key] for key in ("id", "policy", "joint_success", "common_backing_per_share", "Bitcoin_per_economic_share")}
                    if closest is None or points["Bitcoin_per_economic_share"] > closest["Bitcoin_per_economic_share"]:
                        closest = points
                    if case["id"] == "main_0000" and row["policy"] in ("common_12m", "dual_12m"):
                        example.append(points)
        hashes[full_main] = digest.hexdigest()
        failures = records("results/analysis/legal_headroom_cash_loss_cases.json")
        protected = [{k: r[k] for k in ("id", "structure", "last_date", "operating_shortfall")}
                     for r in failures if r["id"] == "challenge_0267"]
        output["path-examples.json"] = as_json({"main_0000": example, "closest_accumulation": closest,
                                                "protected_retirement": protected})
    output["source-hashes.json"] = as_json(dict(sorted(hashes.items())))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Optional local copy of the complete October release")
    parser.add_argument("--cache", type=Path, default=ROOT / "build" / "cache")
    parser.add_argument("--write-to", type=Path, help="Write a new set of extracts to a fresh directory")
    args = parser.parse_args()
    files = extract(obtain_archive(args.archive, args.cache))
    if args.write_to:
        args.write_to.mkdir(parents=True, exist_ok=False)
        for name, data in files.items():
            (args.write_to / name).write_bytes(data)
    else:
        saved = ROOT / "sources" / "october"
        if {p.name for p in saved.iterdir()} != set(files):
            raise ValueError("October source file list differs")
        for name, data in files.items():
            if data != (saved / name).read_bytes():
                raise ValueError(f"October extract differs: {name}")
        print(f"Verified {len(files)} compact files against the complete October release.")


if __name__ == "__main__":
    main()
