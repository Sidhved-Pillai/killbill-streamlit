import json

import pandas as pd
import pytest

import app
from invoice_number_validation import (
    invoice_number_issue,
    invoice_number_issues,
    require_valid_invoice_numbers,
)
from processed_batches import export_batch
from test_processed_batches import FakeArchive, fixture


@pytest.mark.parametrize("number", [
    "TON123456789",      # 12 total characters
    "MUM123456789012",   # 15 total characters
    "ton123456789",      # recognize lowercase prefixes too
    "DEL42",
    "999",
    None,
    123,
    float("nan"),
])
def test_all_valid_series_and_other_numbers_are_unchanged(number):
    assert invoice_number_issue(number) is None
    require_valid_invoice_numbers([{"Invoice No.": number}])


@pytest.mark.parametrize("number,series,length", [
    ("TON12345678", "TON", 12),
    ("TON1234567890", "TON", 12),
    ("MUM12345678901", "MUM", 15),
    ("MUM1234567890123", "MUM", 15),
    ("TON12345 789", "TON", 12),
    (" MUM12345678901", "MUM", 15),
    ("mum", "MUM", 15),
])
def test_recognized_series_mismatch_is_flagged_without_changing_value(number, series, length):
    records = [{"Invoice No.": "OTHER"}, {"Invoice No.": number}]
    issues = invoice_number_issues(records)
    assert len(issues) == 1
    assert issues[0]["Row"] == 2
    assert issues[0]["Invoice No."] == number
    assert f"{series} requires exactly {length}" in issues[0]["Issue"]
    assert records[1]["Invoice No."] == number
    with pytest.raises(ValueError, match="need correction"):
        require_valid_invoice_numbers(records)


def test_ocr_instruction_uses_total_lengths_and_preserves_uncertain_reading():
    assert "TON-series invoice numbers are exactly 12 total characters" in app.SYSTEM_INSTRUCTION
    assert "MUM-series invoice numbers are exactly 15 total characters" in app.SYSTEM_INSTRUCTION
    assert "guess or invent missing characters" in app.SYSTEM_INSTRUCTION
    raw = [{"Invoice No.": "TON123", "items": []}, {"Invoice No.": "MUM123456789012", "items": []}]
    parsed = app.parse_gemini_response(json.dumps(raw))
    assert [record["Invoice No."] for record in parsed] == ["TON123", "MUM123456789012"]
    assert invoice_number_issues(parsed)[0]["Invoice No."] == "TON123"


def test_export_rejects_bad_lengths_before_any_archive_write_and_retains_document_id_on_correction():
    files, rows, state = fixture()
    fake = FakeArchive()
    ref = rows[0]["Document ID"]
    state["draft_sources"][ref]["record"]["Invoice No."] = "TON123"
    bad = pd.DataFrame([{**rows[0], "Invoice No.": "TON123"}])
    with pytest.raises(ValueError, match="need correction"):
        export_batch(fake.client, files, state, bad)
    assert not fake.archive_names
    assert not fake.docs
    assert not fake.sessions

    corrected = bad.copy()
    corrected.loc[0, "Invoice No."] = "TON123456789"
    _, session = export_batch(fake.client, files, state, corrected)
    assert session["invoices"][0]["document_id"] == ref
    assert session["invoices"][0]["invoice_number"] == "TON123456789"
    assert fake.docs[ref]["ocr_invoice_number"] == "TON123"


def test_streamlit_review_displays_invalid_value_and_blocks_export_until_corrected(monkeypatch):
    monkeypatch.setenv("KILLBILL_MAINTENANCE_MODE", "0")
    from streamlit.testing.v1 import AppTest
    # Seed synthetic completed scan state. Use the actual app entrypoint and
    # its review/export UI, but do not call either Gemini or the real archive.
    shim = '''
import runpy
import time
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app as existing
from killbill_auth import AUTH_MEMBER, AUTH_UNTIL

class Upload:
    name = "test.pdf"
    def getvalue(self):
        return b"synthetic"

class FakeArchive:
    def _request(self, *args, **kwargs):
        return b"[]"

files = [Upload()]
st.session_state[AUTH_MEMBER] = "Vijay"
st.session_state[AUTH_UNTIL] = time.monotonic() + 3600
if existing.PROCESSING_STATE_KEY not in st.session_state:
    state = existing.create_processing_state(files)
    row = {"Invoice No.": "TON123", "Date": "30-Dec-26", "Vehicle No.": "TEST",
           "Freight Charge": 100, "Document ID": "KB-" + "a"*32}
    state.update(status="complete", statuses=["processed"], records=[row],
                 duplicate_decision="none", results_published=True)
    st.session_state[existing.PROCESSING_STATE_KEY] = state
    st.session_state["bill_data"] = pd.DataFrame([row], columns=existing.RESULT_COLUMNS)
    st.session_state["show_processing_results"] = True
with patch("streamlit.file_uploader", return_value=files), patch("invoice_archive.configured_client", return_value=FakeArchive()):
    runpy.run_path("app.py", run_name="__main__")
'''
    ui = AppTest.from_string(shim, default_timeout=20).run()
    assert not ui.exception
    assert any("need correction before export" in e.value for e in ui.error)
    assert ui.button(key="archive_export_batch").disabled
    assert any("TON123" in df.value.to_string() for df in ui.dataframe)
    corrected = ui.session_state["bill_data"].copy()
    corrected.loc[0, "Invoice No."] = "TON123456789"
    ui.session_state["bill_data"] = corrected
    ui.run()
    assert not ui.exception
    assert not any("need correction before export" in e.value for e in ui.error)
    assert not ui.button(key="archive_export_batch").disabled
