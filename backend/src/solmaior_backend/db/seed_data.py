"""Seed data script for roles and permissions following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, time, datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from solmaior_backend.api.schemas.schedule import (
    CalendarEventCreate,
    EventType,
    EventStatus,
)
from solmaior_backend.db.models.extended import CalendarEvent
from solmaior_backend.db.models.core import Role
from solmaior_backend.services.schedule import CalendarEventService


def create_roles_and_permissions(db: Session) -> None:
    """Create default roles and permissions as specified in the SPEC."""
    
    roles_data = [
        {
            "name": "admin",
            "description": "Proprietário da escola - acesso total",
            "scope": "school_level",
            "permissions": ["*"]
        },
        {
            "name": "secretary", 
            "description": "Secretário(a) - gestão administrativa",
            "scope": "school_level",
            "permissions": [
                "students.create",
                "students.read", 
                "students.update",
                "students.delete",
                "guardians.create",
                "guardians.read",
                "guardians.update", 
                "guardians.delete",
                "contracts.create",
                "contracts.view",
                "contracts.update",
                "renewals.send",
                "renewals.process", 
                "payments.view",
                "receipts.generate",
                "rooms.manage",
                "calendar.manage"
            ]
        },
        {
            "name": "teacher",
            "description": "Professor - gestão pedagógica", 
            "scope": "teacher_level",
            "permissions": [
                "students.read_assigned",
                "lessons.read_own",
                "lessons.update_own",
                "attendance.mark_own",
                "feedback.create",
                "feedback.read",
                "homework.create", 
                "homework.grade",
                "materials.upload",
                "materials.read",
                "availability.manage_own",
                "tickets.create",
                "reschedules.request"
            ]
        },
        {
            "name": "student",
            "description": "Aluno - acesso limitado",
            "scope": "student_level", 
            "permissions": [
                "profile.read_own",
                "profile.update_own",
                "lessons.read_own",
                "attendance.read_own",
                "feedback.read_own",
                "homework.view_own",
                "homework.submit",
                "materials.read_enrolled",
                "materials.purchase",
                "tickets.create_own",
                "renewals.confirm_own",
                "recitals.register"
            ]
        },
        {
            "name": "guardian",
            "description": "Responsável - acesso aos dados do aluno",
            "scope": "guardian_level",
            "permissions": [
                "student.read_child",
                "lessons.read_child", 
                "attendance.read_child",
                "feedback.read_child",
                "homework.read_child",
                "payments.view_child",
                "payments.pay",
                "contracts.sign",
                "renewals.confirm",
                "tickets.create_for_child"
            ]
        }
    ]
    
    for role_data in roles_data:
        # Check if role already exists
        existing_role = db.execute(
            text("SELECT id FROM roles WHERE name = :name"),
            {"name": role_data["name"]}
        ).fetchone()
        
        if not existing_role:
            # Create new role
            role = Role(
                id=uuid.uuid4(),
                name=role_data["name"],
                description=role_data["description"],
                scope=role_data["scope"],
                permissions=role_data["permissions"]
            )
            db.add(role)
            print(f"Created role: {role_data['name']}")
        else:
            print(f"Role already exists: {role_data['name']}")
    
    db.commit()
    print("Roles and permissions seeded successfully!")


def create_demo_school(db: Session) -> uuid.UUID:
    """Create a demo school for testing."""
    from solmaior_backend.db.models.core import School
    
    # Check if demo school already exists
    existing_school = db.execute(
        text("SELECT id FROM schools WHERE tenant_code = :tenant_code"),
        {"tenant_code": "demo"}
    ).fetchone()
    
    if existing_school:
        print("Demo school already exists")
        return existing_school[0]
    
    # Create demo school
    school = School(
        id=uuid.uuid4(),
        name="Escola de Música Demo",
        tenant_code="demo",
        slug="escola-musica-demo",
        address="Rua Demo, 123",
        city="São Paulo",
        state="SP",
        zip_code="01234-567",
        country="BRA",
        contact_email="demo@solmaior.com",
        contact_phone="+55 11 98765-4321",
        timezone="America/Sao_Paulo",
        currency="BRL",
        locale="pt_BR",
        plan="pro",
        max_students=100,
        is_active=True
    )
    
    db.add(school)
    db.commit()
    
    print(f"Created demo school: {school.name} (ID: {school.id})")
    return school.id


def create_demo_users(db: Session, school_id: uuid.UUID) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo users for testing."""
    from solmaior_backend.db.models.core import User, PasswordHistory
    
    demo_users = [
        {
            "email": "admin@demo.com",
            "name": "Administrador Demo",
            "role": "admin",
            "password": "Admin@123456"
        },
        {
            "email": "secretaria@demo.com", 
            "name": "Secretária Demo",
            "role": "secretary",
            "password": "Secret@123456"
        },
        {
            "email": "professor@demo.com",
            "name": "Professor Demo", 
            "role": "teacher",
            "password": "Professor@123456"
        },
        {
            "email": "aluno@demo.com",
            "name": "Aluno Demo",
            "role": "student", 
            "password": "Aluno@123456"
        },
        {
            "email": "responsavel@demo.com",
            "name": "Responsável Demo",
            "role": "guardian",
            "password": "Responsavel@123456"
        }
    ]
    
    def hash_password(password: str) -> str:
        """Hash password using bcrypt."""
        import bcrypt
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    created_users = {}
    for user_data in demo_users:
        # Check if user already exists
        existing_user = db.execute(
            text("SELECT id FROM users WHERE email = :email"),
            {"email": user_data["email"]}
        ).fetchone()

        if not existing_user:
            # Create new user
            user = User(
                id=uuid.uuid4(),
                school_id=school_id,
                name=user_data["name"],
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                role=user_data["role"],
                is_active=True,
                email_verified=True
            )

            db.add(user)
            db.flush()  # Get user ID

            # Add to password history
            password_history = PasswordHistory(
                id=uuid.uuid4(),
                user_id=user.id,
                password_hash=user.password_hash
            )
            db.add(password_history)

            created_users[user_data["role"]] = user
            print(f"Created demo user: {user_data['email']} ({user_data['role']})")
        else:
            # User exists, get the user object for return
            existing_user_obj = db.execute(
                text("SELECT * FROM users WHERE email = :email"),
                {"email": user_data["email"]}
            ).fetchone()

            if existing_user_obj:
                # Create a user object from the row
                user = User(
                    id=existing_user_obj[0],
                    school_id=existing_user_obj[1],
                    name=existing_user_obj[2],
                    email=existing_user_obj[3],
                    password_hash=existing_user_obj[4],
                    role=existing_user_obj[5],
                    is_active=existing_user_obj[6],
                    email_verified=existing_user_obj[7],
                    created_at=existing_user_obj[8],
                    updated_at=existing_user_obj[9]
                )
                created_users[user_data["role"]] = user

            print(f"Demo user already exists: {user_data['email']}")

    db.commit()
    return created_users


