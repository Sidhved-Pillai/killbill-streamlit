"""Private, content-addressed invoice archive. All credentials are server-only.

Archive identities are independent of OCR invoice numbers. Supabase RLS must
limit the writer/reader service identities to this archive (see deployment doc).
"""
from dataclasses import dataclass, field
from functools import lru_cache
from threading import RLock
import base64
import hashlib
import io
import json
import os
import re
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from uuid import uuid4

from PIL import Image

BUCKET = 'killbill-invoices'
TABLE = 'killbill_invoice_documents'
FILES_TABLE = 'killbill_invoice_files'
REFERENCE = re.compile(r'^KB-[0-9a-f]{32}$')
OBJECT_KEY = re.compile(r'^[0-9a-f]{64}\.(?:jpg|png|pdf)$')
MAX_BYTES = 200 * 1024**2
MIME = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'pdf': 'application/pdf'}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ArchiveError(RuntimeError):
    """Never include secrets, paths, response bodies or document data in errors."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compressed_evidence(filename, data):
    """Keep resolution, orientations and PDFs; use smaller encodings only.

    JPEG quality 94 keeps full-resolution evidence; PNG is lossless. If
    conversion is unsafe (animation, orientation/transparency, decoding), keep
    the original. Never transform the bytes sent to the OCR provider.
    """
    extension = str(filename).rsplit('.', 1)[-1].lower()
    if extension not in MIME or not data or len(data) > MAX_BYTES:
        raise ArchiveError('Unsupported or oversized invoice evidence.')
    mime = MIME[extension]
    if extension == 'pdf':
        if not data.startswith(b'%PDF-'):
            raise ArchiveError('Invalid PDF evidence.')
        return data, mime, 'pdf'
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.format != ('PNG' if extension == 'png' else 'JPEG'):
                raise ArchiveError('Invoice image type does not match its extension.')
            if getattr(image, 'n_frames', 1) != 1 or image.getexif().get(274, 1) != 1:
                return data, mime, 'png' if extension == 'png' else 'jpg'
            if image.width * image.height > 40_000_000:
                return data, mime, 'png' if extension == 'png' else 'jpg'
            output = io.BytesIO()
            if extension == 'png':
                image.save(output, format='PNG', optimize=True, icc_profile=image.info.get('icc_profile'))
            elif image.mode in ('RGB', 'L'):
                image.save(output, format='JPEG', quality=94, subsampling=0, optimize=True,
                           icc_profile=image.info.get('icc_profile'), exif=image.info.get('exif', b''))
            else:
                return data, mime, 'jpg'
            candidate = output.getvalue()
            if candidate and len(candidate) < len(data) * .9:
                data = candidate
    except ArchiveError:
        raise
    except Exception as exc:
        raise ArchiveError('Invoice image could not be safely decoded.') from None
    return data, mime, 'png' if extension == 'png' else 'jpg'


@dataclass(frozen=True)
class ArchiveConfig:
    url: str
    key: str = field(repr=False)
    email: str = field(repr=False)
    password: str = field(repr=False)

    @classmethod
    def from_settings(cls, settings=None):
        def get(name):
            return os.environ.get(name) or (settings.get(name) if settings is not None else None)
        vals = [get('INVOICE_ARCHIVE_' + key) for key in ('URL', 'PUBLISHABLE_KEY', 'EMAIL', 'PASSWORD')]
        if not any(vals):
            return None
        if not all(vals):
            raise ArchiveError('Invoice archive configuration is incomplete.')
        parsed = urlsplit(vals[0])
        if parsed.scheme != 'https' or not parsed.hostname or not parsed.hostname.endswith('.supabase.co') or parsed.path not in ('', '/') or parsed.query or parsed.fragment or parsed.username or parsed.port:
            raise ArchiveError('Invalid private archive configuration.')
        legacy_role = None
        try:
            raw = str(vals[1]).split('.')[1]
            legacy_role = json.loads(base64.urlsafe_b64decode(raw + '=' * (-len(raw) % 4))).get('role')
        except Exception:
            pass
        if str(vals[1]).startswith('sb_secret_') or legacy_role not in (None, 'anon'):
            raise ArchiveError('Use a publishable key and scoped archive identity, not a secret key.')
        return cls(str(vals[0]).rstrip('/'), *map(str, vals[1:]))


class ArchiveClient:
    def __init__(self, config):
        self.config = config
        self.token = None
        self._token_lock = RLock()
        self._expires_at = 0

    def _request(self, method, path, *, data=None, json_data=None, mime=None, auth=True, duplicate_ok=False):
        headers = {'apikey': self.config.key, 'Accept': 'application/json'}
        if auth:
            with self._token_lock:
                if self.token is None or time.monotonic() >= self._expires_at:
                    response = self._request('POST', '/auth/v1/token?grant_type=password',
                        json_data={'email': self.config.email, 'password': self.config.password}, auth=False)
                    try:
                        result = json.loads(response)
                        self.token = result['access_token']
                        self._expires_at = time.monotonic() + max(1, int(result.get('expires_in', 3600)) - 60)
                    except (ValueError, KeyError, TypeError):
                        raise ArchiveError('Archive authentication failed.') from None
                headers['Authorization'] = 'Bearer ' + self.token
        if json_data is not None:
            data = json.dumps(json_data).encode(); mime = 'application/json'
        if mime:
            headers['Content-Type'] = mime
        if path.startswith('/storage/v1/object/') and method == 'POST':
            headers['x-upsert'] = 'false'
        if path.startswith('/rest/v1/') and method == 'POST':
            headers['Prefer'] = 'return=minimal' + (',resolution=ignore-duplicates' if duplicate_ok else '')
        try:
            request = Request(self.config.url + path, data=data, headers=headers, method=method)
            with build_opener(NoRedirect()).open(request, timeout=45 if data and len(data) > 1_000_000 else 15) as response:
                return response.read(MAX_BYTES + 1)
        except HTTPError as exc:
            # Immutable content-addressed object: a duplicate is safe only when
            # the service explicitly identifies it as already present.
            if duplicate_ok and path.startswith("/storage/v1/object/"):
                try:
                    body = json.loads(exc.read(4096))
                except Exception:
                    body = {}
                if exc.code == 409 or (exc.code == 400 and str(body.get('error', '')).casefold() in ('duplicate', 'resource already exists')):
                    return b''
            raise ArchiveError(f'Archive request failed ({exc.code}).') from None
        except Exception:
            raise ArchiveError('Private archive temporarily unavailable.') from None

    def archive_file(self, filename, raw):
        payload, mime, suffix = compressed_evidence(filename, raw)
        digest = sha(payload)
        key = f'{digest}.{suffix}'
        self._request('POST', f'/storage/v1/object/{BUCKET}/{key}', data=payload, mime=mime, duplicate_ok=True)
        archived = {'object_key': key, 'original_sha256': sha(raw), 'stored_sha256': digest,
                    'filename': str(filename).replace('\\', '/').rsplit('/', 1)[-1][:255], 'mime_type': mime,
                    'size_bytes': len(payload), 'original_size_bytes': len(raw)}
        # Register even if OCR subsequently fails. The immutable object alone
        # would otherwise be impossible to locate by its original upload.
        self._request('POST', f'/rest/v1/{FILES_TABLE}?on_conflict=original_sha256,object_key',
                      json_data=archived, duplicate_ok=True)
        return archived

    def register_rows(self, archived, records):
        rows = []
        for record in records:
            reference = 'KB-' + uuid4().hex
            rows.append({**archived, 'document_id': reference,
                         'vehicle_number': str(record.get('Vehicle No.') or '')[:80],
                         'invoice_date': str(record.get('Date') or '')[:80],
                         'ocr_invoice_number': str(record.get('Invoice No.') or '')[:120]})
        if rows:
            self._request('POST', f'/rest/v1/{TABLE}', json_data=rows)
        return [{**record, 'Document ID': row['document_id']} for record, row in zip(records, rows)]

    def resolve(self, references):
        valid = sorted({ref for ref in references if isinstance(ref, str) and REFERENCE.fullmatch(ref)})
        result = {}
        for start in range(0, len(valid), 50):
            subset = valid[start:start+50]
            params = urlencode({'document_id': 'in.(' + ','.join(subset) + ')', 'select': '*', 'limit': '50'})
            rows = json.loads(self._request('GET', f'/rest/v1/{TABLE}?{params}'))
            result.update({row['document_id']:row for row in rows if row['document_id'] in subset})
        return result

    def download(self, row):
        key = row.get('object_key', '')
        if not OBJECT_KEY.fullmatch(key) or key.split('.')[0] != row.get('stored_sha256'):
            raise ArchiveError('Invalid invoice archive metadata.')
        data = self._request('GET', f'/storage/v1/object/authenticated/{BUCKET}/{key}')
        if len(data) != row.get('size_bytes') or sha(data) != row.get('stored_sha256'):
            raise ArchiveError('Invoice evidence integrity check failed.')
        return data

@lru_cache(maxsize=2)
def _client(config):
    return ArchiveClient(config)


def configured_client():
    # Streamlit root secrets are server environment variables. Also support
    # non-Streamlit test/development environments without importing Streamlit.
    config = ArchiveConfig.from_settings()
    return _client(config) if config else None
