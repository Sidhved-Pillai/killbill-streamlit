"""Export-time archival and authenticated, paginated session history."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
import json
import re
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import streamlit as st
from invoice_archive import ArchiveError, REFERENCE, TABLE
from killbill_auth import is_authenticated
from excel_export import build_excel_workbook
from invoice_number_validation import require_valid_invoice_numbers

SESSIONS_TABLE = "killbill_export_sessions"
SESSION_ID = re.compile(r"^[0-9a-f]{64}$")


def _records(frame):
    # Serialize pandas' nulls and numeric scalars without storing NaN strings.
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def snapshot_id(batch_id, frame):
    return hashlib.sha256(json.dumps([batch_id, _records(frame)], sort_keys=True,
                         ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def export_batch(client, uploaded_files, state, frame):
    """Explicit export action only; never invoked by scanning/rendering.

    Archive only editor rows selected for export, grouped by original file index.
    An identical export retry is idempotent and retains the initial timestamp.
    """
    if not client:
        raise ArchiveError("Private archive is not configured.")
    if frame.empty or not state.get("batch_id"):
        raise ArchiveError("No current export batch.")
    rows = _records(frame)
    require_valid_invoice_numbers(rows)
    references = [row.get("Document ID") for row in rows]
    counts = Counter(ref for ref in references if isinstance(ref, str))
    sources = state.get("draft_sources", {})
    by_file = {}
    exported = []
    for row in rows:
        ref = row.get("Document ID")
        source = sources.get(ref) if isinstance(ref, str) and REFERENCE.fullmatch(ref) and counts[ref] == 1 else None
        if source and 0 <= source["index"] < len(uploaded_files):
            by_file.setdefault(source["index"], []).append((ref, source["record"]))
        else:
            ref = ""
        exported.append({"document_id": ref, "invoice_number": str(row.get("Invoice No.") or "")[:120],
                         "invoice_date": str(row.get("Date") or "")[:80],
                         "vehicle_number": str(row.get("Vehicle No.") or "")[:80]})
    # Prepare workbook before any network writes. Explicitly strip untrusted
    # and manual row IDs; OneShot treats them as Needs Attention.
    result = frame.copy()
    result["Document ID"] = [row["document_id"] for row in exported]
    workbook = build_excel_workbook(result)
    session_id = snapshot_id(state["batch_id"], frame)
    existing = get_session(client, session_id)
    if existing:
        if existing["invoices"] != exported:
            raise ArchiveError("Export session does not match.")
        # Check all intended references still resolve before returning the file.
        refs = [x["document_id"] for x in exported if x["document_id"]]
        if set(client.resolve(refs)) != set(refs):
            raise ArchiveError("Previously archived invoice is unavailable.")
        return workbook, existing

    def persist(item):
        index, entries = item
        upload = uploaded_files[index]
        archived = client.archive_file(upload.name, upload.getvalue())
        docs = []
        for ref, original in entries:
            docs.append({**archived, "document_id": ref,
                         "vehicle_number": str(original.get("Vehicle No.") or "")[:80],
                         "invoice_date": str(original.get("Date") or "")[:80],
                         "ocr_invoice_number": str(original.get("Invoice No.") or "")[:120]})
        client._request("POST", f"/rest/v1/{TABLE}?on_conflict=document_id",
                        json_data=docs, duplicate_ok=True)
        return docs

    if by_file:
        with ThreadPoolExecutor(max_workers=2) as executor:
            expected = [doc for group in executor.map(persist, by_file.items()) for doc in group]
        actual = client.resolve([doc["document_id"] for doc in expected])
        for doc in expected:
            saved = actual.get(doc["document_id"], {})
            if any(saved.get(key) != doc[key] for key in ("object_key", "original_sha256",
                       "stored_sha256", "vehicle_number", "invoice_date", "ocr_invoice_number")):
                raise ArchiveError("Invoice reference could not be verified.")
    session = {"session_id": session_id, "invoice_count": len(exported), "invoices": exported}
    client._request("POST", f"/rest/v1/{SESSIONS_TABLE}?on_conflict=session_id",
                    json_data=session, duplicate_ok=True)
    confirmed = get_session(client, session_id)
    if not confirmed or confirmed["invoices"] != exported:
        raise ArchiveError("Export session could not be verified.")
    return workbook, confirmed


def _get_json(client, table, params):
    try:
        return json.loads(client._request("GET", f"/rest/v1/{table}?{urlencode(params)}"))
    except (ValueError, TypeError) as exc:
        raise ArchiveError("Archive response could not be read.") from None


def get_session(client, session_id):
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        return None
    rows = _get_json(client, SESSIONS_TABLE, {"session_id": "eq." + session_id, "limit": 1})
    return rows[0] if rows else None


def list_sessions(client, page=0, page_size=25):
    return _get_json(client, SESSIONS_TABLE, {"select": "session_id,exported_at,invoice_count",
           "order": "exported_at.desc,session_id.desc", "limit": page_size + 1, "offset": page * page_size})


def format_timestamp(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
            ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y · %I:%M %p IST")
    except (ValueError, TypeError, AttributeError):
        return "Exported time unavailable"


def change_history_page(page):
    st.session_state["history_page"] = max(0, page)
    for key in ("history_sessions", "history_selected", "history_documents", "history_preview"):
        st.session_state.pop(key, None)


def render_processed_batches(client_factory):
    if not is_authenticated():
        return
    with st.container(key="kb_history_heading"):
        heading, refresh = st.columns([5, 1], vertical_alignment="center")
        heading.subheader("Processed Bills")
        heading.caption("Only exported invoice batches appear here, newest first.")
        refresh_requested = refresh.button("Refresh", icon=":material/refresh:", key="refresh_history")
    try:
        client = client_factory()
        if not client:
            raise ArchiveError("Archive unavailable.")
        if refresh_requested or "history_sessions" not in st.session_state:
            st.session_state["history_sessions"] = list_sessions(client, st.session_state.get("history_page", 0))
        sessions = st.session_state["history_sessions"]
        if not sessions:
            st.info("No exported batches yet. Scan invoices and export a batch from Home.")
        for session in sessions[:25]:
            with st.container(border=True, key="kb_session_" + session["session_id"]):
                details, action = st.columns([4, 1])
                details.write(f"**{format_timestamp(session['exported_at'])}**")
                details.caption(f"{session['invoice_count']} invoice(s)")
                if action.button("View", key="view_session_" + session["session_id"]):
                    selected = get_session(client, session["session_id"])
                    if not selected:
                        raise ArchiveError("Session unavailable.")
                    st.session_state.pop("history_preview", None)
                    st.session_state["history_selected"] = selected
                    st.session_state["history_documents"] = client.resolve(
                        [x["document_id"] for x in selected["invoices"] if x["document_id"]])
        page = st.session_state.get("history_page", 0)
        has_next = len(sessions) > 25
        if page > 0 or has_next:
            with st.container(key="kb_history_pagination"):
                previous, indicator, following = st.columns([1, 1, 1], vertical_alignment="center")
                previous.button("Previous", disabled=page == 0, key="previous_history",
                                use_container_width=True, on_click=change_history_page, args=(page - 1,))
                indicator.markdown(f"Page {page + 1}")
                following.button("Next", disabled=not has_next, key="next_history",
                                 use_container_width=True, on_click=change_history_page, args=(page + 1,))
        selected = st.session_state.get("history_selected")
        if selected:
            st.divider()
            st.markdown(f"**Exported {format_timestamp(selected['exported_at'])}**")
            invoices = selected["invoices"]
            docs = st.session_state["history_documents"]
            table = [{"Invoice No.":x["invoice_number"], "Date":x["invoice_date"],
                      "Vehicle":x["vehicle_number"], "File":docs.get(x["document_id"], {}).get("filename", ""),
                      "Evidence": "Saved" if x["document_id"] in docs else "Not available"} for x in invoices]
            st.dataframe(table, hide_index=True, use_container_width=True)
            options = [i for i,x in enumerate(invoices) if x["document_id"] in docs]
            if options:
                chosen = st.selectbox("Select an invoice to view its original evidence", options,
                    index=None, format_func=lambda i: f"{i+1}. {invoices[i]['invoice_number']} · {table[i]['File']}",
                    key="history_invoice_" + selected["session_id"])
                if chosen is not None:
                    item = docs[invoices[chosen]["document_id"]]
                    preview = st.session_state.get("history_preview", {})
                    if preview.get("document_id") != item["document_id"]:
                        preview = {"document_id": item["document_id"], "data": client.download(item)}
                        st.session_state["history_preview"] = preview
                    data = preview["data"]
                    if item["mime_type"].startswith("image/"):
                        st.image(data, use_container_width=True)
                    st.download_button("Download saved invoice", data, file_name=item["filename"],
                                       mime=item["mime_type"], key="download_saved_" + item["document_id"],
                                       on_click="ignore")
    except (ArchiveError, ValueError, KeyError, TypeError, OSError):
        st.error("Processed Bills is temporarily unavailable. No invoice data was exposed. Try again.")
