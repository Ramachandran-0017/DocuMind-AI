"""Private, owner-scoped Supabase objects or the local deployment's volume."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from ..config import cfg, files


def request(method, doc, data=None):
    url = f"{cfg.supabase_url}/storage/v1/object/documind/{doc.user_id}/{doc.id}"
    headers = {"apikey": cfg.supabase_secret_key, "Content-Type": "application/octet-stream"}
    if cfg.supabase_secret_key.startswith("ey"):
        headers["Authorization"] = "Bearer " + cfg.supabase_secret_key
    response = httpx.request(method, url, headers=headers, content=data, timeout=35)
    if method == "DELETE" and response.status_code == 404:
        return
    return response.raise_for_status().content


def put(doc, data):
    if cfg.supabase_url:
        request("POST", doc, data)
    else:
        with (files / doc.id).open("xb") as f:
            f.write(data)


def discard(doc):
    if cfg.supabase_url:
        request("DELETE", doc)
    else:
        (files / doc.id).unlink(missing_ok=True)


@contextmanager
def local_copy(doc):
    if not cfg.supabase_url:
        yield files / doc.id
        return
    with TemporaryDirectory() as folder:
        local = Path(folder) / "upload"
        local.write_bytes(request("GET", doc))
        yield local