def create_demo_guardians(db: Session, school_id: uuid.UUID) -> dict:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo guardians."""
    from solmaior_backend.db.models.core import Guardian
    
    demo_guardians = [
        {
            "name": "Maria Silva",
            "relationship": "mother",
            "phone": "+55 11 98765-4321",
            "email": "maria.silva@example.com",
            "cpf": "123.456.789-01"
        },
        {
            "name": "João Silva",
            "relationship": "father", 
            "phone": "+55 11 98765-4322",
            "email": "joao.silva@example.com",
            "cpf": "123.456.789-02"
        }
    ]
    
    created_guardians = {}
    for i, guardian_data in enumerate(demo_guardians, 1):
        # Check if guardian already exists
        existing_guardian = db.execute(
            text("SELECT id FROM guardians WHERE cpf = :cpf AND school_id = :school_id"),
            {"cpf": guardian_data["cpf"], "school_id": str(school_id)}
        ).fetchone()
        
        if not existing_guardian:
            # Create new guardian
            guardian = Guardian(
                id=uuid.uuid4(),
                school_id=school_id,
                name=guardian_data["name"],
                relationship=guardian_data["relationship"],
                phone=guardian_data["phone"],
                email=guardian_data["email"],
                cpf=guardian_data["cpf"],
                authorized_pickup=True,
                emergency_contact=(i == 1)  # First guardian is emergency contact
            )
            
            db.add(guardian)
            created_guardians[f"guardian_{i}"] = guardian
            print(f"Created demo guardian: {guardian_data['name']}")
        else:
            print(f"Demo guardian already exists: {guardian_data['name']}")
    
    db.commit()
    return created_guardians


def create_demo_students(db: Session, school_id: uuid.UUID, guardians: dict, users: dict) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo students."""
    from solmaior_backend.db.models.core import Student, StudentGuardian
    
    demo_students = [
        {
            "name": "Ana Silva",
            "date_of_birth": date(2010, 5, 15),
            "email": "ana.silva@example.com",
            "phone": "+55 11 98765-4323",
            "cpf": "123.456.789-03",
            "guardian_keys": ["guardian_1", "guardian_2"]
        },
        {
            "name": "Carlos Silva",
            "date_of_birth": date(2012, 8, 20),
            "email": "carlos.silva@example.com",
            "phone": "+55 11 98765-4324", 
            "cpf": "123.456.789-04",
            "guardian_keys": ["guardian_1"]
        }
    ]
    
    for i, student_data in enumerate(demo_students, 1):
        # Check if student already exists by CPF
        existing_student = db.execute(
            text("SELECT id FROM students WHERE cpf = :cpf"),
            {"cpf": student_data["cpf"]}
        ).fetchone()

        if existing_student:
            print(f"Demo student already exists (by CPF): {student_data['name']}")
            continue

        # Check if student already exists by email (additional check)
        existing_student_by_email = db.execute(
            text("SELECT id FROM students WHERE email = :email AND school_id = :school_id"),
            {"email": student_data["email"], "school_id": str(school_id)}
        ).fetchone()

        if existing_student_by_email:
            print(f"Demo student already exists (by email): {student_data['name']}")
            continue

        print(f"Attempting to create student: {student_data['name']} with CPF: {student_data['cpf']}")

        try:
            # Create new student
            student = Student(
                id=uuid.uuid4(),
                school_id=school_id,
                user_id=str(users.get("student").id) if "student" in users else None,
                registration_number=f"2024{i:03d}",
                name=student_data["name"],
                date_of_birth=student_data["date_of_birth"],
                email=student_data["email"],
                phone=student_data["phone"],
                cpf=student_data["cpf"],
                status="active",
                enrollment_date=date.today()
            )

            db.add(student)
            db.flush()  # Get student ID

            # Link guardians
            for j, guardian_key in enumerate(student_data["guardian_keys"]):
                if guardian_key in guardians:
                    link = StudentGuardian(
                        id=uuid.uuid4(),
                        student_id=student.id,
                        guardian_id=guardians[guardian_key].id,
                        is_primary=(j == 0),  # First guardian is primary
                        is_financial_responsible=(j == 0),  # First guardian handles payments
                        can_authorize_medical=True
                    )
                    db.add(link)

            print(f"Created demo student: {student_data['name']}")
        except Exception as e:
            print(f"Error creating student {student_data['name']}: {e}")
            db.rollback()
            continue

    try:
        db.commit()
    except Exception as e:
        print(f"Error committing students: {e}")
        db.rollback()


