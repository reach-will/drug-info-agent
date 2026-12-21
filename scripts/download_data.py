"""Download the project's raw data into data/raw/.

    python scripts/download_data.py             # get whatever is missing
    python scripts/download_data.py --refresh   # also replace openFDA files

Writes, about 160 MB in all:

    fdarxbench/labels.jsonl          drug labels split into passages
    fdarxbench/qa.jsonl              questions with gold passages
    openfda/shortages.json.zip       drug shortages
    openfda/enforcement.json.zip     drug recalls
    openfda/ndc.json.zip             drug products
    openfda/drugsfda.json.zip        drug approvals
    openfda/linked_labels.jsonl.gz   full drug labels for drugs with a
                                     shortage or recall (not used yet)

FDARxBench is pinned to one commit, so it never changes. openFDA publishes
only its current data, so a later download can differ.

Every finished file is recorded in data/raw/manifest.json, with its source,
date, record count and SHA-256. A file counts as complete only if its
SHA-256 matches the manifest, so an interrupted run can simply be started
again.
"""

import argparse
import gzip
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

BENCH_COMMIT = "019785d2802c4ceec583e4d4b82b902d7a8f9910"
BENCH_URL = f"https://raw.githubusercontent.com/xiongbetty/FDARxBench/{BENCH_COMMIT}/data"
BENCH_FILES = {
    "fdarxbench/labels.jsonl": (
        f"{BENCH_URL}/labels/labels.jsonl",
        "f257a010e03d8d4248506181dae57c9033aa6a85be2832cda4754ba3f4dfc295",
    ),
    "fdarxbench/qa.jsonl": (
        f"{BENCH_URL}/qa/qa.jsonl",
        "fa789f79e082ef8fc07ccb23304183768d2653b5d02e4bf77ebb04eefa52596b",
    ),
}

OPENFDA_INDEX = "https://api.fda.gov/download.json"
OPENFDA_LABELS = "https://api.fda.gov/drug/label.json"
OPENFDA_TABLES = ("shortages", "enforcement", "ndc", "drugsfda")
LINKED_LABELS = "openfda/linked_labels.jsonl.gz"
BATCH_SIZE = 20  # labels per API request; openFDA allows 240 requests a minute

RETRY_STATUS = {429, 500, 502, 503, 504}


def open_url(url: str, attempts: int = 5):
    """Open a URL, waiting and retrying on temporary failures."""
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-downloader/0.1"})
    for attempt in range(1, attempts + 1):
        try:
            return urllib.request.urlopen(request, timeout=120)
        except (urllib.error.URLError, TimeoutError) as error:
            status = getattr(error, "code", None)
            temporary = status is None or status in RETRY_STATUS
            if attempt == attempts or not temporary:
                raise
            time.sleep(2**attempt)


def get_json(url: str) -> dict:
    with open_url(url) as response:
        return json.load(response)


