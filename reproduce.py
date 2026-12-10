"""Rebuild the journal exhibits or repeat the June board-rules experiment."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from scripts.upstream import obtain_archive, released_model, sha256

ROOT = Path(__file__).resolve().parent


def check_package():
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        if sha256(ROOT / name) != expected:
            raise ValueError(f"Distributed file checksum differs: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "quick", "june", "june-tables"), nargs="?", default="quick")
    parser.add_argument("--work", type=Path, help="Output directory for this run")
    parser.add_argument("--archive", type=Path, help="Already downloaded complete October release ZIP")
    parser.add_argument("--cache", type=Path, default=ROOT / "build" / "cache", help="Directory for the verified release download")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least one")
    check_package()
    if args.mode == "verify":
        print("All distributed files match SHA256SUMS.")
        return
    work = (args.work or ROOT / "build" / args.mode).resolve()
    if work.exists():
        parser.error(f"Choose a new --work directory for this run. Already exists: {work}")
    work.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "quick":
        from scripts.exhibits import rebuild
        rebuild(work)
        return
    archive = obtain_archive(args.archive, args.cache)
    with released_model(archive, work.parent) as model:
        mode = "rerun" if args.mode == "june" else "tables"
        environment = dict(os.environ, PYTHONUTF8="1")
        subprocess.run([sys.executable, str(ROOT / "june" / "reproduce.py"), "--mode", mode,
                        "--release-model", str(model), "--work", str(work), "--workers", str(args.workers)], check=True, env=environment)
    print(f"Verified June results: {work / 'results'}")


if __name__ == "__main__":
    main()