def create_demo_lessons(db: Session, school_id: uuid.UUID, users: dict) -> dict:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo lessons."""
    from solmaior_backend.db.models.core import Lesson, Teacher, Student
    
    # Get teacher and student users
    teacher_user = users.get("teacher")
    student_user = users.get("student")
    
    if not teacher_user or not student_user:
        print("Missing teacher or student users, skipping lesson creation")
        return {}
    
    # Get teacher and student profiles
    teacher = db.execute(
        text("SELECT id FROM teachers WHERE user_id = :user_id AND school_id = :school_id"),
        {"user_id": str(teacher_user.id), "school_id": str(school_id)}
    ).fetchone()

    student = db.execute(
        text("SELECT id FROM students WHERE user_id = :user_id AND school_id = :school_id"),
        {"user_id": str(student_user.id), "school_id": str(school_id)}
    ).fetchone()
    
    if not teacher or not student:
        print("Missing teacher or student profiles, skipping lesson creation")
        return {}
    
    demo_lessons = [
        {
            "title": "Aula de Piano - Iniciante",
            "description": "Introdução ao piano básico e postura correta",
            "scheduled_date": date.today() + timedelta(days=1),
            "start_time": time(14, 0),
            "end_time": time(15, 0),
            "lesson_type": "regular",
            "status": "scheduled"
        },
        {
            "title": "Aula de Violão - Acordes Básicos",
            "description": "Prática de acordes maiores e menores",
            "scheduled_date": date.today() + timedelta(days=3),
            "start_time": time(16, 0),
            "end_time": time(17, 0),
            "lesson_type": "regular",
            "status": "scheduled"
        },
        {
            "title": "Aula de Teoria Musical",
            "description": "Notas musicais e cifras",
            "scheduled_date": date.today() - timedelta(days=7),
            "start_time": time(15, 0),
            "end_time": time(16, 0),
            "lesson_type": "regular",
            "status": "completed"
        }
    ]
    
    created_lessons = {}
    for i, lesson_data in enumerate(demo_lessons, 1):
        # Check if lesson already exists
        existing_lesson = db.execute(
            text("SELECT id FROM lessons WHERE title = :title AND school_id = :school_id"),
            {"title": lesson_data["title"], "school_id": str(school_id)}
        ).fetchone()
        
        if not existing_lesson:
            # Create new lesson
            lesson = Lesson(
                id=uuid.uuid4(),
                school_id=school_id,
                teacher_id=teacher.id,
                student_id=student.id,
                **lesson_data
            )
            
            db.add(lesson)
            created_lessons[f"lesson_{i}"] = lesson
            print(f"Created demo lesson: {lesson_data['title']}")
        else:
            print(f"Demo lesson already exists: {lesson_data['title']}")
    
    db.commit()
    return created_lessons


def create_demo_calendar_events(db: Session, school_id: uuid.UUID, users: dict) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo calendar events aligned with extended model."""
    from solmaior_backend.db.models.core import Teacher, Student

    admin_user = users.get("admin")
    if not admin_user:
        admin_record = db.execute(
            text("SELECT id FROM users WHERE email = :email AND school_id = :school_id"),
            {"email": "admin@demo.com", "school_id": str(school_id)},
        ).fetchone()
        admin_user_id = uuid.UUID(admin_record[0]) if admin_record else None
    else:
        admin_user_id = admin_user.id

    teacher_query = select(Teacher).where(Teacher.school_id == school_id).limit(1)
    teacher = db.execute(teacher_query).scalar_one_or_none()

    student_query = select(Student).where(Student.school_id == school_id).limit(1)
    student = db.execute(student_query).scalar_one_or_none()

    if not admin_user_id:
        print("No admin user available to create calendar events, skipping event creation")
        return

    service = CalendarEventService(db)

    now_utc = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    demo_events = [
        {
            "title": "Masterclass de Piano",
            "description": "Sessão especial com foco em técnica e interpretação.",
            "event_type": EventType.LESSON,
            "status": EventStatus.SCHEDULED,
            "start_time": (now_utc + timedelta(days=2)).replace(hour=18),
            "end_time": (now_utc + timedelta(days=2)).replace(hour=19),
            "location": "Sala Principal",
            "teacher_id": teacher.id if teacher else None,
            "student_id": student.id if student else None,
            "room_id": None,
            "course_id": None,
        },
        {
            "title": "Ensaio do Coral",
            "description": "Preparação para a apresentação de fim de semestre.",
            "event_type": EventType.EVENT,
            "status": EventStatus.SCHEDULED,
            "start_time": (now_utc + timedelta(days=3)).replace(hour=15),
            "end_time": (now_utc + timedelta(days=3)).replace(hour=17),
            "location": "Auditório",
            "teacher_id": teacher.id if teacher else None,
            "student_id": None,
            "room_id": None,
            "course_id": None,
        },
        {
            "title": "Aula de Revisão Particular",
            "description": "Revisão personalizada para avaliação trimestral.",
            "event_type": EventType.LESSON,
            "status": EventStatus.COMPLETED,
            "start_time": (now_utc - timedelta(days=5)).replace(hour=14),
            "end_time": (now_utc - timedelta(days=5)).replace(hour=15),
            "location": "Sala 2",
            "teacher_id": teacher.id if teacher else None,
            "student_id": student.id if student else None,
            "room_id": None,
            "course_id": None,
        },
    ]

    created_count = 0

    for event_data in demo_events:
        existing_event = db.execute(
            select(CalendarEvent).where(
                CalendarEvent.school_id == school_id,
                CalendarEvent.title == event_data["title"],
            )
        ).scalar_one_or_none()

        if existing_event:
            print(f"Demo calendar event already exists: {event_data['title']}")
            continue

        calendar_event = CalendarEventCreate(
            title=event_data["title"],
            description=event_data["description"],
            event_type=event_data["event_type"],
            status=event_data["status"],
            start_time=event_data["start_time"],
            end_time=event_data["end_time"],
            timezone="America/Sao_Paulo",
            location=event_data["location"],
            is_all_day=False,
            is_recurring=False,
            teacher_id=str(event_data["teacher_id"]) if event_data["teacher_id"] else None,
            student_id=str(event_data["student_id"]) if event_data["student_id"] else None,
            course_id=event_data["course_id"],
            room_id=event_data["room_id"],
        )

        service.create_event(calendar_event, school_id, admin_user_id)
        created_count += 1
        print(f"Created demo calendar event: {event_data['title']}")

    if created_count == 0:
        print("No new calendar events were created")


