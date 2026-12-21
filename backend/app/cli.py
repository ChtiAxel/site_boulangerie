import argparse
import sys

from app.auth.security import ensure_admin
from app.config import get_settings
from app.db import SessionLocal


def cmd_ensure_admin() -> int:
    settings = get_settings()
    with SessionLocal() as db:
        try:
            ensure_admin(db, settings.admin_email, settings.admin_password)
        except ValueError as exc:
            print(f"Erreur : {exc} (définir ADMIN_PASSWORD)", file=sys.stderr)
            return 1
    print(f"Compte administrateur prêt : {settings.admin_email}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ensure-admin", help="Crée ou met à jour le compte boulanger")
    args = parser.parse_args(argv)
    if args.command == "ensure-admin":
        return cmd_ensure_admin()
    return 2


if __name__ == "__main__":
    sys.exit(main())
