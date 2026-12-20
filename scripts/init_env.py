import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dest = root / ".env"
if not dest.exists():
    template = (root / ".env.example").read_text()
    for name in ("JWT_SECRET", "POSTGRES_PASSWORD"):
        template = template.replace(name + "=\n", name + "=" + secrets.token_hex(36) + "\n")
    with dest.open("x") as f:
        f.write(template)
    dest.chmod(0o600)
    print("Private configuration created")
else:
    print("Keeping existing .env")