def create_demo_calendar_events_for_calendar(db: Session, school_id: uuid.UUID, users: dict) -> None:
    """Create additional demo calendar events specifically for calendar view."""
    from solmaior_backend.services.calendar import CalendarService

    admin_user = users.get("admin")
    teacher_user = users.get("teacher")

    if not admin_user:
        print("No admin user available to create calendar events")
        return

    service = CalendarService(db)

    now_utc = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    # Create events for the next 2 weeks
    demo_events = [
        {
            "title": "Reunião de Pais - 1ª Série",
            "description": "Reunião com os pais dos alunos da 1ª série para discutir o desempenho escolar.",
            "event_type": "meeting",
            "status": "scheduled",
            "start_time": (now_utc + timedelta(days=1)).replace(hour=19, minute=0),
            "end_time": (now_utc + timedelta(days=1)).replace(hour=20, minute=30),
            "location": "Auditório Principal",
            "color_hex": "#8b5cf6",
        },
        {
            "title": "Aula de Música - Coral Infantil",
            "description": "Aula prática de coral para alunos de 8-12 anos.",
            "event_type": "lesson",
            "status": "scheduled",
            "start_time": (now_utc + timedelta(days=2)).replace(hour=14, minute=0),
            "end_time": (now_utc + timedelta(days=2)).replace(hour=15, minute=30),
            "location": "Sala de Música 1",
            "color_hex": "#10b981",
            "teacher_id": teacher_user.id if teacher_user else None,
        },
        {
            "title": "Recital de Fim de Mês",
            "description": "Apresentação dos alunos com as músicas aprendidas no mês.",
            "event_type": "event",
            "status": "scheduled",
            "start_time": (now_utc + timedelta(days=5)).replace(hour=18, minute=0),
            "end_time": (now_utc + timedelta(days=5)).replace(hour=20, minute=0),
            "location": "Teatro Municipal",
            "color_hex": "#f59e0b",
        },
        {
            "title": "Workshop: Teoria Musical Básica",
            "description": "Workshop introdutório sobre teoria musical para pais interessados.",
            "event_type": "event",
            "status": "scheduled",
            "start_time": (now_utc + timedelta(days=7)).replace(hour=15, minute=0),
            "end_time": (now_utc + timedelta(days=7)).replace(hour=17, minute=0),
            "location": "Sala de Conferências",
            "color_hex": "#3b82f6",
        },
        {
            "title": "Aula Particular - Violão",
            "description": "Aula individual de violão para aluno avançado.",
            "event_type": "lesson",
            "status": "confirmed",
            "start_time": (now_utc + timedelta(days=3)).replace(hour=16, minute=0),
            "end_time": (now_utc + timedelta(days=3)).replace(hour=17, minute=0),
            "location": "Sala 3",
            "color_hex": "#ef4444",
            "teacher_id": teacher_user.id if teacher_user else None,
        },
        {
            "title": "Reunião Pedagógica",
            "description": "Reunião mensal da equipe pedagógica para planejamento.",
            "event_type": "meeting",
            "status": "scheduled",
            "start_time": (now_utc + timedelta(days=10)).replace(hour=8, minute=30),
            "end_time": (now_utc + timedelta(days=10)).replace(hour=10, minute=0),
            "location": "Sala de Reuniões",
            "color_hex": "#6b7280",
        },
        # Past events for demonstration
        {
            "title": "Concerto de Natal",
            "description": "Concerto especial de natal com participação de todos os alunos.",
            "event_type": "event",
            "status": "completed",
            "start_time": (now_utc - timedelta(days=30)).replace(hour=19, minute=0),
            "end_time": (now_utc - timedelta(days=30)).replace(hour=21, minute=0),
            "location": "Centro Cultural",
            "color_hex": "#dc2626",
        },
        {
            "title": "Avaliação Trimestral",
            "description": "Avaliação de desempenho dos alunos no trimestre.",
            "event_type": "meeting",
            "status": "completed",
            "start_time": (now_utc - timedelta(days=15)).replace(hour=9, minute=0),
            "end_time": (now_utc - timedelta(days=15)).replace(hour=12, minute=0),
            "location": "Sala Principal",
            "color_hex": "#059669",
        },
    ]

    created_count = 0

    for event_data in demo_events:
        try:
            existing_event = db.execute(
                select(CalendarEvent).where(
                    CalendarEvent.school_id == school_id,
                    CalendarEvent.title == event_data["title"],
                    CalendarEvent.start_time == event_data["start_time"]
                )
            ).scalar_one_or_none()

            if existing_event:
                print(f"Demo calendar event already exists: {event_data['title']}")
                continue

            calendar_event = CalendarEventCreate(
                title=event_data["title"],
                description=event_data["description"],
                event_type=event_data["event_type"],
                status=event_data["status"],
                start_time=event_data["start_time"],
                end_time=event_data["end_time"],
                timezone="America/Sao_Paulo",
                location=event_data["location"],
                is_all_day=False,
                is_recurring=False,
                color_hex=event_data["color_hex"],
                teacher_id=event_data.get("teacher_id"),
            )

            service.create_event(calendar_event.dict(), school_id, admin_user.id)
            created_count += 1
            print(f"Created demo calendar event: {event_data['title']}")

        except Exception as e:
            print(f"Error creating calendar event {event_data['title']}: {e}")
            continue

    if created_count > 0:
        print(f"Created {created_count} additional demo calendar events")
    else:
        print("No new calendar events were created")


