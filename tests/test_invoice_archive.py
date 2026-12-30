import io
import json
from PIL import Image, ImageDraw
from openpyxl import load_workbook
import pandas as pd
import pytest
from invoice_archive import ArchiveClient, ArchiveConfig, ArchiveError, compressed_evidence, sha, REFERENCE
from excel_export import build_excel_workbook


def sample_png():
    img = Image.new("RGB", (1200, 1700), "white")
    draw = ImageDraw.Draw(img)
    for y in range(40, 1600, 35):
        draw.text((50, y), f"TEST INVOICE 12348    row {y} 100.00", fill="black")
    out = io.BytesIO()
    img.save(out, format="PNG", compress_level=0)
    return out.getvalue()


def test_compression_preserves_resolution_and_pixels():
    raw = sample_png()
    result, mime, ext = compressed_evidence("fake.png", raw)
    assert mime == "image/png" and ext == "png" and len(result) < len(raw) / 10
    with Image.open(io.BytesIO(raw)) as original, Image.open(io.BytesIO(result)) as actual:
        assert actual.size == original.size and actual.tobytes() == original.tobytes()


def test_pdf_unmodified_and_invalid_file_rejected():
    raw = b"%PDF-1.7\nTEST ONLY"
    assert compressed_evidence("fake.pdf", raw) == (raw, "application/pdf", "pdf")
    with pytest.raises(ArchiveError):
        compressed_evidence("fake.jpg", b"invalid")


def test_upload_deduplicated_and_excel_reference_survives_correction(monkeypatch):
    config = ArchiveConfig("https://example.supabase.co", "public", "writer@example.test", "secret")
    client = ArchiveClient(config)
    objects, files, docs = {}, {}, {}
    def request(method, path, **kwargs):
        if path.startswith("/storage/") and method == "POST":
            key = path.split("/")[-1]
            objects.setdefault(key, kwargs["data"])
        elif "killbill_invoice_files" in path:
            entry = kwargs["json_data"]
            files[(entry["original_sha256"], entry["object_key"])] = entry
        elif "killbill_invoice_documents" in path:
            docs.update({row["document_id"]:row for row in kwargs["json_data"]})
        else:
            raise AssertionError((method, path))
        return b""
    monkeypatch.setattr(client,"_request",request)
    raw = sample_png()
    saved = client.archive_file("sample.png", raw)
    client.archive_file("second-name.png", raw)
    assert len(objects) == len(files) == 1
    assert saved["original_sha256"] == sha(raw)
    record = {"Date":"30-Dec-26","Invoice No.":"12345","Vehicle No.":"MH04AB1234","From":"Andheri","To":"Pune","Customer Name":"Synthetic","Freight Charge":1000}
    rows = client.register_rows(saved,[record,{**record,"Invoice No.":"67890"}])
    assert rows[0]["Document ID"] != rows[1]["Document ID"] and all(REFERENCE.fullmatch(row["Document ID"]) for row in rows)
    workbook=load_workbook(io.BytesIO(build_excel_workbook(pd.DataFrame(rows))))
    sheet=workbook.active
    columns={c.value:c.column for c in sheet[1]}
    sheet.cell(2,columns["Invoice No"],"12348")
    out=io.BytesIO(); workbook.save(out)
    corrected=load_workbook(io.BytesIO(out.getvalue())).active
    assert corrected.cell(2,columns["Invoice No"]).value == "12348"
    assert corrected.cell(2,columns["Document ID"]).value == rows[0]["Document ID"]
    assert docs[rows[0]["Document ID"]]["ocr_invoice_number"] == "12345"
    assert docs[rows[0]["Document ID"]]["object_key"] == saved["object_key"]


def test_config_rejects_broad_secret_key():
    with pytest.raises(ArchiveError):
        ArchiveConfig.from_settings({"INVOICE_ARCHIVE_URL":"https://example.supabase.co","INVOICE_ARCHIVE_PUBLISHABLE_KEY":"sb_secret_test","INVOICE_ARCHIVE_EMAIL":"writer@example.test","INVOICE_ARCHIVE_PASSWORD":"secret"})


def test_scanning_never_archives_until_explicit_export(monkeypatch):
    import app
    class Upload:
        name = "test.png"
        def getvalue(self): return sample_png()
    class FakeArchive:
        def archive_file(self, name, data):
            events.append("archive")
            raise ArchiveError("not available")
    events = []
    monkeypatch.setattr(app, "configured_client", lambda: FakeArchive())
    monkeypatch.setattr(app, "analyze_bills", lambda _: events.append("scan") or [{"Invoice No.":"12348"}])
    monkeypatch.setattr(app, "enrich_invoice_records", lambda r:r)
    monkeypatch.setattr(app, "store_new_invoice_records", lambda r, db:(r,[]))
    monkeypatch.setattr(app, "store_processed_uploads", lambda *_:None)
    monkeypatch.setattr(app, "log_processed_invoice", lambda *_:None)
    state=app.create_processing_state([Upload()])
    app.process_invoice_window([Upload()],state)
    assert events == ["scan"] and state["statuses"]==["processed"]
    assert "archive_errors" not in state
    assert REFERENCE.fullmatch(state["records"][0]["Document ID"])
    assert state["draft_sources"][state["records"][0]["Document ID"]]["index"] == 0
