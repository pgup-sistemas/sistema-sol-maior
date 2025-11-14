from __future__ import annotations

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from sqlalchemy import or_

from solmaior_backend.extensions import db
from solmaior_backend.db.models.core import Student, Guardian, StudentGuardian, Course
from solmaior_backend.services.student_service import StudentService


students_views = Blueprint("students_views", __name__, url_prefix="/students")


@students_views.route("/")
@login_required
def list():
    """Listar todos os alunos da escola."""
    service = StudentService(db.session)
    
    # Parâmetros de busca e filtro
    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "")
    course_filter = request.args.get("course_id", "")
    
    # Construir query base
    query = service.get_students_query(current_user.school_id)
    
    # Aplicar filtros
    if search:
        query = service.apply_search_filter(query, search)
    
    if status_filter:
        query = query.filter(Student.status == status_filter)
    
    if course_filter:
        query = service.apply_course_filter(query, course_filter)
    
    # Paginação
    page = request.args.get("page", 1, type=int)
    per_page = 20
    
    students = query.order_by(Student.name).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Carregar dados complementares
    courses = db.session.query(Course).filter_by(school_id=current_user.school_id).all()
    statuses = ["active", "inactive", "graduated", "suspended"]
    
    return render_template(
        "students/list.html",
        students=students,
        courses=courses,
        statuses=statuses,
        search=search,
        selected_status=status_filter,
        selected_course=course_filter,
    )


@students_views.route("/<uuid:student_id>")
@login_required
def detail(student_id):
    """Detalhes de um aluno específico."""
    service = StudentService(db.session)
    
    student = service.get_student_by_id(student_id, current_user.school_id)
    if not student:
        flash("Aluno não encontrado.", "error")
        return redirect(url_for("students_views.list"))
    
    # Buscar dados relacionados
    guardians = service.get_student_guardians(student_id)
    contracts = service.get_student_contracts(student_id)
    lessons = service.get_student_lessons(student_id)
    payments = service.get_student_payments(student_id)
    attendance = service.get_student_attendance(student_id)
    
    return render_template(
        "students/detail.html",
        student=student,
        guardians=guardians,
        contracts=contracts,
        lessons=lessons,
        payments=payments,
        attendance=attendance,
    )


@students_views.route("/new", methods=["GET", "POST"])
@login_required
def create():
    """Criar novo aluno."""
    if request.method == "POST":
        try:
            service = StudentService(db.session)
            student_data = {
                "name": request.form.get("name"),
                "email": request.form.get("email"),
                "phone": request.form.get("phone"),
                "date_of_birth": request.form.get("date_of_birth"),
                "address": request.form.get("address"),
                "city": request.form.get("city"),
                "state": request.form.get("state"),
                "zip_code": request.form.get("zip_code"),
                "cpf": request.form.get("cpf"),
                "rg": request.form.get("rg"),
                "medical_info": request.form.get("medical_info"),
                "allergies": request.form.get("allergies"),
                "emergency_contact_name": request.form.get("emergency_contact_name"),
                "emergency_contact_phone": request.form.get("emergency_contact_phone"),
                "notes": request.form.get("notes"),
            }
            
            # Validar e criar aluno
            student = service.create_student(student_data, current_user.school_id)
            db.session.commit()
            
            flash("Aluno criado com sucesso!", "success")
            return redirect(url_for("students_views.detail", student_id=student.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Erro ao criar aluno: {str(e)}", "error")
    
    # GET request - mostrar formulário
    return render_template("students/create.html")


@students_views.route("/<uuid:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit(student_id):
    """Editar dados do aluno."""
    service = StudentService(db.session)
    
    student = service.get_student_by_id(student_id, current_user.school_id)
    if not student:
        flash("Aluno não encontrado.", "error")
        return redirect(url_for("students_views.list"))
    
    if request.method == "POST":
        try:
            update_data = {
                "name": request.form.get("name"),
                "email": request.form.get("email"),
                "phone": request.form.get("phone"),
                "date_of_birth": request.form.get("date_of_birth"),
                "address": request.form.get("address"),
                "city": request.form.get("city"),
                "state": request.form.get("state"),
                "zip_code": request.form.get("zip_code"),
                "cpf": request.form.get("cpf"),
                "rg": request.form.get("rg"),
                "status": request.form.get("status"),
                "medical_info": request.form.get("medical_info"),
                "allergies": request.form.get("allergies"),
                "emergency_contact_name": request.form.get("emergency_contact_name"),
                "emergency_contact_phone": request.form.get("emergency_contact_phone"),
                "notes": request.form.get("notes"),
            }
            
            service.update_student(student, update_data)
            db.session.commit()
            
            flash("Dados do aluno atualizados com sucesso!", "success")
            return redirect(url_for("students_views.detail", student_id=student.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Erro ao atualizar aluno: {str(e)}", "error")
    
    # GET request - mostrar formulário preenchido
    return render_template("students/edit.html", student=student)


@students_views.route("/<uuid:student_id>/status", methods=["POST"])
@login_required
def change_status(student_id):
    """Alterar status do aluno."""
    service = StudentService(db.session)
    
    try:
        new_status = request.form.get("status")
        student = service.get_student_by_id(student_id, current_user.school_id)
        
        if not student:
            return jsonify({"error": "Aluno não encontrado"}), 404
        
        service.change_student_status(student, new_status)
        db.session.commit()
        
        return jsonify({"success": True, "message": "Status alterado com sucesso"})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@students_views.route("/search")
@login_required
def search():
    """API para busca rápida de alunos."""
    service = StudentService(db.session)
    query = request.args.get("q", "").strip()
    
    if len(query) < 2:
        return jsonify([])
    
    try:
        students = service.search_students(query, current_user.school_id, limit=10)
        return jsonify([
            {
                "id": str(student.id),
                "name": student.name,
                "email": student.email,
                "phone": student.phone,
                "status": student.status
            }
            for student in students
        ])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@students_views.route("/stats")
@login_required
def stats():
    """API com estatísticas dos alunos."""
    service = StudentService(db.session)
    
    try:
        stats_data = service.get_student_statistics(current_user.school_id)
        return jsonify(stats_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500