def create_demo_attendance(db: Session, school_id: uuid.UUID, lessons: dict) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo attendance records."""
    from solmaior_backend.db.models.core import Attendance, Student
    
    # Get demo student
    student = db.execute(
        text("SELECT id FROM students WHERE email = 'aluno@demo.com' AND school_id = :school_id"),
        {"school_id": str(school_id)}
    ).fetchone()
    
    if not student:
        print("No demo student found, skipping attendance creation")
        return
    
    for lesson_key, lesson in lessons.items():
        if lesson.status == "completed":
            # Check if attendance already exists
            existing_attendance = db.execute(
                text("SELECT id FROM attendance WHERE lesson_id = :lesson_id AND student_id = :student_id"),
                {"lesson_id": str(lesson.id), "student_id": str(student.id)}
            ).fetchone()
            
            if not existing_attendance:
                # Create attendance record
                attendance = Attendance(
                    id=uuid.uuid4(),
                    school_id=school_id,
                    lesson_id=lesson.id,
                    student_id=student.id,
                    status="present",
                    check_in_time=lesson.actual_start_time or datetime.utcnow(),
                    marked_by=school_id  # Marked by system
                )
                
                db.add(attendance)
                print(f"Created demo attendance for lesson: {lesson.title}")
            else:
                print(f"Demo attendance already exists for lesson: {lesson.title}")
    
    db.commit()


def create_demo_homework(db: Session, school_id: uuid.UUID, lessons: dict, users: dict) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo homework assignments."""
    from solmaior_backend.db.models.core import Homework, Student
    
    # Get demo student
    student = db.execute(
        text("SELECT id FROM students WHERE email = 'aluno@demo.com' AND school_id = :school_id"),
        {"school_id": school_id}
    ).fetchone()
    
    if not student:
        print("No demo student found, skipping homework creation")
        return
    
    teacher_user = users.get("teacher")
    if not teacher_user:
        print("No teacher user found, skipping homework creation")
        return
    
    homework_assignments = [
        {
            "title": "Praticar escala de Dó maior",
            "description": "Praticar a escala de Dó maior por 10 minutos diariamente, focando na movimentação correta dos dedos.",
            "due_date": date.today() + timedelta(days=5),
            "priority": "normal",
            "status": "assigned"
        },
        {
            "title": "Estudar acordes maiores",
            "description": "Memorizar os acordes maiores de Dó, Ré, Mi, Fá, Sol, Lá e Si. Praticar as trocas entre eles.",
            "due_date": date.today() + timedelta(days=7),
            "priority": "high",
            "status": "assigned"
        }
    ]
    
    for i, homework_data in enumerate(homework_assignments, 1):
        # Use first lesson for homework assignment
        lesson_key = "lesson_1"
        if lesson_key in lessons:
            lesson = lessons[lesson_key]
            
            # Check if homework already exists
            existing_homework = db.execute(
                text("SELECT id FROM homework WHERE title = :title AND student_id = :student_id"),
                {"title": homework_data["title"], "student_id": str(student.id)}
            ).fetchone()
            
            if not existing_homework:
                # Create homework assignment
                homework = Homework(
                    id=uuid.uuid4(),
                    school_id=school_id,
                    lesson_id=lesson.id,
                    student_id=student.id,
                    assigned_by=teacher_user.id,
                    **homework_data
                )
                
                db.add(homework)
                print(f"Created demo homework: {homework_data['title']}")
            else:
                print(f"Demo homework already exists: {homework_data['title']}")
    
    db.commit()


