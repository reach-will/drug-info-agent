import gzip
import json
import urllib.parse

import download_data as dd


def test_linked_set_ids_merges_tables_and_skips_unlinked_records():
    shortages = [{"openfda": {"spl_set_id": ["b", "a"]}}, {"openfda": {}}, {}]
    recalls = [{"openfda": {"spl_set_id": ["a", "c"]}}]
    assert dd.linked_set_ids(shortages, recalls) == ["a", "b", "c"]


def test_label_query_searches_every_id():
    query = urllib.parse.parse_qs(urllib.parse.urlparse(dd.label_query(["a", "b"])).query)
    assert query["search"] == ['set_id:("a" "b")']


def test_save_linked_labels_reports_missing_and_drops_repeats(tmp_path, monkeypatch):
    monkeypatch.setattr(dd, "fetch_labels", lambda ids: [{"set_id": "a"}, {"set_id": "a"}, {"set_id": "x"}])
    part = tmp_path / "labels.gz"
    assert dd.save_linked_labels(["a", "b"], part) == ["b"]
    with gzip.open(part, "rt", encoding="utf-8") as file:
        assert [json.loads(line) for line in file] == [{"set_id": "a"}]


def test_manifest_rejects_a_changed_file(tmp_path):
    manifest = dd.Manifest(tmp_path)
    part = dd.part_path(tmp_path / "file.txt")
    part.write_text("original")
    manifest.finish("file.txt", part, records=1)
    assert dd.Manifest(tmp_path).is_complete("file.txt")

    (tmp_path / "file.txt").write_text("damaged")
    assert not dd.Manifest(tmp_path).is_complete("file.txt")
