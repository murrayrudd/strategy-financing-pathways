"""Retrieve the frozen October RDM release used by the journal experiment."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "sources" / "versions.json").read_text(encoding="utf-8"))["rdm"]


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_archive(path):
    if path.stat().st_size != SPEC["archive_bytes"] or sha256(path) != SPEC["archive_sha256"]:
        raise ValueError(f"Release archive size or SHA-256 differs from the pinned October release: {path}")


def obtain_archive(archive, cache):
    if archive is not None:
        path = archive.resolve(strict=True)
        check_archive(path)
        return path
    cache.mkdir(parents=True, exist_ok=True)
    dest = cache / SPEC["archive_name"]
    if dest.is_file():
        check_archive(dest)
        return dest
    request = Request(SPEC["archive_url"], headers={"User-Agent": "Strategy-journal-replication/1.0"})
    with tempfile.NamedTemporaryFile(prefix="download-", dir=cache, delete=False) as temp:
        partial = Path(temp.name)
    try:
        print("Downloading the pinned October model release.", flush=True)
        with urlopen(request, timeout=90) as reply, partial.open("wb") as writer:
            shutil.copyfileobj(reply, writer)
        check_archive(partial)
        os.replace(partial, dest)
    finally:
        partial.unlink(missing_ok=True)
    return dest


@contextmanager
def released_model(archive, parent):
    with tempfile.TemporaryDirectory(prefix="october-model-", dir=parent) as temp:
        with ZipFile(archive) as bundle:
            for info in bundle.infolist():
                path = PurePosixPath(info.filename)
                if not path.parts or path.parts[0] != "model" or info.is_dir():
                    continue
                if ".." in path.parts or "\\" in info.filename:
                    raise ValueError(f"Unexpected path in release: {info.filename}")
                destination = Path(temp).joinpath(*path.parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(info) as source, destination.open("wb") as target:
                    shutil.copyfileobj(source, target)
        yield Path(temp) / "model"
