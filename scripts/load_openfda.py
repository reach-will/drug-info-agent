"""Load FDARxBench drug_labels and openFDA shortages & enforcement into Postgres.

    python scripts/load_openfda.py

Reads:
    data/raw/fdarxbench/labels.jsonl
    data/raw/openfda/shortages.json.zip
    data/raw/openfda/enforcement.json.zip

Writes:
    Postgres tables `drug_labels`, `shortages`, and `enforcement`
    (using DATABASE_URL or postgresql://druginfo:druginfo@localhost:5432/drug_info).
"""

from __future__ import annotations

import json
import zipfile
from datetime import date, datetime
from pathlib import Path

from drug_info_agent.data import load_drug_labels
from drug_info_agent.db import connect

RAW_OPENFDA = Path(__file__).resolve().parents[1] / "data" / "raw" / "openfda"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS drug_labels (
    set_id TEXT PRIMARY KEY,
    drug_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shortages (
    id SERIAL PRIMARY KEY,
    generic_name TEXT,
    status TEXT,
    availability TEXT,
    shortage_reason TEXT,
    dosage_form TEXT,
    presentation TEXT,
    company_name TEXT,
    initial_posting_date DATE,
    update_date DATE,
    discontinued_date TEXT,
    resolved_note TEXT,
    brand_names TEXT[] NOT NULL DEFAULT '{}',
    substance_names TEXT[] NOT NULL DEFAULT '{}',
    spl_set_ids TEXT[] NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS enforcement (
    recall_number TEXT PRIMARY KEY,
    event_id TEXT,
    status TEXT,
    classification TEXT,
    recalling_firm TEXT,
    product_description TEXT,
    reason_for_recall TEXT,
    recall_initiation_date DATE,
    center_classification_date DATE,
    report_date DATE,
    termination_date DATE,
    distribution_pattern TEXT,
    brand_names TEXT[] NOT NULL DEFAULT '{}',
    generic_names TEXT[] NOT NULL DEFAULT '{}',
    substance_names TEXT[] NOT NULL DEFAULT '{}',
    spl_set_ids TEXT[] NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_shortages_set_ids ON shortages USING GIN (spl_set_ids);
CREATE INDEX IF NOT EXISTS idx_enforcement_set_ids ON enforcement USING GIN (spl_set_ids);

CREATE TABLE IF NOT EXISTS pharmacist_requests (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    drug_name TEXT NOT NULL,
    question TEXT NOT NULL,
    summary TEXT NOT NULL,
    sources TEXT NOT NULL DEFAULT ''
);

GRANT SELECT, INSERT ON pharmacist_requests TO druginfo_handoff;
GRANT USAGE, SELECT ON SEQUENCE pharmacist_requests_id_seq TO druginfo_handoff;
"""


def read_openfda_zip(name: str) -> list[dict]:
    path = RAW_OPENFDA / f"{name}.json.zip"
    with zipfile.ZipFile(path) as archive, archive.open(archive.namelist()[0]) as f:
        return json.load(f)["results"]


def parse_date(value: str | None, fmt: str) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), fmt).date()
    except ValueError:
        return None


def main() -> None:
    labels = load_drug_labels()
    shortages = read_openfda_zip("shortages")
    enforcement = read_openfda_zip("enforcement")

    with connect(readonly=False) as conn:
        with conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)
            cur.execute("TRUNCATE drug_labels, shortages, enforcement RESTART IDENTITY")

            cur.executemany(
                "INSERT INTO drug_labels (set_id, drug_name) VALUES (%s, %s)",
                [(l.set_id, l.drug_name) for l in labels.values()],
            )

            cur.executemany(
                """
                INSERT INTO shortages (
                    generic_name, status, availability, shortage_reason,
                    dosage_form, presentation, company_name,
                    initial_posting_date, update_date, discontinued_date,
                    resolved_note, brand_names, substance_names, spl_set_ids
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        r.get("generic_name"),
                        r.get("status"),
                        r.get("availability"),
                        r.get("shortage_reason"),
                        r.get("dosage_form"),
                        r.get("presentation"),
                        r.get("company_name"),
                        parse_date(r.get("initial_posting_date"), "%m/%d/%Y"),
                        parse_date(r.get("update_date"), "%m/%d/%Y"),
                        r.get("discontinued_date"),
                        r.get("resolved_note"),
                        r.get("openfda", {}).get("brand_name", []),
                        r.get("openfda", {}).get("substance_name", []),
                        r.get("openfda", {}).get("spl_set_id", []),
                    )
                    for r in shortages
                ],
            )

            cur.executemany(
                """
                INSERT INTO enforcement (
                    recall_number, event_id, status, classification,
                    recalling_firm, product_description, reason_for_recall,
                    recall_initiation_date, center_classification_date,
                    report_date, termination_date, distribution_pattern,
                    brand_names, generic_names, substance_names, spl_set_ids
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        r["recall_number"],
                        r.get("event_id"),
                        r.get("status"),
                        r.get("classification"),
                        r.get("recalling_firm"),
                        r.get("product_description"),
                        r.get("reason_for_recall"),
                        parse_date(r.get("recall_initiation_date"), "%Y%m%d"),
                        parse_date(r.get("center_classification_date"), "%Y%m%d"),
                        parse_date(r.get("report_date"), "%Y%m%d"),
                        parse_date(r.get("termination_date"), "%Y%m%d"),
                        r.get("distribution_pattern"),
                        r.get("openfda", {}).get("brand_name", []),
                        r.get("openfda", {}).get("generic_name", []),
                        r.get("openfda", {}).get("substance_name", []),
                        r.get("openfda", {}).get("spl_set_id", []),
                    )
                    for r in enforcement
                ],
            )
        conn.commit()
    print(f"Loaded {len(labels)} drug_labels, {len(shortages)} shortages, {len(enforcement)} enforcement.")


if __name__ == "__main__":
    main()
