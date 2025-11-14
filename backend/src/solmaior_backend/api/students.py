"""Student management API endpoints."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID
from typing import List, Optional
from flask import Blueprint, request, jsonify
from flask_login import current_user, login_required

from solmaior_backend.extensions import db
from solmaior_backend.services.student_service import StudentService
from solmaior_backend.api.schemas.students import (
    StudentCreate, StudentUpdate, StudentResponse, StudentSearchResponse, StudentStatistics
)


students_bp = Blueprint("students", __name__, url_prefix="/api/v1/students")


@students_bp.route("/", methods=["GET"])
@login_required
def list_students():
    """List students with filtering and pagination."""
    try:
        service = StudentService(db.session)
        
        # Query parameters
        page = request.args.get("page", 1, type=int)
        per_page = min(request.args.get("per_page", 20, type=int), 100)
        search = request.args.get("search", "").strip()
        status = request.args.get("status", "")
        course_id = request.args.get("course_id", "")
        
        # Build base query
        query = service.get_students_query(current_user.school_id)
        
        # Apply filters
        if search:
            query = service.apply_search_filter(query, search)
        
        if status:
            query = query.filter(Student.status == status)
        
        if course_id:
            query = service.apply_course_filter(query, UUID(course_id))
        
        # Paginate
        students = query.order_by(Student.name).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            "students": [StudentResponse.from_orm(student) for student in students.items],
            "total": students.total,
            "page": students.page,
            "per_page": students.per_page,
            "pages": students.pages,
            "has_prev": students.has_prev,
            "has_next": students.has_next
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@students_bp.route("/", methods=["POST"])
@login_required
def create_student():
    """Create a new student."""
    try:
        service = StudentService(db.session)
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "Dados não fornecidos"}), 400
        
        # Validate with Pydantic schema
        student_data = StudentCreate(**data)
        
        # Create student
        student = service.create_student(
            student_data.dict(exclude_unset=True),
            current_user.school_id
        )
        
        db.session.commit()
        
        return jsonify(StudentResponse.from_orm(student)), 201
        
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Erro interno do servidor"}), 500


@students_bp.route("/<uuid:student_id>", methods=["GET"])
@login_required
def get_student(student_id: UUID):
    """Get student details."""
    try:
        service = StudentService(db.session)
        student = service.get_student_by_id(student_id, current_user.school_id)
        
        if not student:
            return jsonify({"error": "Aluno não encontrado"}), 404
        
        # Get related data
        guardians = service.get_student_guardians(student_id)
        contracts = service.get_student_contracts(student_id)
        lessons = service.get_student_lessons(student_id)
        payments = service.get_student_payments(student_id)
        attendance = service.get_student_attendance(student_id)
        
        student_response = StudentResponse.from_orm(student)
        student_dict = student_response.dict()
        student_dict.update({
            "guardians": guardians,
            "contracts": contracts,
            "lessons": lessons,
            "payments": payments,
            "attendance": attendance
        })
        
        return jsonify(student_dict)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@students_bp.route("/<uuid:student_id>", methods=["PUT"])
@login_required
def update_student(student_id: UUID):
    """Update student information."""
    try:
        service = StudentService(db.session)
        student = service.get_student_by_id(student_id, current_user.school_id)
        
        if not student:
            return jsonify({"error": "Aluno não encontrado"}), 404
        
        data = request.get_json()
        if not data:
            return jsonify({"error": "Dados não fornecidos"}), 400
        
        # Validate with Pydantic schema
        update_data = StudentUpdate(**data)
        
        # Update student
        service.update_student(student, update_data.dict(exclude_unset=True))
        db.session.commit()
        
        return jsonify(StudentResponse.from_orm(student))
        
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Erro interno do servidor"}), 500


@students_bp.route("/<uuid:student_id>/status", methods=["PUT"])
@login_required
def change_student_status(student_id: UUID):
    """Change student status."""
    try:
        service = StudentService(db.session)
        student = service.get_student_by_id(student_id, current_user.school_id)
        
        if not student:
            return jsonify({"error": "Aluno não encontrado"}), 404
        
        data = request.get_json()
        if not data or "status" not in data:
            return jsonify({"error": "Status não fornecido"}), 400
        
        service.change_student_status(student, data["status"])
        db.session.commit()
        
        return jsonify({"success": True, "message": "Status alterado com sucesso"})
        
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Erro interno do servidor"}), 500


@students_bp.route("/search", methods=["GET"])
@login_required
def search_students():
    """Search students for autocomplete."""
    try:
        service = StudentService(db.session)
        query = request.args.get("q", "").strip()
        
        if len(query) < 2:
            return jsonify([])
        
        students = service.search_students(query, current_user.school_id, limit=10)
        
        return jsonify([
            {
                "id": str(student.id),
                "name": student.name,
                "email": student.email,
                "phone": student.phone,
                "status": student.status,
                "registration_number": student.registration_number
            }
            for student in students
        ])
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@students_bp.route("/statistics", methods=["GET"])
@login_required
def get_student_statistics():
    """Get student statistics for dashboard."""
    try:
        service = StudentService(db.session)
        stats = service.get_student_statistics(current_user.school_id)
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Import models for type hints
from solmaior_backend.db.models.core import Student

# Export blueprint for registration