def create_demo_feedback(db: Session, school_id: uuid.UUID, lessons: dict, users: dict) -> None:
    school_id = uuid.UUID(school_id) if isinstance(school_id, str) else school_id
    """Create demo feedback records."""
    from solmaior_backend.db.models.core import Feedback, Student, Teacher
    
    # Get demo student and teacher
    student = db.execute(
        text("SELECT id FROM students WHERE email = 'aluno@demo.com' AND school_id = :school_id"),
        {"school_id": str(school_id)}
    ).fetchone()

    teacher = db.execute(
        text("SELECT id FROM teachers WHERE email = 'professor@demo.com' AND school_id = :school_id"),
        {"school_id": str(school_id)}
    ).fetchone()
    
    if not student or not teacher:
        print("Missing demo student or teacher, skipping feedback creation")
        return
    
    # Create feedback for completed lessons
    for lesson_key, lesson in lessons.items():
        if lesson.status == "completed":
            # Check if feedback already exists
            existing_feedback = db.execute(
                text("SELECT id FROM feedback WHERE lesson_id = :lesson_id AND student_id = :student_id"),
                {"lesson_id": str(lesson.id), "student_id": str(student.id)}
            ).fetchone()
            
            if not existing_feedback:
                # Create feedback
                feedback = Feedback(
                    id=uuid.uuid4(),
                    school_id=school_id,
                    lesson_id=lesson.id,
                    student_id=student.id,
                    teacher_id=teacher.id,
                    rating=4,
                    performance_rating=4,
                    progress_rating=5,
                    behavior_rating=5,
                    comments="Ótima aula! O aluno demonstrou bom progresso na compreensão dos conceitos básicos de teoria musical. Mantém a postura correta ao tocar e mostra interesse em aprender.",
                    strengths="Boa postura, interesse e dedicação nos exercícios",
                    improvements="Precisa praticar mais a transição entre acordes",
                    next_steps="Continuar praticando escalas e começar com músicas simples",
                    practice_suggestions="Praticar 15 minutos diariamente, focando na qualidade do som",
                    parent_notes="Aluno está evoluindo bem. Recomendo incentivar a prática regular em casa.",
                    is_private=False
                )
                
                db.add(feedback)
                print(f"Created demo feedback for lesson: {lesson.title}")
            else:
                print(f"Demo feedback already exists for lesson: {lesson.title}")
    
    db.commit()