def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def part_path(path: Path) -> Path:
    """Where a file is written until it is complete."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return path.with_name(path.name + ".part")


def save_url(url: str, part: Path) -> None:
    with open_url(url) as response, part.open("wb") as file:
        expected = response.headers.get("Content-Length")
        while chunk := response.read(1 << 20):
            file.write(chunk)
    if expected and part.stat().st_size != int(expected):
        raise RuntimeError(f"Incomplete download: {url}")


def read_zip(path: Path) -> list[dict]:
    """Read the records of an openFDA download (a zip holding one JSON file)."""
    with zipfile.ZipFile(path) as archive, archive.open(archive.namelist()[0]) as file:
        return json.load(file)["results"]


def count_lines(path: Path) -> int:
    with path.open("rb") as file:
        return sum(1 for line in file if line.strip())


def linked_set_ids(*tables: list[dict]) -> list[str]:
    """Label IDs mentioned by any record, sorted and without repeats."""
    return sorted(
        {
            set_id
            for table in tables
            for record in table
            for set_id in record.get("openfda", {}).get("spl_set_id", [])
        }
    )


def label_query(set_ids: list[str]) -> str:
    search = "set_id:(" + " ".join(f'"{set_id}"' for set_id in set_ids) + ")"
    return OPENFDA_LABELS + "?" + urllib.parse.urlencode({"search": search, "limit": 100})


def fetch_labels(set_ids: list[str]) -> list[dict]:
    try:
        return get_json(label_query(set_ids))["results"]
    except urllib.error.HTTPError as error:
        if error.code == 404:  # openFDA's answer when nothing matches
            return []
        raise


def save_linked_labels(set_ids: list[str], part: Path) -> list[str]:
    """Write one label per line. Return the IDs openFDA no longer has."""
    wanted, found = set(set_ids), set()
    with gzip.open(part, "wt", encoding="utf-8", newline="\n") as file:
        for start in range(0, len(set_ids), BATCH_SIZE):
            for label in fetch_labels(set_ids[start : start + BATCH_SIZE]):
                if label["set_id"] in wanted - found:
                    found.add(label["set_id"])
                    file.write(json.dumps(label, ensure_ascii=False) + "\n")
            print(f"\r  {min(start + BATCH_SIZE, len(set_ids))}/{len(set_ids)} labels", end="", flush=True)
    print()
    return sorted(wanted - found)


class Manifest:
    def __init__(self, root: Path):
        self.root = root
        self.path = root / "manifest.json"
        self.files = json.loads(self.path.read_text("utf-8")) if self.path.exists() else {}

    def is_complete(self, name: str) -> bool:
        path = self.root / name
        return name in self.files and path.exists() and sha256(path) == self.files[name]["sha256"]

    def finish(self, name: str, part: Path, **details) -> None:
        """Move a finished download into place and record it."""
        path = self.root / name
        part.replace(path)
        self.files[name] = {
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
            "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
            **details,
        }
        temporary = part_path(self.path)
        temporary.write_text(json.dumps(self.files, indent=2) + "\n", "utf-8")
        temporary.replace(self.path)


def download_benchmark(manifest: Manifest) -> None:
    for name, (url, expected) in BENCH_FILES.items():
        if manifest.is_complete(name) and manifest.files[name]["sha256"] == expected:
            print(f"{name}: already complete")
            continue
        print(f"{name}: downloading")
        part = part_path(manifest.root / name)
        save_url(url, part)
        if sha256(part) != expected:
            raise RuntimeError(f"{name} does not match its expected SHA-256")
        manifest.finish(name, part, url=url, records=count_lines(part), commit=BENCH_COMMIT)


def download_openfda(manifest: Manifest, refresh: bool) -> None:
    names = {table: f"openfda/{table}.json.zip" for table in OPENFDA_TABLES}
    missing = [t for t, name in names.items() if refresh or not manifest.is_complete(name)]
    index = get_json(OPENFDA_INDEX)["results"]["drug"] if missing else {}

    for table, name in names.items():
        if table not in missing:
            print(f"{name}: already complete")
            continue
        print(f"{name}: downloading")
        source = index[table]
        if len(source["partitions"]) != 1:
            raise RuntimeError(f"openFDA now splits '{table}' into several files")
        url = source["partitions"][0]["file"]
        part = part_path(manifest.root / name)
        save_url(url, part)
        records = len(read_zip(part))
        if records != source["total_records"]:
            raise RuntimeError(f"{name} has {records} records, expected {source['total_records']}")
        manifest.finish(name, part, url=url, records=records, export_date=source["export_date"])

    # The label list comes from these two files, so it is only valid for them.
    parents = {t: manifest.files[names[t]]["sha256"] for t in ("shortages", "enforcement")}
    if (
        not refresh
        and manifest.is_complete(LINKED_LABELS)
        and manifest.files[LINKED_LABELS]["built_from"] == parents
    ):
        print(f"{LINKED_LABELS}: already complete")
        return
    print(f"{LINKED_LABELS}: downloading")
    set_ids = linked_set_ids(*(read_zip(manifest.root / names[t]) for t in parents))
    part = part_path(manifest.root / LINKED_LABELS)
    not_found = save_linked_labels(set_ids, part)
    manifest.finish(
        LINKED_LABELS,
        part,
        url=OPENFDA_LABELS,
        records=len(set_ids) - len(not_found),
        not_found=not_found,
        built_from=parents,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the raw data into data/raw/.")
    parser.add_argument("--refresh", action="store_true", help="replace openFDA files with the latest")
    args = parser.parse_args()

    manifest = Manifest(RAW)
    download_benchmark(manifest)
    download_openfda(manifest, args.refresh)

    print(f"\nData is in {RAW}")
    for name, details in manifest.files.items():
        print(f"  {name}: {details['records']:,} records, {details['bytes'] / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
