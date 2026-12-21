"""Vercel entry point. No user data is kept on the function filesystem."""

import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
# Vercel Marketplace supplies the pooler URL and private Storage credential.
if not os.getenv("DATABASE_URL") and os.getenv("POSTGRES_URL"):
    from sqlalchemy.engine import make_url

    db = make_url(os.environ["POSTGRES_URL"])
    db = db.set(drivername="postgresql+psycopg").difference_update_query(
        ["pgbouncer", "connection_limit", "pool_timeout", "supa"]
    )
    os.environ["DATABASE_URL"] = db.render_as_string(hide_password=False)
if not os.getenv("SUPABASE_SECRET_KEY") and os.getenv("SUPABASE_SERVICE_ROLE_KEY"):
    os.environ["SUPABASE_SECRET_KEY"] = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
for name in ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_SECRET_KEY", "JWT_SECRET"):
    if not os.environ.get(name):
        raise RuntimeError(f"Missing server configuration: {name}")

os.environ.update(
    DATA_DIR="/tmp/documind",
    EMBEDDING_MODEL="compact",
    SECURE_COOKIE="true",
    MODEL_DIR=str(root / "ml/models"),
    TESSDATA_PREFIX=str(root / "deploy"),
    OPENBLAS_NUM_THREADS="1",
    MAX_BYTES="4000000",
    MAX_PAGES="15",
)
os.environ.setdefault(
    "ORIGIN", "https://" + os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", "localhost")
)

from app.main import app as app  # noqa: E402
