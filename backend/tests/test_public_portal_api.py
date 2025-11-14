"""Tests for Public Portal API endpoints."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from flask import Flask

from solmaior_backend.api.public_portal import public_portal_bp
from solmaior_backend.api.schemas.public_portal import (
    PublicPageCreate, PublicPageUpdate, ContentBlockCreate,
    TestimonialCreate, PublicEvent, EventRegistration,
    ContactFormSubmit, LeadCreate, NewsletterSubscription,
    PublicSearchRequest
)
from solmaior_backend.services.public_portal import (
    PublicPageService, ContentBlockService, TestimonialService,
    PublicEventService, ContactFormService, LeadService,
    NewsletterService, PublicSearchService
)


@pytest.fixture
def public_portal_app():
    """Create Flask app with public portal blueprint."""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.register_blueprint(public_portal_bp)
    return app


@pytest.fixture
def public_portal_client(public_portal_app):
    """Create test client for public portal API."""
    return public_portal_app.test_client()


@pytest.fixture
def mock_public_portal_services():
    """Mock public portal services."""
    with patch('solmaior_backend.api.public_portal.get_public_portal_service') as mock_get:
        mock_services = {
            'page': Mock(spec=PublicPageService),
            'content_block': Mock(spec=ContentBlockService),
            'testimonial': Mock(spec=TestimonialService),
            'event': Mock(spec=PublicEventService),
            'contact': Mock(spec=ContactFormService),
            'lead': Mock(spec=LeadService),
            'newsletter': Mock(spec=NewsletterService),
            'search': Mock(spec=PublicSearchService),
            'combined': Mock()
        }
        mock_get.return_value = mock_services
        yield mock_services


class TestPublicPagesAPI:
    """Test public pages API endpoints."""
    
    def test_create_public_page_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public page creation."""
        # Setup
        page_data = {
            'title': 'About Us',
            'slug': 'about-us',
            'content': '<h1>About Our School</h1><p>We provide quality music education.</p>',
            'page_type': 'about',
            'meta_title': 'About Us - Music School',
            'meta_description': 'Learn about our music school and programs',
            'show_in_menu': True,
            'menu_order': 2
        }
        
        mock_page = Mock()
        mock_page.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_page.title = page_data['title']
        mock_page.slug = page_data['slug']
        mock_page.content = page_data['content']
        mock_page.page_type = page_data['page_type']
        mock_page.is_published = False
        mock_page.created_at = datetime.utcnow()
        
        mock_public_portal_services['page'].create_page.return_value = mock_page
        
        # Execute
        response = public_portal_client.post(
            '/api/public/pages',
            json=page_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['title'] == page_data['title']
        assert data['slug'] == page_data['slug']
        assert data['page_type'] == page_data['page_type']
        
        mock_public_portal_services['page'].create_page.assert_called_once()
    
    def test_get_public_pages_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public pages retrieval."""
        # Setup
        mock_pages = [Mock(), Mock()]
        for i, page in enumerate(mock_pages):
            page.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            page.title = f'Page {i}'
            page.slug = f'page-{i}'
            page.page_type = 'custom'
            page.is_published = True
            page.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_public_portal_services['page'].get_published_pages.return_value = mock_pages
        
        # Execute
        response = public_portal_client.get(
            '/api/public/pages',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['pages']) == 2
        
        mock_public_portal_services['page'].get_published_pages.assert_called_once()
    
    def test_get_public_page_by_slug_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public page retrieval by slug."""
        # Setup
        slug = 'about-us'
        mock_page = Mock()
        mock_page.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_page.title = 'About Us'
        mock_page.slug = slug
        mock_page.content = '<h1>About Us</h1>'
        mock_page.page_type = 'about'
        mock_page.is_published = True
        mock_page.created_at = datetime.utcnow()
        
        mock_public_portal_services['page'].get_page_by_slug.return_value = mock_page
        
        # Execute
        response = public_portal_client.get(
            f'/api/public/pages/slug/{slug}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['slug'] == slug
        assert data['title'] == 'About Us'
        
        mock_public_portal_services['page'].get_page_by_slug.assert_called_once_with(slug)
    
    def test_update_public_page_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public page update."""
        # Setup
        page_id = '123e4567-e89b-12d3-a456-426614174000'
        update_data = {
            'title': 'Updated About Us',
            'content': '<h1>Updated Content</h1>',
            'is_published': True
        }
        
        mock_page = Mock()
        mock_page.id = page_id
        mock_page.title = update_data['title']
        mock_page.content = update_data['content']
        mock_page.is_published = update_data['is_published']
        mock_page.updated_at = datetime.utcnow()
        
        mock_public_portal_services['page'].update_page.return_value = mock_page
        
        # Execute
        response = public_portal_client.put(
            f'/api/public/pages/{page_id}',
            json=update_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['title'] == update_data['title']
        assert data['is_published'] == update_data['is_published']
        
        mock_public_portal_services['page'].update_page.assert_called_once()


class TestContentBlocksAPI:
    """Test content blocks API endpoints."""
    
    def test_create_content_block_success(self, public_portal_client, mock_public_portal_services):
        """Test successful content block creation."""
        # Setup
        page_id = '123e4567-e89b-12d3-a456-426614174000'
        block_data = {
            'block_type': 'text',
            'title': 'Welcome Section',
            'content': '<p>Welcome to our music school!</p>',
            'order_index': 1,
            'column_span': 12
        }
        
        mock_block = Mock()
        mock_block.id = '123e4567-e89b-12d3-a456-426614174001'
        mock_block.page_id = page_id
        mock_block.block_type = block_data['block_type']
        mock_block.title = block_data['title']
        mock_block.content = block_data['content']
        mock_block.order_index = block_data['order_index']
        mock_block.created_at = datetime.utcnow()
        
        mock_public_portal_services['content_block'].create_content_block.return_value = mock_block
        
        # Execute
        response = public_portal_client.post(
            f'/api/public/pages/{page_id}/blocks',
            json=block_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['block_type'] == block_data['block_type']
        assert data['title'] == block_data['title']
        assert data['page_id'] == page_id
        
        mock_public_portal_services['content_block'].create_content_block.assert_called_once()
    
    def test_get_page_content_blocks_success(self, public_portal_client, mock_public_portal_services):
        """Test successful page content blocks retrieval."""
        # Setup
        page_id = '123e4567-e89b-12d3-a456-426614174000'
        mock_blocks = [Mock(), Mock()]
        for i, block in enumerate(mock_blocks):
            block.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            block.page_id = page_id
            block.block_type = 'text'
            block.title = f'Block {i}'
            block.content = f'Content {i}'
            block.order_index = i
            block.created_at = datetime.utcnow()
        
        mock_public_portal_services['content_block'].get_page_content_blocks.return_value = mock_blocks
        
        # Execute
        response = public_portal_client.get(
            f'/api/public/pages/{page_id}/blocks',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['content_blocks']) == 2
        
        mock_public_portal_services['content_block'].get_page_content_blocks.assert_called_once_with(page_id)


class TestTestimonialsAPI:
    """Test testimonials API endpoints."""
    
    def test_create_testimonial_success(self, public_portal_client, mock_public_portal_services):
        """Test successful testimonial creation."""
        # Setup
        testimonial_data = {
            'customer_name': 'John Doe',
            'customer_email': 'john@example.com',
            'customer_role': 'Parent',
            'testimonial_text': 'Excellent music school! My child loves the lessons.',
            'rating': 5
        }
        
        mock_testimonial = Mock()
        mock_testimonial.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_testimonial.customer_name = testimonial_data['customer_name']
        mock_testimonial.customer_email = testimonial_data['customer_email']
        mock_testimonial.testimonial_text = testimonial_data['testimonial_text']
        mock_testimonial.rating = testimonial_data['rating']
        mock_testimonial.is_published = False
        mock_testimonial.created_at = datetime.utcnow()
        
        mock_public_portal_services['testimonial'].create_testimonial.return_value = mock_testimonial
        
        # Execute
        response = public_portal_client.post(
            '/api/public/testimonials',
            json=testimonial_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['customer_name'] == testimonial_data['customer_name']
        assert data['rating'] == testimonial_data['rating']
        
        mock_public_portal_services['testimonial'].create_testimonial.assert_called_once()
    
    def test_get_testimonials_success(self, public_portal_client, mock_public_portal_services):
        """Test successful testimonials retrieval."""
        # Setup
        mock_testimonials = [Mock(), Mock()]
        for i, testimonial in enumerate(mock_testimonials):
            testimonial.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            testimonial.customer_name = f'Customer {i}'
            testimonial.testimonial_text = f'Testimonial {i}'
            testimonial.rating = 5
            testimonial.is_published = True
            testimonial.is_featured = i == 0
            testimonial.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_public_portal_services['testimonial'].get_testimonials.return_value = mock_testimonials
        
        # Execute
        response = public_portal_client.get(
            '/api/public/testimonials',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['testimonials']) == 2
        
        mock_public_portal_services['testimonial'].get_testimonials.assert_called_once()


class TestEventsAPI:
    """Test events API endpoints."""
    
    def test_get_public_events_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public events retrieval."""
        # Setup
        mock_events = [
            {
                'id': '123e4567-e89b-12d3-a456-426614174000',
                'title': 'Music Workshop',
                'slug': 'music-workshop',
                'description': 'Learn music fundamentals',
                'start_date': '2024-02-15T10:00:00Z',
                'end_date': '2024-02-15T12:00:00Z',
                'is_free': True,
                'is_published': True
            },
            {
                'id': '123e4567-e89b-12d3-a456-426614174001',
                'title': 'Concert Night',
                'slug': 'concert-night',
                'description': 'Student performance concert',
                'start_date': '2024-03-20T19:00:00Z',
                'end_date': '2024-03-20T21:00:00Z',
                'is_free': False,
                'price': '50.00',
                'is_published': True
            }
        ]
        
        mock_public_portal_services['event'].get_public_events.return_value = (mock_events, 2)
        
        # Execute
        response = public_portal_client.get(
            '/api/public/events',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['events']) == 2
        assert data['pagination']['total'] == 2
        
        mock_public_portal_services['event'].get_public_events.assert_called_once()
    
    def test_register_for_event_success(self, public_portal_client, mock_public_portal_services):
        """Test successful event registration."""
        # Setup
        event_id = '123e4567-e89b-12d3-a456-426614174000'
        registration_data = {
            'first_name': 'Jane',
            'last_name': 'Smith',
            'email': 'jane@example.com',
            'phone': '+1234567890'
        }
        
        mock_registration = Mock()
        mock_registration.id = '123e4567-e89b-12d3-a456-426614174002'
        mock_registration.event_id = event_id
        mock_registration.first_name = registration_data['first_name']
        mock_registration.last_name = registration_data['last_name']
        mock_registration.email = registration_data['email']
        mock_registration.status = 'registered'
        mock_registration.registration_date = datetime.utcnow()
        
        mock_public_portal_services['event'].register_for_event.return_value = mock_registration
        
        # Execute
        response = public_portal_client.post(
            f'/api/public/events/{event_id}/register',
            json=registration_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['event_id'] == event_id
        assert data['first_name'] == registration_data['first_name']
        assert data['status'] == 'registered'
        
        mock_public_portal_services['event'].register_for_event.assert_called_once()


class TestContactFormAPI:
    """Test contact form API endpoints."""
    
    def test_submit_contact_form_success(self, public_portal_client, mock_public_portal_services):
        """Test successful contact form submission."""
        # Setup
        contact_data = {
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'john@example.com',
            'phone': '+1234567890',
            'subject': 'Information Request',
            'message': 'I would like to know more about your music programs.',
            'contact_reason': 'general'
        }
        
        mock_submission = Mock()
        mock_submission.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_submission.first_name = contact_data['first_name']
        mock_submission.last_name = contact_data['last_name']
        mock_submission.email = contact_data['email']
        mock_submission.subject = contact_data['subject']
        mock_submission.message = contact_data['message']
        mock_submission.status = 'new'
        mock_submission.created_at = datetime.utcnow()
        
        mock_public_portal_services['contact'].submit_contact_form.return_value = mock_submission
        
        # Execute
        response = public_portal_client.post(
            '/api/public/contact',
            json=contact_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['first_name'] == contact_data['first_name']
        assert data['subject'] == contact_data['subject']
        assert data['status'] == 'new'
        
        mock_public_portal_services['contact'].submit_contact_form.assert_called_once()
    
    def test_get_contact_submissions_success(self, public_portal_client, mock_public_portal_services):
        """Test successful contact submissions retrieval."""
        # Setup
        mock_submissions = [Mock(), Mock()]
        for i, submission in enumerate(mock_submissions):
            submission.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            submission.first_name = f'Contact {i}'
            submission.email = f'contact{i}@example.com'
            submission.subject = f'Subject {i}'
            submission.status = 'new'
            submission.created_at = datetime.utcnow() - timedelta(hours=i)
        
        mock_public_portal_services['contact'].get_contact_submissions.return_value = (mock_submissions, 2)
        
        # Execute
        response = public_portal_client.get(
            '/api/public/contact/submissions',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['submissions']) == 2
        assert data['pagination']['total'] == 2
        
        mock_public_portal_services['contact'].get_contact_submissions.assert_called_once()


class TestLeadsAPI:
    """Test leads API endpoints."""
    
    def test_create_lead_success(self, public_portal_client, mock_public_portal_services):
        """Test successful lead creation."""
        # Setup
        lead_data = {
            'first_name': 'Sarah',
            'last_name': 'Johnson',
            'email': 'sarah@example.com',
            'phone': '+1234567890',
            'source': 'website',
            'interests': ['piano', 'guitar'],
            'course_interests': ['beginner_piano', 'music_theory']
        }
        
        mock_lead = Mock()
        mock_lead.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_lead.first_name = lead_data['first_name']
        mock_lead.last_name = lead_data['last_name']
        mock_lead.email = lead_data['email']
        mock_lead.source = lead_data['source']
        mock_lead.status = 'new'
        mock_lead.lead_score = 0
        mock_lead.created_at = datetime.utcnow()
        
        mock_public_portal_services['lead'].create_lead.return_value = mock_lead
        
        # Execute
        response = public_portal_client.post(
            '/api/public/leads',
            json=lead_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['first_name'] == lead_data['first_name']
        assert data['source'] == lead_data['source']
        assert data['status'] == 'new'
        
        mock_public_portal_services['lead'].create_lead.assert_called_once()
    
    def test_get_leads_success(self, public_portal_client, mock_public_portal_services):
        """Test successful leads retrieval."""
        # Setup
        mock_leads = [Mock(), Mock()]
        for i, lead in enumerate(mock_leads):
            lead.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            lead.first_name = f'Lead {i}'
            lead.email = f'lead{i}@example.com'
            lead.source = 'website'
            lead.status = 'new'
            lead.lead_score = i * 10
            lead.created_at = datetime.utcnow() - timedelta(days=i)
        
        mock_public_portal_services['lead'].get_leads.return_value = (mock_leads, 2)
        
        # Execute
        response = public_portal_client.get(
            '/api/public/leads',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['leads']) == 2
        assert data['pagination']['total'] == 2
        
        mock_public_portal_services['lead'].get_leads.assert_called_once()


class TestNewsletterAPI:
    """Test newsletter API endpoints."""
    
    def test_subscribe_newsletter_success(self, public_portal_client, mock_public_portal_services):
        """Test successful newsletter subscription."""
        # Setup
        subscription_data = {
            'email': 'newsletter@example.com',
            'first_name': 'Mike',
            'last_name': 'Wilson',
            'interests': ['music_education', 'events']
        }
        
        mock_subscription = Mock()
        mock_subscription.id = '123e4567-e89b-12d3-a456-426614174000'
        mock_subscription.email = subscription_data['email']
        mock_subscription.first_name = subscription_data['first_name']
        mock_subscription.is_active = True
        mock_subscription.subscription_date = datetime.utcnow()
        
        mock_public_portal_services['newsletter'].subscribe_newsletter.return_value = mock_subscription
        
        # Execute
        response = public_portal_client.post(
            '/api/public/newsletter/subscribe',
            json=subscription_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 201
        data = response.get_json()
        assert data['email'] == subscription_data['email']
        assert data['is_active'] == True
        
        mock_public_portal_services['newsletter'].subscribe_newsletter.assert_called_once()
    
    def test_get_newsletter_subscribers_success(self, public_portal_client, mock_public_portal_services):
        """Test successful newsletter subscribers retrieval."""
        # Setup
        mock_subscribers = [Mock(), Mock()]
        for i, subscriber in enumerate(mock_subscribers):
            subscriber.id = f'123e4567-e89b-12d3-a456-42661417400{i}'
            subscriber.email = f'subscriber{i}@example.com'
            subscriber.first_name = f'Subscriber {i}'
            subscriber.is_active = True
            subscriber.subscription_date = datetime.utcnow() - timedelta(days=i)
        
        mock_public_portal_services['newsletter'].get_subscribers.return_value = (mock_subscribers, 2)
        
        # Execute
        response = public_portal_client.get(
            '/api/public/newsletter/subscribers',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['subscribers']) == 2
        assert data['pagination']['total'] == 2
        
        mock_public_portal_services['newsletter'].get_subscribers.assert_called_once()


class TestPublicSearchAPI:
    """Test public search API endpoints."""
    
    def test_public_search_success(self, public_portal_client, mock_public_portal_services):
        """Test successful public search."""
        # Setup
        search_results = Mock()
        search_results.query = 'music lessons'
        search_results.total_results = 15
        search_results.pages = [
            {
                'id': '123e4567-e89b-12d3-a456-426614174000',
                'title': 'Music Lessons',
                'type': 'page',
                'url': '/music-lessons',
                'excerpt': 'Learn about our music lessons...'
            }
        ]
        search_results.courses = [
            {
                'id': '123e4567-e89b-12d3-a456-426614174001',
                'title': 'Piano Course',
                'type': 'course',
                'url': '/courses/piano',
                'excerpt': 'Beginner piano course...'
            }
        ]
        search_results.events = []
        search_results.pagination = {
            'page': 1,
            'page_size': 20,
            'total': 15,
            'pages': 1
        }
        
        mock_public_portal_services['search'].search_public_content.return_value = search_results
        
        # Execute
        response = public_portal_client.get(
            '/api/public/search',
            query_string={'query': 'music lessons', 'search_type': 'all'},
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['query'] == 'music lessons'
        assert data['total_results'] == 15
        assert len(data['pages']) == 1
        assert len(data['courses']) == 1
        
        mock_public_portal_services['search'].search_public_content.assert_called_once()


class TestPublicPortalAnalyticsAPI:
    """Test public portal analytics API endpoints."""
    
    def test_get_site_analytics_success(self, public_portal_client, mock_public_portal_services):
        """Test successful site analytics retrieval."""
        # Setup
        mock_analytics = Mock()
        mock_analytics.total_visitors = 10000
        mock_analytics.unique_visitors = 7500
        mock_analytics.page_views = 45000
        mock_analytics.avg_session_duration = 180  # seconds
        mock_analytics.bounce_rate = 0.35
        mock_analytics.top_pages = [
            {'page': '/home', 'views': 15000},
            {'page': '/courses', 'views': 8000}
        ]
        
        mock_public_portal_services['combined'].get_site_analytics.return_value = mock_analytics
        
        # Execute
        response = public_portal_client.get(
            '/api/public/analytics/site',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-01-31'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_visitors'] == 10000
        assert data['unique_visitors'] == 7500
        
        mock_public_portal_services['combined'].get_site_analytics.assert_called_once()
    
    def test_get_lead_analytics_success(self, public_portal_client, mock_public_portal_services):
        """Test successful lead analytics retrieval."""
        # Setup
        mock_analytics = Mock()
        mock_analytics.total_leads = 500
        mock_analytics.new_leads = 120
        mock_analytics.converted_leads = 80
        mock_analytics.conversion_rate = 0.16
        mock_analytics.leads_by_source = {
            'website': 200,
            'social': 150,
            'referral': 100,
            'other': 50
        }
        
        mock_public_portal_services['lead'].get_lead_analytics.return_value = mock_analytics
        
        # Execute
        response = public_portal_client.get(
            '/api/public/analytics/leads',
            query_string={
                'period_start': '2024-01-01',
                'period_end': '2024-01-31'
            },
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data['total_leads'] == 500
        assert data['conversion_rate'] == 0.16
        
        mock_public_portal_services['lead'].get_lead_analytics.assert_called_once()
    
    def test_get_portal_dashboard_success(self, public_portal_client, mock_public_portal_services):
        """Test successful portal dashboard retrieval."""
        # Setup
        mock_dashboard = {
            'pages': {
                'total': 25,
                'published': 20,
                'page_views_this_month': 15000
            },
            'events': {
                'total': 10,
                'upcoming': 3,
                'registrations_this_month': 150
            },
            'leads': {
                'total': 500,
                'new_this_month': 120,
                'conversion_rate': 0.16
            },
            'newsletter': {
                'total_subscribers': 2000,
                'new_subscriptions_this_month': 150,
                'active_subscribers': 1800
            }
        }
        
        mock_public_portal_services['combined'].get_dashboard_summary.return_value = mock_dashboard
        
        # Execute
        response = public_portal_client.get(
            '/api/public/dashboard',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert 'pages' in data
        assert 'events' in data
        assert 'leads' in data
        assert 'newsletter' in data
        
        mock_public_portal_services['combined'].get_dashboard_summary.assert_called_once()


class TestPublicPortalErrors:
    """Test public portal API error handling."""
    
    def test_create_page_validation_error(self, public_portal_client, mock_public_portal_services):
        """Test page creation with validation error."""
        # Setup - invalid data
        page_data = {
            'title': '',  # Empty title should fail validation
            'slug': '',  # Empty slug should fail validation
            'page_type': 'invalid_type',  # Invalid page type
            'content': ''  # Empty content
        }
        
        # Execute
        response = public_portal_client.post(
            '/api/public/pages',
            json=page_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_get_page_not_found(self, public_portal_client, mock_public_portal_services):
        """Test getting non-existent page by slug."""
        # Setup
        slug = 'non-existent-page'
        mock_public_portal_services['page'].get_page_by_slug.return_value = None
        
        # Execute
        response = public_portal_client.get(
            f'/api/public/pages/slug/{slug}',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_event_registration_validation_error(self, public_portal_client, mock_public_portal_services):
        """Test event registration with validation error."""
        # Setup - invalid data
        registration_data = {
            'first_name': '',  # Empty first name
            'last_name': '',  # Empty last name
            'email': 'invalid-email',  # Invalid email format
            'phone': ''  # Empty phone
        }
        
        # Execute
        response = public_portal_client.post(
            '/api/public/events/123e4567-e89b-12d3-a456-426614174000/register',
            json=registration_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_unauthorized_access(self, public_portal_client):
        """Test unauthorized access to public portal endpoints."""
        # Execute
        response = public_portal_client.get('/api/public/pages')
        
        # Assert
        assert response.status_code == 401
    
    def test_service_error_handling(self, public_portal_client, mock_public_portal_services):
        """Test handling of service layer errors."""
        # Setup
        mock_public_portal_services['page'].get_published_pages.side_effect = Exception("Database error")
        
        # Execute
        response = public_portal_client.get(
            '/api/public/pages',
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 500
        data = response.get_json()
        assert 'error' in data
    
    def test_contact_form_submission_validation_error(self, public_portal_client):
        """Test contact form submission with validation error."""
        # Setup - invalid data
        contact_data = {
            'first_name': '',  # Empty first name
            'last_name': '',  # Empty last name
            'email': 'invalid-email',  # Invalid email
            'subject': '',  # Empty subject
            'message': ''  # Empty message
        }
        
        # Execute
        response = public_portal_client.post(
            '/api/public/contact',
            json=contact_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
    
    def test_newsletter_subscription_invalid_email(self, public_portal_client):
        """Test newsletter subscription with invalid email."""
        # Setup - invalid email
        subscription_data = {
            'email': 'invalid-email-format',
            'first_name': 'Test'
        }
        
        # Execute
        response = public_portal_client.post(
            '/api/public/newsletter/subscribe',
            json=subscription_data,
            headers={'Authorization': 'Bearer valid_token'}
        )
        
        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data
