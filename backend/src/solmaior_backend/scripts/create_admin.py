"""Utility script to bootstrap an admin user for SolMaior."""

from __future__ import annotations

import argparse
import sys
import uuid
from datetime import datetime
from pathlib import Path

import bcrypt

from solmaior_backend import create_app
from solmaior_backend.extensions import db
from solmaior_backend.db.models.core import School, User
from sqlalchemy.engine import make_url


def _hash_password(raw_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(raw_password.encode("utf-8"), salt).decode("utf-8")


def _slugify(value: str) -> str:
    normalized = value.strip().lower().replace(" ", "-")
    return "".join(ch for ch in normalized if ch.isalnum() or ch == "-")


def _ensure_sqlite_database(app) -> None:
    uri = app.config.get("SQLALCHEMY_DATABASE_URI")
    if not uri:
        return

    url = make_url(uri)
    if not url.drivername.startswith("sqlite"):
        return

    database = url.database
    if not database or database == ":memory:":
        return

    db_path = Path(database)
    candidates: list[Path] = []

    if db_path.is_absolute():
        candidates.append(db_path)
    else:
        candidates.extend(
            [
                (Path.cwd() / db_path).resolve(),
                (Path(app.root_path) / db_path).resolve(),
                (Path(app.instance_path) / db_path).resolve(),
            ]
        )

    for candidate in candidates:
        try:
            candidate.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            continue
        break


def _ensure_schema() -> None:
    db.create_all()


def create_admin(
    *,
    school_name: str,
    tenant_code: str,
    slug: str | None,
    admin_name: str,
    admin_email: str,
    admin_password: str,
    phone: str | None,
) -> None:
    app = create_app()

    with app.app_context():
        _ensure_sqlite_database(app)
        _ensure_schema()
        school = (
            db.session.query(School)
            .filter(School.tenant_code == tenant_code)
            .one_or_none()
        )

        if school is None:
            school = School(
                id=uuid.uuid4(),
                name=school_name,
                tenant_code=tenant_code,
                slug=slug or _slugify(tenant_code),
                contact_email=admin_email,
                contact_phone=phone,
            )
            db.session.add(school)
            app.logger.info("Created school %s (%s)", school.id, tenant_code)
        else:
            app.logger.info("Reusing existing school %s", school.id)

        existing_user = (
            db.session.query(User)
            .filter(User.email == admin_email)
            .one_or_none()
        )
        if existing_user:
            app.logger.warning("User with email %s already exists", admin_email)
            print("Admin já existe. Nada foi alterado.")
            return

        user = User(
            id=uuid.uuid4(),
            school_id=school.id,
            name=admin_name,
            email=admin_email,
            password_hash=_hash_password(admin_password),
            role="admin",
            is_active=True,
            email_verified=True,
            email_verified_at=datetime.utcnow(),
        )
        db.session.add(user)
        db.session.commit()

        print("==============================")
        print(" Admin bootstrap concluído")
        print("------------------------------")
        print(f"Escola:   {school.name} ({school.tenant_code})")
        print(f"Admin:    {user.name} <{user.email}>")
        print(f"Senha:    {admin_password}")
        print("==============================")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cria uma escola padrão e um usuário admin para acesso inicial."
    )
    parser.add_argument("--school-name", default="Escola Sol Maior", help="Nome da escola que será criada ou reutilizada")
    parser.add_argument("--tenant-code", default="solmaior", help="Código do tenant (único)")
    parser.add_argument("--slug", default=None, help="Slug opcional para a escola")
    parser.add_argument("--admin-name", default="Administrador", help="Nome do usuário admin")
    parser.add_argument("--admin-email", default="admin@solmaior.com", help="E-mail do usuário admin")
    parser.add_argument("--admin-password", default="admin123", help="Senha do usuário admin")
    parser.add_argument("--phone", default=None, help="Telefone de contato da escola (opcional)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv or sys.argv[1:])
    create_admin(
        school_name=args.school_name,
        tenant_code=args.tenant_code,
        slug=args.slug,
        admin_name=args.admin_name,
        admin_email=args.admin_email,
        admin_password=args.admin_password,
        phone=args.phone,
    )


if __name__ == "__main__":
    main()
