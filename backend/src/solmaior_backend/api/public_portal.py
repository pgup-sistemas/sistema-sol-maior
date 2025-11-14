"""Public Portal API endpoints following SolMaior SPEC."""

from __future__ import annotations

from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from marshmallow import ValidationError
from datetime import date, datetime

from solmaior_backend.extensions import db
from solmaior_backend.api.schemas.public_portal import (
    PublicPageCreate, PublicPageUpdate, PublicPageResponse,
    ContentBlockCreate, ContentBlockUpdate, ContentBlockResponse,
    PublicCourse, CourseFilter, TestimonialCreate, TestimonialUpdate,
    TestimonialResponse, PublicEvent, EventRegistration,
    EventRegistrationResponse, ContactFormSubmit, ContactFormResponse,
    LeadCreate, LeadUpdate, LeadResponse, NewsletterSubscription,
    NewsletterSubscriptionResponse, FAQItemCreate, FAQItemUpdate,
    FAQItemResponse, BlogPostCreate, BlogPostUpdate, BlogPostResponse,
    PublicSearchRequest, PublicSearchResponse, SearchResult,
    PageAnalytics, LeadAnalytics, SiteAnalytics, MenuItem,
    NavigationMenu, PublicPortalSettings, SEOSettings,
    PageTemplate, TemplateCreate, PageType, ContentType,
    ContactStatus, LeadStatus
)
from solmaior_backend.services.public_portal import (
    PublicPageService, ContentBlockService, PublicCourseService,
    TestimonialService, PublicEventService, ContactFormService,
    LeadService, NewsletterService, PublicSearchService,
    PublicPortalCombinedService
)
from solmaior_backend.middleware.tenant import get_current_tenant_id
from solmaior_backend.services.base import NotFoundError, ValidationError as ServiceValidationError


public_portal_bp = Blueprint("public_portal", __name__, url_prefix="/public")


def get_public_portal_service():
    """Get public portal service instance."""
    db = get_db_session()
    return {
        'page': PublicPageService(db),
        'content_block': ContentBlockService(db),
        'course': PublicCourseService(db),
        'testimonial': TestimonialService(db),
        'event': PublicEventService(db),
        'contact': ContactFormService(db),
        'lead': LeadService(db),
        'newsletter': NewsletterService(db),
        'search': PublicSearchService(db),
        'combined': PublicPortalCombinedService(db)
    }


