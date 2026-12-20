import sys

from sqlalchemy import select


def promote(email):
    from app.api.auth import revoke
    from app.db import Audit, Session, User

    with Session() as s:
        user = s.scalar(select(User).where(User.email == email.lower()))
        if not user:
            raise SystemExit("Register this account first")
        user.admin = True
        revoke(s, user)
        s.add(Audit(user_id=user.id, action="Administrator granted by local operator"))
        s.commit()
    print("Administrator enabled. Sign in again.")


if __name__ == "__main__":
    sys.path.insert(0, "backend")
    if len(sys.argv) != 2:
        raise SystemExit("Supply a registered email")
    promote(sys.argv[1])
