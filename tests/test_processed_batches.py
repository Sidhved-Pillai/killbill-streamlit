import io
import json
from urllib.parse import parse_qs, urlsplit
import pandas as pd
import pytest
from openpyxl import load_workbook
from invoice_archive import ArchiveError, ArchiveClient, ArchiveConfig
from processed_batches import export_batch, list_sessions, format_timestamp, SESSIONS_TABLE
from test_invoice_archive import sample_png

class Upload:
    def __init__(self, name):
        self.name = name
    def getvalue(self):
        return sample_png()

class FakeArchive:
    def __init__(self):
        self.client = ArchiveClient(ArchiveConfig("https://example.supabase.co","public","writer@example.test","private"))
        self.client._request = self.request
        self.objects = {}
        self.docs = {}
        self.sessions = {}
        self.archive_names = []
        self.fail = False
        original_archive = self.client.archive_file
        def archive(name, raw):
            self.archive_names.append(name)
            if self.fail:
                raise ArchiveError("simulated outage")
            return original_archive(name, raw)
        self.client.archive_file = archive

    def request(self, method, path, **kwargs):
        url = urlsplit(path)
        params = parse_qs(url.query)
        if path.startswith("/storage/") and method == "POST":
            self.objects.setdefault(url.path.rsplit("/", 1)[-1], kwargs["data"])
        elif "killbill_invoice_files" in path:
            pass
        elif "killbill_invoice_documents" in path:
            if method == "POST":
                for doc in kwargs["json_data"]:
                    self.docs.setdefault(doc["document_id"], doc)
            else:
                refs = params["document_id"][0][4:-1].split(",")
                return json.dumps([self.docs[ref] for ref in refs if ref in self.docs]).encode()
        elif SESSIONS_TABLE in path:
            if method == "POST":
                row = kwargs["json_data"]
                self.sessions.setdefault(row["session_id"], {**row,"exported_at":"2026-12-30T09:30:00Z"})
            elif "session_id" in params:
                sid = params["session_id"][0][3:]
                return json.dumps([self.sessions[sid]] if sid in self.sessions else []).encode()
            else:
                return json.dumps(list(self.sessions.values())).encode()
        else:
            raise AssertionError(path)
        return b""

def fixture():
    files = [Upload("one.png"),Upload("two.png"),Upload("three.png")]
    ids = ["KB-" + str(i)*32 for i in range(1,4)]
    rows = [{"Document ID":ref,"Invoice No.":str(i),"Date":"30-Dec-26","Vehicle No.":"TEST"} for i,ref in enumerate(ids)]
    state = {"batch_id":"a"*32,"draft_sources":{ref:{"index":i,"record":rows[i].copy()} for i,ref in enumerate(ids)}}
    return files,rows,state

def test_only_selected_exported_rows_are_saved_and_redownload_is_idempotent():
    files, rows, state = fixture()
    fake = FakeArchive()
    assert not fake.objects and not fake.sessions
    frame = pd.DataFrame([{**rows[0],"Invoice No.":"corrected"},rows[2]])
    workbook, session = export_batch(fake.client, files, state, frame)
    assert set(fake.archive_names) == {"one.png","three.png"}
    assert session["invoice_count"] == 2
    assert len(fake.sessions)==1 and len(fake.docs)==2
    assert len(fake.objects)==1 # identical compressed content deduplicated
    ws = load_workbook(io.BytesIO(workbook)).active
    cols = {c.value:c.column for c in ws[1]}
    assert ws.cell(2,cols["Invoice No"]).value=="corrected"
    assert ws.cell(2,cols["Document ID"]).value==rows[0]["Document ID"]
    assert fake.docs[rows[0]["Document ID"]]["ocr_invoice_number"]=="0"
    assert export_batch(fake.client, files, state, frame)[1] == session
    assert len(fake.archive_names)==2 and len(fake.sessions)==1
    assert format_timestamp(session["exported_at"]).endswith("03:00 PM IST")

