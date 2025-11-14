#!/usr/bin/env python3
"""Database setup script for SolMaior backend."""

from solmaior_backend import create_app
from solmaior_backend.extensions import db
from solmaior_backend.db.models.core import School, User
from solmaior_backend.services.auth import AuthService

def setup_database():
    """Initialize database with default data."""
    app = create_app()

    print(f"Database URL: {app.config['SQLALCHEMY_DATABASE_URI']}")

    with app.app_context():
        print("🔄 Creating database tables...")
        db.create_all()

        print("🏫 Creating default school...")
        existing_school = db.session.query(School).filter_by(tenant_code='solmaior').first()
        if existing_school:
            print("ℹ️  School 'solmaior' already exists, skipping creation.")
            school = existing_school
        else:
            school = School(
                name='Escola Sol Maior',
                tenant_code='solmaior',
                contact_email='contato@solmaior.com',
                city='Porto Velho',
                state='RO'
            )
            db.session.add(school)
            db.session.commit()

        print("👤 Creating admin user...")
        existing_admin = db.session.query(User).filter_by(email='admin@solmaior.com').first()
        if existing_admin:
            print("ℹ️  Admin user 'admin@solmaior.com' already exists, skipping creation.")
        else:
            auth_service = AuthService(db.session)
            admin_user = User(
                school_id=school.id,
                name='Administrador',
                email='admin@solmaior.com',
                role='admin'
            )
            admin_user.password_hash = auth_service._hash_password('admin123')
            db.session.add(admin_user)
            db.session.commit()

        print("✅ Database setup completed!")
        print("📧 Admin email: admin@solmaior.com")
        print("🔑 Admin password: admin123")
        print("🏫 School: Escola Sol Maior")

if __name__ == "__main__":
    setup_database()