def create_demo_teachers(db: Session, school_id: uuid.UUID, users: dict) -> None:
    """Create demo teacher profiles."""
    from solmaior_backend.db.models.core import Teacher

    if "teacher" not in users:
        print("No teacher user found, skipping teacher profile creation")
        return

    teacher_user = users["teacher"]

    # Check if teacher profile already exists
    existing_teacher = db.execute(
        text("SELECT id FROM teachers WHERE user_id = :user_id"),
        {"user_id": str(teacher_user.id)}
    ).fetchone()

    if existing_teacher:
        print(f"Teacher profile already exists for user: {teacher_user.email}")
        return

    # Create teacher profile
    teacher = Teacher(
        id=uuid.uuid4(),
        school_id=school_id,  # Keep as UUID object
        user_id=teacher_user.id,  # Keep as UUID object
        name=teacher_user.name,
        specialization="Piano, Violão",
        bio="Professor de música com mais de 10 anos de experiência",
        email=teacher_user.email,
        phone="+55 11 98765-4325",
        cpf="123.456.789-05",
        contract_type="freelance",
        hourly_rate=Decimal("150.00"),
        commission_rate=Decimal("30.00"),
        is_active=True
    )

    db.add(teacher)
    db.commit()

    print(f"Created demo teacher profile: {teacher_user.name}")


