import argparse
import sys

from app.auth.security import ensure_admin
from app.config import get_settings
from app.db import SessionLocal
from app.seed.run import reset_demo, seed_if_empty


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


def cmd_seed() -> int:
    with SessionLocal() as db:
        if seed_if_empty(db):
            print("Données de démonstration créées")
        else:
            print("Le catalogue contient déjà des produits : rien à faire")
    return 0


def cmd_reset_demo() -> int:
    with SessionLocal() as db:
        reset_demo(db)
    print("Données de démonstration réinitialisées")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ensure-admin", help="Crée ou met à jour le compte boulanger")
    sub.add_parser("seed", help="Crée les données de démonstration si le catalogue est vide")
    sub.add_parser(
        "reset-demo", help="Remplace catalogue, horaires et photos par les données de démonstration"
    )
    args = parser.parse_args(argv)
    if args.command == "ensure-admin":
        return cmd_ensure_admin()
    if args.command == "seed":
        return cmd_seed()
    if args.command == "reset-demo":
        return cmd_reset_demo()
    return 2


if __name__ == "__main__":
    sys.exit(main())
