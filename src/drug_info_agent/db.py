"""Read-only Postgres queries for openFDA recalls and shortages."""

from __future__ import annotations

import os
from datetime import date

import psycopg
from psycopg.rows import dict_row

DEFAULT_RO_DSN = "postgresql://druginfo_ro:druginfo_ro@localhost:5432/drug_info"
DEFAULT_ADMIN_DSN = "postgresql://druginfo:druginfo@localhost:5432/drug_info"
DEFAULT_HANDOFF_DSN = "postgresql://druginfo_handoff:druginfo_handoff@localhost:5432/drug_info"


def connect(dsn: str | None = None, *, readonly: bool = True) -> psycopg.Connection:
    """Open a Postgres connection (read-only role by default)."""
    if dsn is None:
        dsn = (
            os.environ.get("DATABASE_URL_RO", DEFAULT_RO_DSN)
            if readonly
            else os.environ.get("DATABASE_URL", DEFAULT_ADMIN_DSN)
        )
    return psycopg.connect(dsn, row_factory=dict_row)


def connect_handoff(dsn: str | None = None) -> psycopg.Connection:
    """Open a Postgres connection as the handoff role (pharmacist_requests only)."""
    if dsn is None:
        dsn = os.environ.get("DATABASE_URL_HANDOFF", DEFAULT_HANDOFF_DSN)
    return psycopg.connect(dsn, row_factory=dict_row)


def _iso(value: date | str | None) -> str | None:
    return value.isoformat() if isinstance(value, date) else value


def matching_set_ids(conn: psycopg.Connection, drug_name: str) -> list[str]:
    """Return FDARxBench set_ids whose drug_name matches the query."""
    q = drug_name.strip().lower()
    if not q:
        return []
    rows = conn.execute(
        "SELECT set_id FROM drug_labels WHERE LOWER(drug_name) LIKE %s",
        (f"%{q}%",),
    ).fetchall()
    return [r["set_id"] for r in rows]


def find_recalls(
    conn: psycopg.Connection, drug_name: str, limit: int = 10
) -> list[dict]:
    """Return openFDA recalls matching by exact product or ingredient."""
    q = drug_name.strip().lower()
    if not q:
        return []
    set_ids = matching_set_ids(conn, q)
    rows = conn.execute(
        """
        SELECT
            recall_number,
            status,
            classification,
            recalling_firm,
            product_description,
            reason_for_recall,
            recall_initiation_date,
            center_classification_date,
            report_date,
            termination_date,
            brand_names,
            generic_names,
            CASE
                WHEN spl_set_ids && %(set_ids)s
                  OR EXISTS (
                      SELECT 1 FROM unnest(brand_names) b WHERE LOWER(b) = %(q)s
                  )
                THEN 'exact_product'
                ELSE 'ingredient'
            END AS match_type
        FROM enforcement
        WHERE spl_set_ids && %(set_ids)s
           OR EXISTS (SELECT 1 FROM unnest(brand_names) b WHERE b ILIKE %(pat)s)
           OR EXISTS (SELECT 1 FROM unnest(generic_names) g WHERE g ILIKE %(pat)s)
           OR EXISTS (SELECT 1 FROM unnest(substance_names) s WHERE s ILIKE %(pat)s)
           OR product_description ILIKE %(pat)s
        ORDER BY
            (spl_set_ids && %(set_ids)s) DESC,
            report_date DESC NULLS LAST,
            recall_number DESC
        LIMIT %(limit)s
        """,
        {"set_ids": set_ids, "q": q, "pat": f"%{q}%", "limit": limit},
    ).fetchall()
    for r in rows:
        for k in (
            "recall_initiation_date",
            "center_classification_date",
            "report_date",
            "termination_date",
        ):
            r[k] = _iso(r[k])
    return rows


def find_shortages(
    conn: psycopg.Connection, drug_name: str, limit: int = 10
) -> list[dict]:
    """Return openFDA drug shortages matching by exact product or ingredient."""
    q = drug_name.strip().lower()
    if not q:
        return []
    set_ids = matching_set_ids(conn, q)
    rows = conn.execute(
        """
        SELECT
            generic_name,
            status,
            availability,
            shortage_reason,
            dosage_form,
            presentation,
            company_name,
            initial_posting_date,
            update_date,
            discontinued_date,
            resolved_note,
            brand_names,
            CASE
                WHEN spl_set_ids && %(set_ids)s
                  OR EXISTS (
                      SELECT 1 FROM unnest(brand_names) b WHERE LOWER(b) = %(q)s
                  )
                THEN 'exact_product'
                ELSE 'ingredient'
            END AS match_type
        FROM shortages
        WHERE spl_set_ids && %(set_ids)s
           OR generic_name ILIKE %(pat)s
           OR presentation ILIKE %(pat)s
           OR EXISTS (SELECT 1 FROM unnest(brand_names) b WHERE b ILIKE %(pat)s)
           OR EXISTS (SELECT 1 FROM unnest(substance_names) s WHERE s ILIKE %(pat)s)
        ORDER BY
            (spl_set_ids && %(set_ids)s) DESC,
            update_date DESC NULLS LAST,
            id DESC
        LIMIT %(limit)s
        """,
        {"set_ids": set_ids, "q": q, "pat": f"%{q}%", "limit": limit},
    ).fetchall()
    for r in rows:
        for k in ("initial_posting_date", "update_date"):
            r[k] = _iso(r[k])
    return rows


def insert_pharmacist_request(
    conn: psycopg.Connection,
    *,
    drug_name: str,
    question: str,
    summary: str,
    sources: str = "",
) -> int:
    """Insert an approved pharmacist review request and return its id."""
    row = conn.execute(
        """
        INSERT INTO pharmacist_requests (drug_name, question, summary, sources)
        VALUES (%(drug_name)s, %(question)s, %(summary)s, %(sources)s)
        RETURNING id
        """,
        {
            "drug_name": drug_name.strip(),
            "question": question.strip(),
            "summary": summary.strip(),
            "sources": sources.strip(),
        },
    ).fetchone()
    conn.commit()
    return int(row["id"])