def seed_all_data(db: Session) -> None:
    """Seed all required data for the application."""
    print("Starting database seeding...")
    
    # Create roles and permissions
    create_roles_and_permissions(db)
    
    # Create demo school
    school_id = create_demo_school(db)
    
    # Create demo users
    users = create_demo_users(db, school_id)
    
    # Create demo guardians
    guardians = create_demo_guardians(db, school_id)
    
    # Create demo students
    create_demo_students(db, school_id, guardians, users)
    
    # Create demo teacher profiles
    # Temporarily disabled due to UUID processing issue
    # create_demo_teachers(db, school_id, users)
    
    # Create demo lessons
    lessons = create_demo_lessons(db, school_id, users)
    
    # Create demo calendar events
    create_demo_calendar_events(db, school_id, users)

    # Create additional demo calendar events for calendar view
    create_demo_calendar_events_for_calendar(db, school_id, users)

    # Create demo attendance
    create_demo_attendance(db, school_id, lessons)
    
    # Create demo homework
    # create_demo_homework(db, school_id, lessons, users)
    
    # Create demo feedback
    # create_demo_feedback(db, school_id, lessons, users)
    
    print("Database seeding completed!")


if __name__ == "__main__":
    """Run seeding script directly."""
    from solmaior_backend.extensions import db
    
    db = get_db_session()
    try:
        seed_all_data(db)
    finally:
        db.close()