def test_missing_manual_and_duplicated_ids_do_not_archive_wrong_file():
    files,rows,state=fixture()
    fake=FakeArchive()
    workbook, session=export_batch(fake.client,files,state,pd.DataFrame([rows[0], rows[0], {"Invoice No.":"manual"},rows[2]]))
    assert fake.archive_names==["three.png"]
    assert session["invoice_count"]==4
    assert [x["document_id"] for x in session["invoices"]]==["","","",rows[2]["Document ID"]]
    assert list_sessions(fake.client)[0]["session_id"]==session["session_id"]

def test_failed_archive_does_not_publish_history_or_return_workbook():
    files,rows,state=fixture()
    fake=FakeArchive()
    fake.fail=True
    with pytest.raises(ArchiveError):
        export_batch(fake.client,files,state,pd.DataFrame(rows))
    assert not fake.sessions
    fake.fail=False
    assert export_batch(fake.client,files,state,pd.DataFrame(rows))[1]["invoice_count"]==3

def test_history_does_not_query_before_member_login():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_string("""
from processed_batches import render_processed_batches
def forbidden():
    raise AssertionError("History queried before authentication")
render_processed_batches(forbidden)
""").run()
    assert not app.exception
    assert not app.dataframe
    assert not app.button


def test_authenticated_history_list_and_view_without_second_code():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_string("""
from processed_batches import render_processed_batches
from killbill_auth import AUTH_MEMBER, AUTH_UNTIL
import streamlit as st
import time
import json
st.session_state[AUTH_MEMBER] = "Vijay"
st.session_state[AUTH_UNTIL] = time.monotonic() + 3600
session = {"session_id":"a"*64,"exported_at":"2026-12-30T09:30:00Z","invoice_count":20,
"invoices":[{"document_id":"","invoice_number":str(i),"invoice_date":"30-Dec-26","vehicle_number":"TEST"} for i in range(20)]}
class Client:
    def _request(self, method, path):
        return json.dumps([session]).encode()
    def resolve(self, refs):
        return {}
render_processed_batches(lambda: Client())
""").run()
    assert not app.exception
    assert not app.text_input
    assert any("20 invoice(s)" in x.value for x in app.caption)
    app.button(key="view_session_"+"a"*64).click().run()
    assert not app.exception
    assert len(app.dataframe[0].value)==20


def test_pagination_hidden_when_one_page_and_aligned_for_multiple_pages():
    from streamlit.testing.v1 import AppTest
    header = """
from processed_batches import render_processed_batches
from killbill_auth import AUTH_MEMBER, AUTH_UNTIL
import streamlit as st
import time
import json
from urllib.parse import urlsplit, parse_qs
st.session_state[AUTH_MEMBER] = "Sid"
st.session_state[AUTH_UNTIL] = time.monotonic() + 3600
"""
    fake = """
class Client:
    def _request(self, method, path):
        params=parse_qs(urlsplit(path).query)
        offset=int(params.get("offset",["0"])[0])
        limit=int(params.get("limit",["26"])[0])
        return json.dumps([{"session_id":f"{i:064x}","exported_at":"2026-12-30T09:30:00Z","invoice_count":1}
             for i in range(total)][offset:offset+limit]).encode()
    def resolve(self, refs):
        return {}
render_processed_batches(lambda: Client())
"""
    for count in (0,20):
        app=AppTest.from_string(header+f"total={count}\n"+fake).run()
        assert not app.exception
        assert not any(b.label in ("Previous","Next") for b in app.button)
    app=AppTest.from_string(header+"total=26\n"+fake,default_timeout=20).run()
    assert not app.exception
    assert app.button(key="previous_history").disabled
    assert not app.button(key="next_history").disabled
    app.button(key="next_history").click().run()
    assert not app.exception
    assert not app.button(key="previous_history").disabled
    assert app.button(key="next_history").disabled
    assert any("Page 2" in x.value for x in app.markdown)
    app.button(key="previous_history").click().run()
    assert not app.exception
    assert any("Page 1" in x.value for x in app.markdown)
