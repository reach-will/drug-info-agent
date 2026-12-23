from drug_info_agent import db


class FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


class FakeConn:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        return FakeCursor(self._responses.pop(0))


def test_find_recalls_passes_set_ids_and_formats_dates():
    conn = FakeConn([
        [{"set_id": "set-1"}],
        [{
            "recall_number": "D-0194-2027",
            "status": "Ongoing",
            "classification": "Class II",
            "recalling_firm": "Example Pharma",
            "product_description": "Exampledrug 10 mg",
            "reason_for_recall": "Labeling",
            "recall_initiation_date": None,
            "center_classification_date": None,
            "report_date": __import__("datetime").date(2026, 12, 2),
            "termination_date": None,
            "brand_names": ["EXAMPLEDRUG"],
            "generic_names": ["EXAMPLE"],
            "match_type": "exact_product",
        }],
    ])
    rows = db.find_recalls(conn, "Exampledrug", limit=5)
    assert len(rows) == 1
    assert rows[0]["report_date"] == "2026-12-02"
    assert rows[0]["match_type"] == "exact_product"
    assert conn.calls[1][1] == {
        "set_ids": ["set-1"],
        "q": "exampledrug",
        "pat": "%exampledrug%",
        "limit": 5,
    }


def test_find_shortages_passes_set_ids_and_formats_dates():
    conn = FakeConn([
        [],
        [{
            "generic_name": "Example Generic",
            "status": "Current",
            "availability": "Available",
            "shortage_reason": "Demand",
            "dosage_form": "Tablet",
            "presentation": "Example Generic 10 mg",
            "company_name": "Example Pharma",
            "initial_posting_date": __import__("datetime").date(2023, 7, 26),
            "update_date": __import__("datetime").date(2026, 12, 2),
            "discontinued_date": None,
            "resolved_note": None,
            "brand_names": [],
            "match_type": "ingredient",
        }],
    ])
    rows = db.find_shortages(conn, "Example Generic")
    assert len(rows) == 1
    assert rows[0]["update_date"] == "2026-12-02"
    assert rows[0]["match_type"] == "ingredient"


def test_empty_drug_name_returns_empty_without_querying():
    conn = FakeConn([])
    assert db.find_recalls(conn, "   ") == []
    assert db.find_shortages(conn, "") == []
    assert conn.calls == []


def test_insert_pharmacist_request_commits_and_returns_id():
    class CommitConn(FakeConn):
        def __init__(self, responses):
            super().__init__(responses)
            self.committed = False

        def fetchone(self):
            return self._responses.pop(0)

        def execute(self, sql, params=None):
            self.calls.append((sql, params))
            return self

        def commit(self):
            self.committed = True

    conn = CommitConn([{"id": 7}])
    req_id = db.insert_pharmacist_request(
        conn,
        drug_name=" Pradaxa ",
        question=" Can they take ibuprofen? ",
        summary=" NSAIDs increase bleeding risk. ",
        sources=" (Pradaxa, passage 16) ",
    )
    assert req_id == 7
    assert conn.committed is True
    assert conn.calls[0][1] == {
        "drug_name": "Pradaxa",
        "question": "Can they take ibuprofen?",
        "summary": "NSAIDs increase bleeding risk.",
        "sources": "(Pradaxa, passage 16)",
    }
