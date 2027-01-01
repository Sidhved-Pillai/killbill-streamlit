from pathlib import Path
import hashlib
import pytest
from invoice_archive import ArchiveError
from killbill_auth import identify_member

def synthetic_verifiers():
    salts = ("a1"*16,"b2"*16)
    return [{"member": member, "salt_hex": salt,
             "digest_hex":hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), 600_000).hex()}
            for member,salt,code in zip(("Sid","Vijay"),salts,("111111","222222"))]

def test_only_two_members():
    rows = synthetic_verifiers()
    assert identify_member("111111", rows)=="Sid"
    assert identify_member("222222", rows)=="Vijay"
    assert identify_member("333333", rows) is None
    assert identify_member("not-a-code", rows) is None
    with pytest.raises(ArchiveError):
        identify_member("333333", [*rows, {"member":"Other"}])

def test_app_starts_with_only_login_and_no_customer_data(monkeypatch):
    monkeypatch.setenv("KILLBILL_MAINTENANCE_MODE", "0")
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=20).run()
    assert not app.exception
    assert not app.tabs
    assert not app.get("file_uploader")
    assert [b.label for b in app.button]==["Continue"]

def test_sign_in_logout_and_no_history_passphrase(tmp_path, monkeypatch):
    monkeypatch.setenv("KILLBILL_MAINTENANCE_MODE", "0")
    from streamlit.testing.v1 import AppTest
    shim = '''
import runpy
import killbill_auth
from unittest.mock import patch
import hashlib
rows=[{"member":m,"salt_hex":"aa"*16,"digest_hex":hashlib.pbkdf2_hmac("sha256",c.encode(),bytes.fromhex("aa"*16),600000).hex()} for m,c in [("Sid","111111"),("Vijay","222222")]]
class FakeArchive:
    def _request(self,*args,**kwargs):
        return b"[]"
with patch.object(killbill_auth,"fetch_verifiers",lambda:rows), patch.object(killbill_auth,"permit_attempt",lambda:True), patch("invoice_archive.configured_client",lambda:FakeArchive()):
    runpy.run_path("app.py",run_name="__main__")
'''
    app = AppTest.from_string(shim,default_timeout=20).run()
    assert not app.exception
    app.text_input[0].set_value("333333")
    app.button[0].click().run()
    assert not app.exception
    assert not app.tabs
    assert any("Incorrect" in x.value for x in app.error)
    app.text_input[0].set_value("222222")
    app.button[0].click().run()
    assert not app.exception
    assert [t.label for t in app.tabs]==["Home","Processed Bills"]
    assert any("Signed in as Vijay" in x.value for x in app.markdown)
    assert not any(x.label=="History access code" for x in app.text_input)
    app.button(key="killbill_logout").click().run()
    assert not app.exception
    assert not app.tabs