# Public Pages Endpoints
@public_portal_bp.route("/pages", methods=["GET"])
@jwt_required()
def get_public_pages():
    """Get public pages."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        page_type = request.args.get('page_type')
        if page_type:
            page_type = PageType(page_type)
            
        pages = services['page'].get_published_pages(tenant_id, page_type)
        
        return jsonify({
            'pages': [PublicPageResponse.from_orm(page).dict() for page in pages]
        })
        
    except ValueError as e:
        return jsonify({'error': f'Invalid page type: {str(e)}'}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting public pages: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages", methods=["POST"])
@jwt_required()
def create_public_page():
    """Create new public page."""
    try:
        tenant_id = get_current_tenant_id()
        user_id = get_jwt_identity()
        services = get_public_portal_service()
        
        page_data = PublicPageCreate(**request.json)
        page = services['page'].create_page(page_data, tenant_id, user_id)
        
        return jsonify(PublicPageResponse.from_orm(page).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating public page: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/<uuid:page_id>", methods=["GET"])
@jwt_required()
def get_public_page(page_id):
    """Get public page by ID."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        page = services['page'].get_page_by_id(page_id, tenant_id)
        if not page:
            return jsonify({'error': 'Page not found'}), 404
            
        return jsonify(PublicPageResponse.from_orm(page).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting public page: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/slug/<slug>", methods=["GET"])
def get_public_page_by_slug(slug):
    """Get public page by slug (public endpoint)."""
    try:
        # For public endpoint, we need to determine tenant from domain or subdomain
        # For now, we'll use a default tenant or get from request
        tenant_id = get_current_tenant_id()  # This would need adaptation for public access
        services = get_public_portal_service()
        
        page = services['page'].get_page_by_slug(slug, tenant_id)
        if not page:
            return jsonify({'error': 'Page not found'}), 404
            
        return jsonify(PublicPageResponse.from_orm(page).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting public page by slug: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/<uuid:page_id>", methods=["PUT"])
@jwt_required()
def update_public_page(page_id):
    """Update public page."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        update_data = PublicPageUpdate(**request.json)
        page = services['page'].update_page(page_id, update_data.dict())
        
        if not page:
            return jsonify({'error': 'Page not found'}), 404
            
        return jsonify(PublicPageResponse.from_orm(page).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating public page: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/<uuid:page_id>", methods=["DELETE"])
@jwt_required()
def delete_public_page(page_id):
    """Delete public page."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        success = services['page'].delete_page(page_id, tenant_id)
        if not success:
            return jsonify({'error': 'Page not found'}), 404
            
        return jsonify({'message': 'Page deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting public page: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/menu", methods=["GET"])
@jwt_required()
def get_menu_pages():
    """Get pages for navigation menu."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        pages = services['page'].get_menu_pages(tenant_id)
        
        return jsonify({
            'menu_pages': [PublicPageResponse.from_orm(page).dict() for page in pages]
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting menu pages: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Content Blocks Endpoints
@public_portal_bp.route("/pages/<uuid:page_id>/blocks", methods=["GET"])
@jwt_required()
def get_page_content_blocks(page_id):
    """Get content blocks for a page."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        blocks = services['content_block'].get_page_content_blocks(page_id, tenant_id)
        
        return jsonify({
            'content_blocks': [ContentBlockResponse.from_orm(block).dict() for block in blocks]
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting page content blocks: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/pages/<uuid:page_id>/blocks", methods=["POST"])
@jwt_required()
def create_content_block(page_id):
    """Create new content block."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        block_data = ContentBlockCreate(**request.json)
        block_data.page_id = page_id
        
        block = services['content_block'].create_content_block(block_data, tenant_id)
        
        return jsonify(ContentBlockResponse.from_orm(block).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating content block: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/content-blocks/<uuid:block_id>", methods=["PUT"])
@jwt_required()
def update_content_block(block_id):
    """Update content block."""
    try:
        services = get_public_portal_service()
        
        update_data = ContentBlockUpdate(**request.json)
        block = services['content_block'].update_content_block(block_id, update_data.dict())
        
        if not block:
            return jsonify({'error': 'Content block not found'}), 404
            
        return jsonify(ContentBlockResponse.from_orm(block).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating content block: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/content-blocks/<uuid:block_id>", methods=["DELETE"])
@jwt_required()
def delete_content_block(block_id):
    """Delete content block."""
    try:
        services = get_public_portal_service()
        
        success = services['content_block'].delete_content_block(block_id)
        if not success:
            return jsonify({'error': 'Content block not found'}), 404
            
        return jsonify({'message': 'Content block deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting content block: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Public Courses Endpoints
@public_portal_bp.route("/courses", methods=["GET"])
def get_public_courses():
    """Get public courses (public endpoint)."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        # Parse filters
        filters = {}
        if request.args.get('category'):
            filters['category'] = request.args.get('category')
        if request.args.get('level'):
            filters['level'] = request.args.get('level')
        if request.args.get('price_min'):
            filters['price_min'] = float(request.args.get('price_min'))
        if request.args.get('price_max'):
            filters['price_max'] = float(request.args.get('price_max'))
        if request.args.get('featured_only'):
            filters['featured_only'] = request.args.get('featured_only').lower() == 'true'
            
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        course_filter = CourseFilter(**filters)
        courses, total = services['course'].get_public_courses(tenant_id, course_filter, page, page_size)
        
        return jsonify({
            'courses': courses,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting public courses: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/courses/featured", methods=["GET"])
def get_featured_courses():
    """Get featured courses."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        limit = int(request.args.get('limit', 6))
        courses = services['course'].get_featured_courses(tenant_id, limit)
        
        return jsonify({'featured_courses': courses})
        
    except Exception as e:
        current_app.logger.error(f"Error getting featured courses: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/courses/slug/<slug>", methods=["GET"])
def get_course_by_slug(slug):
    """Get course by slug."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        course = services['course'].get_course_by_slug(slug, tenant_id)
        if not course:
            return jsonify({'error': 'Course not found'}), 404
            
        return jsonify(course)
        
    except Exception as e:
        current_app.logger.error(f"Error getting course by slug: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/courses/categories", methods=["GET"])
def get_course_categories():
    """Get course categories."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        categories = services['course'].get_course_categories(tenant_id)
        
        return jsonify({'categories': categories})
        
    except Exception as e:
        current_app.logger.error(f"Error getting course categories: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Testimonials Endpoints
@public_portal_bp.route("/testimonials", methods=["GET"])
def get_testimonials():
    """Get testimonials (public endpoint)."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        featured_only = request.args.get('featured_only', type=bool, default=False)
        limit = int(request.args.get('limit', 10)) if request.args.get('limit') else None
        
        testimonials = services['testimonial'].get_testimonials(tenant_id, featured_only, limit)
        
        return jsonify({
            'testimonials': [TestimonialResponse.from_orm(testimonial).dict() for testimonial in testimonials]
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting testimonials: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/testimonials", methods=["POST"])
@jwt_required()
def create_testimonial():
    """Create new testimonial."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        testimonial_data = TestimonialCreate(**request.json)
        testimonial = services['testimonial'].create_testimonial(testimonial_data, tenant_id)
        
        return jsonify(TestimonialResponse.from_orm(testimonial).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating testimonial: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/testimonials/<uuid:testimonial_id>", methods=["PUT"])
@jwt_required()
def update_testimonial(testimonial_id):
    """Update testimonial."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        update_data = TestimonialUpdate(**request.json)
        testimonial = services['testimonial'].update_testimonial(testimonial_id, update_data.dict())
        
        if not testimonial:
            return jsonify({'error': 'Testimonial not found'}), 404
            
        return jsonify(TestimonialResponse.from_orm(testimonial).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating testimonial: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/testimonials/<uuid:testimonial_id>", methods=["DELETE"])
@jwt_required()
def delete_testimonial(testimonial_id):
    """Delete testimonial."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        success = services['testimonial'].delete_testimonial(testimonial_id, tenant_id)
        if not success:
            return jsonify({'error': 'Testimonial not found'}), 404
            
        return jsonify({'message': 'Testimonial deleted successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error deleting testimonial: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Events Endpoints
@public_portal_bp.route("/events", methods=["GET"])
def get_public_events():
    """Get public events."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        upcoming_only = request.args.get('upcoming_only', type=bool, default=True)
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        events, total = services['event'].get_public_events(tenant_id, upcoming_only, page, page_size)
        
        return jsonify({
            'events': events,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting public events: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/events/slug/<slug>", methods=["GET"])
def get_event_by_slug(slug):
    """Get event by slug."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        event = services['event'].get_event_by_slug(slug, tenant_id)
        if not event:
            return jsonify({'error': 'Event not found'}), 404
            
        return jsonify(event)
        
    except Exception as e:
        current_app.logger.error(f"Error getting event by slug: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/events/<uuid:event_id>/register", methods=["POST"])
def register_for_event(event_id):
    """Register for an event."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        registration_data = EventRegistration(**request.json)
        registration_data.event_id = event_id
        
        registration = services['event'].register_for_event(registration_data, tenant_id)
        
        return jsonify(EventRegistrationResponse.from_orm(registration).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error registering for event: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Contact Form Endpoints
@public_portal_bp.route("/contact", methods=["POST"])
def submit_contact_form():
    """Submit contact form."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        contact_data = ContactFormSubmit(**request.json)
        submission = services['contact'].submit_contact_form(contact_data, tenant_id)
        
        return jsonify(ContactFormResponse.from_orm(submission).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error submitting contact form: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/contact/submissions", methods=["GET"])
@jwt_required()
def get_contact_submissions():
    """Get contact form submissions."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        status = request.args.get('status')
        if status:
            status = ContactStatus(status)
            
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        submissions, total = services['contact'].get_contact_submissions(tenant_id, status, page, page_size)
        
        return jsonify({
            'submissions': [ContactFormResponse.from_orm(submission).dict() for submission in submissions],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except ValueError as e:
        return jsonify({'error': f'Invalid status: {str(e)}'}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting contact submissions: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/contact/submissions/<uuid:submission_id>/status", methods=["PUT"])
@jwt_required()
def update_submission_status(submission_id):
    """Update contact submission status."""
    try:
        user_id = get_jwt_identity()
        services = get_public_portal_service()
        
        status_data = request.json
        status = ContactStatus(status_data.get('status'))
        notes = status_data.get('notes')
        
        submission = services['contact'].update_submission_status(submission_id, status, user_id, notes)
        
        if not submission:
            return jsonify({'error': 'Submission not found'}), 404
            
        return jsonify(ContactFormResponse.from_orm(submission).dict())
        
    except ValueError as e:
        return jsonify({'error': f'Invalid status: {str(e)}'}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating submission status: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Lead Management Endpoints
@public_portal_bp.route("/leads", methods=["POST"])
def create_lead():
    """Create new lead."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        lead_data = LeadCreate(**request.json)
        lead = services['lead'].create_lead(lead_data, tenant_id)
        
        return jsonify(LeadResponse.from_orm(lead).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error creating lead: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/leads", methods=["GET"])
@jwt_required()
def get_leads():
    """Get leads with filters."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        status = request.args.get('status')
        if status:
            status = LeadStatus(status)
            
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        leads, total = services['lead'].get_leads(tenant_id, status, page, page_size)
        
        return jsonify({
            'leads': [LeadResponse.from_orm(lead).dict() for lead in leads],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except ValueError as e:
        return jsonify({'error': f'Invalid status: {str(e)}'}), 400
    except Exception as e:
        current_app.logger.error(f"Error getting leads: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/leads/<uuid:lead_id>", methods=["PUT"])
@jwt_required()
def update_lead(lead_id):
    """Update lead."""
    try:
        services = get_public_portal_service()
        
        update_data = LeadUpdate(**request.json)
        lead = services['lead'].update_lead(lead_id, update_data.dict())
        
        if not lead:
            return jsonify({'error': 'Lead not found'}), 404
            
        return jsonify(LeadResponse.from_orm(lead).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error updating lead: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Newsletter Endpoints
@public_portal_bp.route("/newsletter/subscribe", methods=["POST"])
def subscribe_newsletter():
    """Subscribe to newsletter."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        subscription_data = NewsletterSubscription(**request.json)
        subscription = services['newsletter'].subscribe_newsletter(subscription_data, tenant_id)
        
        return jsonify(NewsletterSubscriptionResponse.from_orm(subscription).dict()), 201
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except ServiceValidationError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        current_app.logger.error(f"Error subscribing to newsletter: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/newsletter/unsubscribe", methods=["POST"])
def unsubscribe_newsletter():
    """Unsubscribe from newsletter."""
    try:
        services = get_public_portal_service()
        
        email = request.json.get('email')
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        
        if not email:
            return jsonify({'error': 'Email is required'}), 400
            
        success = services['newsletter'].unsubscribe_newsletter(email, tenant_id)
        if not success:
            return jsonify({'error': 'Subscription not found'}), 404
            
        return jsonify({'message': 'Successfully unsubscribed from newsletter'})
        
    except Exception as e:
        current_app.logger.error(f"Error unsubscribing from newsletter: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/newsletter/subscribers", methods=["GET"])
@jwt_required()
def get_newsletter_subscribers():
    """Get newsletter subscribers."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        active_only = request.args.get('active_only', type=bool, default=True)
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        subscribers, total = services['newsletter'].get_subscribers(tenant_id, active_only, page, page_size)
        
        return jsonify({
            'subscribers': [NewsletterSubscriptionResponse.from_orm(subscriber).dict() for subscriber in subscribers],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': total,
                'pages': (total + page_size - 1) // page_size
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Error getting newsletter subscribers: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Search Endpoints
@public_portal_bp.route("/search", methods=["GET"])
def public_search():
    """Search public site content."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        search_data = {
            'query': request.args.get('query', ''),
            'search_type': request.args.get('search_type', 'all'),
            'page': int(request.args.get('page', 1)),
            'page_size': int(request.args.get('page_size', 20))
        }
        
        search_request = PublicSearchRequest(**search_data)
        search_results = services['search'].search_public_content(search_request, tenant_id)
        
        return jsonify(PublicSearchResponse.from_orm(search_results).dict())
        
    except ValidationError as e:
        return jsonify({'error': 'Validation error', 'details': e.messages}), 400
    except Exception as e:
        current_app.logger.error(f"Error performing public search: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Analytics Endpoints
@public_portal_bp.route("/analytics/site", methods=["GET"])
@jwt_required()
def get_site_analytics():
    """Get site analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        period_start = request.args.get('period_start')
        period_end = request.args.get('period_end')
        
        if not period_start or not period_end:
            return jsonify({'error': 'period_start and period_end are required'}), 400
            
        analytics = services['combined'].get_site_analytics(tenant_id, period_start, period_end)
        
        return jsonify(SiteAnalytics.from_orm(analytics).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting site analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/analytics/leads", methods=["GET"])
@jwt_required()
def get_lead_analytics():
    """Get lead analytics."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        period_start = request.args.get('period_start')
        period_end = request.args.get('period_end')
        
        if not period_start or not period_end:
            return jsonify({'error': 'period_start and period_end are required'}), 400
            
        analytics = services['lead'].get_lead_analytics(tenant_id, period_start, period_end)
        
        return jsonify(LeadAnalytics.from_orm(analytics).dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting lead analytics: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def get_portal_dashboard():
    """Get public portal dashboard summary."""
    try:
        tenant_id = get_current_tenant_id()
        services = get_public_portal_service()
        
        dashboard = services['combined'].get_dashboard_summary(tenant_id)
        
        return jsonify(dashboard)
        
    except Exception as e:
        current_app.logger.error(f"Error getting portal dashboard: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


# Utility Endpoints
@public_portal_bp.route("/settings", methods=["GET"])
@jwt_required()
def get_portal_settings():
    """Get public portal settings."""
    try:
        tenant_id = get_current_tenant_id()
        # Implementation would get settings from database
        settings = PublicPortalSettings(
            site_title="SolMaior Education Platform",
            site_description="Quality education for everyone",
            site_url="https://solmaior.example.com",
            contact_email="contact@solmaior.example.com",
            primary_color="#007bff"
        )
        
        return jsonify(settings.dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting portal settings: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/settings", methods=["PUT"])
@jwt_required()
def update_portal_settings():
    """Update public portal settings."""
    try:
        tenant_id = get_current_tenant_id()
        # Implementation would update settings in database
        settings_data = request.json
        
        return jsonify({'message': 'Settings updated successfully'})
        
    except Exception as e:
        current_app.logger.error(f"Error updating portal settings: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@public_portal_bp.route("/menu", methods=["GET"])
def get_navigation_menu():
    """Get navigation menu."""
    try:
        tenant_id = get_current_tenant_id()  # Would need adaptation for public access
        services = get_public_portal_service()
        
        menu_pages = services['page'].get_menu_pages(tenant_id)
        
        # Build menu structure
        menu_items = [
            MenuItem(
                id=str(page.id),
                label=page.title,
                url=f"/{page.slug}",
                order=page.menu_order
            )
            for page in menu_pages
        ]
        
        menu = NavigationMenu(
            id=str(uuid.uuid4()),
            name="main",
            location="header",
            items=menu_items
        )
        
        return jsonify(menu.dict())
        
    except Exception as e:
        current_app.logger.error(f"Error getting navigation menu: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


__all__ = ["public_portal_bp"]
