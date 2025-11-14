"""Core entities API blueprint following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session
from typing import Optional

from solmaior_backend.extensions import db
from solmaior_backend.services.core_entities import SchoolService, UserService, GuardianService, StudentService
from solmaior_backend.middleware.auth import AuthMiddleware

def get_db_session():
    """Get database session from Flask-SQLAlchemy extension."""
    return db.session
from solmaior_backend.middleware.tenant import TenantMiddleware, require_tenant_ownership
from solmaior_backend.api.schemas.core import (
    SchoolCreate, SchoolUpdate, SchoolResponse, SchoolStats,
    UserCreate, UserUpdate, UserResponse, UserListResponse, UserSearchRequest,
    GuardianCreate, GuardianUpdate, GuardianResponse, GuardianListResponse,
    StudentCreate, StudentUpdate, StudentResponse, StudentWithGuardians, StudentListResponse,
    StudentSearchRequest, StudentGuardianLink, StudentGuardianResponse
)
from solmaior_backend.db.models.core import School, User, Guardian, Student

# Create blueprint
core_bp = Blueprint('core', __name__, url_prefix='/api/v1/core')

# Initialize middleware
auth_middleware = AuthMiddleware(get_db_session)
tenant_middleware = TenantMiddleware(get_db_session)


# School endpoints
@core_bp.route('/schools', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_role(['admin'])
def create_school():
    """Create new school."""
    try:
        data = request.get_json()
        school_data = SchoolCreate(**data)
        
        db = get_db_session()
        school_service = SchoolService(db)
        
        # Check if tenant code already exists
        existing_school = school_service.get_school_by_tenant_code(school_data.tenant_code)
        if existing_school:
            return jsonify({'error': 'Tenant code already exists'}), 400
        
        school = school_service.create_school(school_data.model_dump())
        
        return jsonify(SchoolResponse.model_validate(school).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create school'}), 500
    finally:
        db.close()


@core_bp.route('/schools/<school_id>', methods=['GET'])
@auth_middleware.require_auth
@tenant_middleware.validate_tenant_access()
def get_school(school_id: str):
    """Get school by ID."""
    try:
        db = get_db_session()
        school_service = SchoolService(db)
        
        school = school_service.get_school_by_id(school_id)
        if not school:
            return jsonify({'error': 'School not found'}), 404
        
        return jsonify(SchoolResponse.model_validate(school).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get school'}), 500
    finally:
        db.close()


@core_bp.route('/schools/<school_id>', methods=['PUT'])
@auth_middleware.require_auth
@auth_middleware.require_role(['admin'])
@require_tenant_ownership(School)
def update_school(school_id: str):
    """Update school information."""
    try:
        data = request.get_json()
        update_data = SchoolUpdate(**data)
        
        db = get_db_session()
        school_service = SchoolService(db)
        
        school = school_service.update_school(school_id, update_data.model_dump(exclude_unset=True))
        if not school:
            return jsonify({'error': 'School not found'}), 404
        
        return jsonify(SchoolResponse.model_validate(school).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update school'}), 500
    finally:
        db.close()


@core_bp.route('/schools/<school_id>/stats', methods=['GET'])
@auth_middleware.require_auth
@tenant_middleware.validate_tenant_access()
def get_school_stats(school_id: str):
    """Get school statistics."""
    try:
        db = get_db_session()
        school_service = SchoolService(db)
        
        stats = school_service.get_school_stats(school_id)
        
        return jsonify(SchoolStats.model_validate(stats).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get school stats'}), 500
    finally:
        db.close()


# User endpoints
@core_bp.route('/users', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['users.create'])
def create_user():
    """Create new user."""
    try:
        data = request.get_json()
        user_data = UserCreate(**data)
        
        db = get_db_session()
        user_service = UserService(db)
        
        # Check if email already exists
        existing_user = user_service.get_user_by_email(user_data.email)
        if existing_user:
            return jsonify({'error': 'Email already exists'}), 400
        
        user = user_service.create_user(user_data.model_dump(), g.current_school_id)
        
        return jsonify(UserResponse.model_validate(user).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create user'}), 500
    finally:
        db.close()


@core_bp.route('/users', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['users.read'])
def list_users():
    """List users with optional role filter."""
    try:
        role = request.args.get('role')
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        db = get_db_session()
        user_service = UserService(db)
        
        users, total = user_service.get_users_by_school(
            g.current_school_id, role, page, page_size
        )
        
        return jsonify(UserListResponse(
            items=[UserResponse.model_validate(user) for user in users],
            total=total,
            page=page,
            page_size=page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to list users'}), 500
    finally:
        db.close()


@core_bp.route('/users/<user_id>', methods=['GET'])
@auth_middleware.require_auth
@require_tenant_ownership(User)
def get_user(user_id: str):
    """Get user by ID."""
    try:
        db = get_db_session()
        user_service = UserService(db)
        
        user = user_service.get_user_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify(UserResponse.model_validate(user).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user'}), 500
    finally:
        db.close()


@core_bp.route('/users/<user_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(User)
def update_user(user_id: str):
    """Update user information."""
    try:
        data = request.get_json()
        update_data = UserUpdate(**data)
        
        db = get_db_session()
        user_service = UserService(db)
        
        user = user_service.update_user(user_id, update_data.model_dump(exclude_unset=True))
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify(UserResponse.model_validate(user).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update user'}), 500
    finally:
        db.close()


@core_bp.route('/users/<user_id>/deactivate', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['users.update'])
@require_tenant_ownership(User)
def deactivate_user(user_id: str):
    """Deactivate user account."""
    try:
        db = get_db_session()
        user_service = UserService(db)
        
        success = user_service.deactivate_user(user_id)
        if not success:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({'message': 'User deactivated successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to deactivate user'}), 500
    finally:
        db.close()


@core_bp.route('/users/search', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['users.read'])
def search_users():
    """Search users."""
    try:
        data = request.get_json()
        search_request = UserSearchRequest(**data)
        
        db = get_db_session()
        user_service = UserService(db)
        
        users, total = user_service.get_users_by_school(
            g.current_school_id, search_request.role, 
            search_request.page, search_request.page_size
        )
        
        # Filter by search query (simple implementation)
        filtered_users = [
            user for user in users
            if search_request.query.lower() in user.name.lower() 
            or search_request.query.lower() in user.email.lower()
        ]
        
        return jsonify(UserListResponse(
            items=[UserResponse.model_validate(user) for user in filtered_users],
            total=len(filtered_users),
            page=search_request.page,
            page_size=search_request.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to search users'}), 500
    finally:
        db.close()


# Guardian endpoints
@core_bp.route('/guardians', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['guardians.create'])
def create_guardian():
    """Create new guardian."""
    try:
        data = request.get_json()
        guardian_data = GuardianCreate(**data)
        
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        guardian = guardian_service.create_guardian(guardian_data, g.current_school_id)
        
        return jsonify(GuardianResponse.model_validate(guardian).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create guardian'}), 500
    finally:
        db.close()


@core_bp.route('/guardians', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['guardians.read'])
def list_guardians():
    """List guardians."""
    try:
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        guardians, total = guardian_service.get_guardians_by_school(
            g.current_school_id, page, page_size
        )
        
        return jsonify(GuardianListResponse(
            items=[GuardianResponse.model_validate(guardian) for guardian in guardians],
            total=total,
            page=page,
            page_size=page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to list guardians'}), 500
    finally:
        db.close()


@core_bp.route('/guardians/<guardian_id>', methods=['GET'])
@auth_middleware.require_auth
@require_tenant_ownership(Guardian)
def get_guardian(guardian_id: str):
    """Get guardian by ID."""
    try:
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        guardian = guardian_service.get_guardian_by_id(guardian_id)
        if not guardian:
            return jsonify({'error': 'Guardian not found'}), 404
        
        return jsonify(GuardianResponse.model_validate(guardian).model_dump()), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get guardian'}), 500
    finally:
        db.close()


@core_bp.route('/guardians/<guardian_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Guardian)
def update_guardian(guardian_id: str):
    """Update guardian information."""
    try:
        data = request.get_json()
        update_data = GuardianUpdate(**data)
        
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        guardian = guardian_service.update_guardian(guardian_id, update_data)
        if not guardian:
            return jsonify({'error': 'Guardian not found'}), 404
        
        return jsonify(GuardianResponse.model_validate(guardian).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update guardian'}), 500
    finally:
        db.close()


@core_bp.route('/guardians/<guardian_id>/students', methods=['GET'])
@auth_middleware.require_auth
@require_tenant_ownership(Guardian)
def get_guardian_students(guardian_id: str):
    """Get students linked to guardian."""
    try:
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        students = guardian_service.get_guardian_students(guardian_id)
        
        return jsonify({
            'students': [StudentResponse.model_validate(student).model_dump() for student in students]
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get guardian students'}), 500
    finally:
        db.close()


# Student endpoints
@core_bp.route('/students', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.create'])
def create_student():
    """Create new student."""
    try:
        data = request.get_json()
        student_data = StudentCreate(**data)
        
        db = get_db_session()
        student_service = StudentService(db)
        
        student = student_service.create_student(student_data, g.current_school_id)
        
        return jsonify(StudentResponse.model_validate(student).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to create student'}), 500
    finally:
        db.close()


@core_bp.route('/students', methods=['GET'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.read'])
def list_students():
    """List students with optional status filter."""
    try:
        status = request.args.get('status')
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        db = get_db_session()
        student_service = StudentService(db)
        
        students, total = student_service.get_students_by_school(
            g.current_school_id, status, page, page_size
        )
        
        return jsonify(StudentListResponse(
            items=[StudentResponse.model_validate(student) for student in students],
            total=total,
            page=page,
            page_size=page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to list students'}), 500
    finally:
        db.close()


@core_bp.route('/students/search', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.read'])
def search_students():
    """Search students."""
    try:
        data = request.get_json()
        search_request = StudentSearchRequest(**data)
        
        db = get_db_session()
        student_service = StudentService(db)
        
        students, total = student_service.search_students(
            g.current_school_id, search_request.query,
            search_request.page, search_request.page_size
        )
        
        return jsonify(StudentListResponse(
            items=[StudentResponse.model_validate(student) for student in students],
            total=total,
            page=search_request.page,
            page_size=search_request.page_size
        ).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to search students'}), 500
    finally:
        db.close()


@core_bp.route('/students/<student_id>', methods=['GET'])
@auth_middleware.require_auth
@require_tenant_ownership(Student)
def get_student(student_id: str):
    """Get student by ID with guardians."""
    try:
        db = get_db_session()
        student_service = StudentService(db)
        
        student = student_service.get_student_by_id(student_id)
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        # Get guardians
        guardians = student_service.get_student_guardians(student_id)
        
        response_data = StudentWithGuardians.model_validate(student).model_dump()
        response_data['guardians'] = [
            GuardianResponse.model_validate(guardian).model_dump() 
            for guardian in guardians
        ]
        
        return jsonify(response_data), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get student'}), 500
    finally:
        db.close()


@core_bp.route('/students/<student_id>', methods=['PUT'])
@auth_middleware.require_auth
@require_tenant_ownership(Student)
def update_student(student_id: str):
    """Update student information."""
    try:
        data = request.get_json()
        update_data = StudentUpdate(**data)
        
        db = get_db_session()
        student_service = StudentService(db)
        
        student = student_service.update_student(student_id, update_data)
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        return jsonify(StudentResponse.model_validate(student).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to update student'}), 500
    finally:
        db.close()


@core_bp.route('/students/<student_id>/status', methods=['PUT'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.update'])
@require_tenant_ownership(Student)
def change_student_status(student_id: str):
    """Change student status."""
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'error': 'Status is required'}), 400
        
        db = get_db_session()
        student_service = StudentService(db)
        
        student = student_service.change_student_status(student_id, new_status)
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        return jsonify(StudentResponse.model_validate(student).model_dump()), 200
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to change student status'}), 500
    finally:
        db.close()


# Student-Guardian link endpoints
@core_bp.route('/student-guardian-links', methods=['POST'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.update', 'guardians.update'])
def link_student_guardian():
    """Link student to guardian."""
    try:
        data = request.get_json()
        link_data = StudentGuardianLink(**data)
        
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        # Verify tenant ownership
        student = db.get(Student, link_data.student_id)
        guardian = db.get(Guardian, link_data.guardian_id)
        
        if not student or not guardian:
            return jsonify({'error': 'Student or guardian not found'}), 404
        
        if student.school_id != g.current_school_id or guardian.school_id != g.current_school_id:
            return jsonify({'error': 'Access denied: cross-tenant access not allowed'}), 403
        
        link = guardian_service.link_guardian_to_student(
            link_data.guardian_id, link_data.student_id,
            link_data.is_primary, link_data.is_financial_responsible,
            link_data.can_authorize_medical
        )
        
        return jsonify(StudentGuardianResponse.model_validate(link).model_dump()), 201
        
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': 'Failed to link student and guardian'}), 500
    finally:
        db.close()


@core_bp.route('/student-guardian-links/<student_id>/<guardian_id>', methods=['DELETE'])
@auth_middleware.require_auth
@auth_middleware.require_permissions(['students.update', 'guardians.update'])
def unlink_student_guardian(student_id: str, guardian_id: str):
    """Unlink student from guardian."""
    try:
        db = get_db_session()
        guardian_service = GuardianService(db)
        
        # Verify tenant ownership
        student = db.get(Student, student_id)
        guardian = db.get(Guardian, guardian_id)
        
        if not student or not guardian:
            return jsonify({'error': 'Student or guardian not found'}), 404
        
        if student.school_id != g.current_school_id or guardian.school_id != g.current_school_id:
            return jsonify({'error': 'Access denied: cross-tenant access not allowed'}), 403
        
        success = guardian_service.unlink_guardian_from_student(guardian_id, student_id)
        if not success:
            return jsonify({'error': 'Link not found'}), 404
        
        return jsonify({'message': 'Student and guardian unlinked successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to unlink student and guardian'}), 500
    finally:
        db.close()


# Error handlers
@core_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request errors."""
    return jsonify({'error': 'Bad request'}), 400


@core_bp.errorhandler(401)
def unauthorized(error):
    """Handle unauthorized errors."""
    return jsonify({'error': 'Unauthorized'}), 401


@core_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden errors."""
    return jsonify({'error': 'Forbidden'}), 403


@core_bp.errorhandler(404)
def not_found(error):
    """Handle not found errors."""
    return jsonify({'error': 'Not found'}), 404


@core_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    return jsonify({'error': 'Internal server error'}), 500
