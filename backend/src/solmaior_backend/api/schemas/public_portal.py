"""Public Portal module schemas following SolMaior SPEC."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field, validator


class PageType(str, Enum):
    """Public page types."""
    HOME = "home"
    ABOUT = "about"
    COURSES = "courses"
    PRICING = "pricing"
    CONTACT = "contact"
    BLOG = "blog"
    FAQ = "faq"
    TESTIMONIALS = "testimonials"
    GALLERY = "gallery"
    EVENTS = "events"
    ADMISSIONS = "admissions"
    LOGIN = "login"
    REGISTER = "register"


class ContentType(str, Enum):
    """Content types for public pages."""
    TEXT = "text"
    HTML = "html"
    MARKDOWN = "markdown"
    IMAGE = "image"
    VIDEO = "video"
    GALLERY = "gallery"
    FORM = "form"
    TESTIMONIAL = "testimonial"
    FAQ_ITEM = "faq_item"


class ContactStatus(str, Enum):
    """Contact form status."""
    PENDING = "pending"
    PROCESSING = "processing"
    RESPONDED = "responded"
    CLOSED = "closed"
    SPAM = "spam"


class LeadStatus(str, Enum):
    """Lead status for potential students."""
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    LOST = "lost"


# Public Page Schemas
class PublicPageBase(BaseModel):
    """Base public page schema."""
    title: str = Field(..., min_length=1, max_length=200)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    meta_title: Optional[str] = Field(None, max_length=200)
    meta_description: Optional[str] = Field(None, max_length=300)
    page_type: PageType
    is_published: bool = False
    show_in_menu: bool = True
    menu_order: int = 0
    template: Optional[str] = Field(None, max_length=50)
    custom_css: Optional[str] = None
    custom_js: Optional[str] = None
    seo_keywords: Optional[List[str]] = Field(default_factory=list)
    published_at: Optional[datetime] = None


class PublicPageCreate(PublicPageBase):
    """Schema for creating public pages."""
    content: Dict[str, Any] = Field(default_factory=dict)
    featured_image: Optional[uuid.UUID] = None


class PublicPageUpdate(BaseModel):
    """Schema for updating public pages."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    meta_title: Optional[str] = Field(None, max_length=200)
    meta_description: Optional[str] = Field(None, max_length=300)
    page_type: Optional[PageType] = None
    is_published: Optional[bool] = None
    show_in_menu: Optional[bool] = None
    menu_order: Optional[int] = None
    template: Optional[str] = Field(None, max_length=50)
    custom_css: Optional[str] = None
    custom_js: Optional[str] = None
    seo_keywords: Optional[List[str]] = None
    content: Optional[Dict[str, Any]] = None
    featured_image: Optional[uuid.UUID] = None
    published_at: Optional[datetime] = None


class PublicPageResponse(PublicPageBase):
    """Schema for public page response."""
    id: uuid.UUID
    school_id: uuid.UUID
    content: Dict[str, Any]
    featured_image: Optional[uuid.UUID]
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    view_count: int = 0
    last_viewed: Optional[datetime] = None

    class Config:
        from_attributes = True


# Content Block Schemas
class ContentBlockBase(BaseModel):
    """Base content block schema."""
    block_type: ContentType
    content: Dict[str, Any]
    order: int = 0
    is_visible: bool = True
    custom_classes: Optional[str] = Field(None, max_length=200)
    custom_id: Optional[str] = Field(None, max_length=100)


class ContentBlockCreate(ContentBlockBase):
    """Schema for creating content blocks."""
    page_id: uuid.UUID


class ContentBlockUpdate(BaseModel):
    """Schema for updating content blocks."""
    block_type: Optional[ContentType] = None
    content: Optional[Dict[str, Any]] = None
    order: Optional[int] = None
    is_visible: Optional[bool] = None
    custom_classes: Optional[str] = Field(None, max_length=200)
    custom_id: Optional[str] = Field(None, max_length=100)


class ContentBlockResponse(ContentBlockBase):
    """Schema for content block response."""
    id: uuid.UUID
    page_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Course Display Schemas
class PublicCourse(BaseModel):
    """Public course information."""
    id: uuid.UUID
    name: str
    description: str
    short_description: str
    category: str
    level: str
    duration: int  # in hours
    price: Decimal
    currency: str = "BRL"
    image_url: Optional[str]
    instructor_name: str
    instructor_image: Optional[str]
    rating: Optional[Decimal]
    review_count: int = 0
    enrollment_count: int = 0
    is_featured: bool = False
    tags: List[str] = Field(default_factory=list)
    start_date: Optional[date]
    end_date: Optional[date]
    schedule: Optional[str]
    prerequisites: List[str] = Field(default_factory=list)
    learning_objectives: List[str] = Field(default_factory=list)

    class Config:
        from_attributes = True


class CourseFilter(BaseModel):
    """Course filter options."""
    category: Optional[str] = None
    level: Optional[str] = None
    price_min: Optional[Decimal] = None
    price_max: Optional[Decimal] = None
    duration_min: Optional[int] = None
    duration_max: Optional[int] = None
    start_date_from: Optional[date] = None
    start_date_to: Optional[date] = None
    tags: Optional[List[str]] = None
    instructor: Optional[str] = None
    featured_only: bool = False
    available_only: bool = True


# Testimonial Schemas
class TestimonialBase(BaseModel):
    """Base testimonial schema."""
    student_name: str = Field(..., min_length=1, max_length=100)
    testimonial_text: str = Field(..., min_length=1, max_length=1000)
    rating: int = Field(..., ge=1, le=5)
    course_name: Optional[str] = Field(None, max_length=200)
    graduation_year: Optional[int] = None
    is_featured: bool = False
    is_verified: bool = False
    social_media_url: Optional[str] = None
    occupation: Optional[str] = Field(None, max_length=100)


class TestimonialCreate(TestimonialBase):
    """Schema for creating testimonials."""
    photo_id: Optional[uuid.UUID] = None


class TestimonialUpdate(BaseModel):
    """Schema for updating testimonials."""
    student_name: Optional[str] = Field(None, min_length=1, max_length=100)
    testimonial_text: Optional[str] = Field(None, min_length=1, max_length=1000)
    rating: Optional[int] = Field(None, ge=1, le=5)
    course_name: Optional[str] = Field(None, max_length=200)
    graduation_year: Optional[int] = None
    is_featured: Optional[bool] = None
    is_verified: Optional[bool] = None
    social_media_url: Optional[str] = None
    occupation: Optional[str] = Field(None, max_length=100)
    photo_id: Optional[uuid.UUID] = None


class TestimonialResponse(TestimonialBase):
    """Schema for testimonial response."""
    id: uuid.UUID
    school_id: uuid.UUID
    photo_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    display_order: int = 0

    class Config:
        from_attributes = True


# Event Schemas
class PublicEvent(BaseModel):
    """Public event information."""
    id: uuid.UUID
    title: str
    description: str
    short_description: str
    event_type: str
    start_datetime: datetime
    end_datetime: datetime
    location: str
    is_online: bool = False
    max_attendees: Optional[int]
    current_attendees: int = 0
    price: Decimal
    currency: str = "BRL"
    image_url: Optional[str]
    tags: List[str] = Field(default_factory=list)
    speaker_names: List[str] = Field(default_factory=list)
    registration_required: bool = True
    registration_deadline: Optional[datetime]
    is_featured: bool = False

    class Config:
        from_attributes = True


class EventRegistration(BaseModel):
    """Event registration schema."""
    event_id: uuid.UUID
    attendee_name: str = Field(..., min_length=1, max_length=100)
    attendee_email: str = Field(..., min_length=1, max_length=200)
    attendee_phone: Optional[str] = Field(None, max_length=20)
    additional_info: Optional[str] = Field(None, max_length=500)
    agree_to_terms: bool = True


class EventRegistrationResponse(BaseModel):
    """Event registration response."""
    id: uuid.UUID
    event_id: uuid.UUID
    registration_number: str
    attendee_name: str
    attendee_email: str
    registered_at: datetime
    status: str = "confirmed"
    qr_code_url: Optional[str]

    class Config:
        from_attributes = True


# Contact Form Schemas
class ContactFormBase(BaseModel):
    """Base contact form schema."""
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=1, max_length=200)
    phone: Optional[str] = Field(None, max_length=20)
    subject: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=2000)
    preferred_contact: str = "email"  # email, phone, both
    how_heard: Optional[str] = Field(None, max_length=100)


class ContactFormSubmit(ContactFormBase):
    """Schema for submitting contact forms."""
    captcha_token: Optional[str] = None
    newsletter_subscribe: bool = False


class ContactFormResponse(ContactFormBase):
    """Schema for contact form response."""
    id: uuid.UUID
    school_id: uuid.UUID
    status: ContactStatus
    assigned_to: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    responded_at: Optional[datetime]
    responded_by: Optional[uuid.UUID]
    notes: Optional[str]
    newsletter_subscribe: bool

    class Config:
        from_attributes = True


# Lead Management Schemas
class LeadBase(BaseModel):
    """Base lead schema."""
    name: str = Field(..., min_length=1, max_length=100)
    email: str = Field(..., min_length=1, max_length=200)
    phone: Optional[str] = Field(None, max_length=20)
    age: Optional[int] = Field(None, ge=16, le=100)
    education_level: Optional[str] = Field(None, max_length=100)
    interests: List[str] = Field(default_factory=list)
    preferred_course: Optional[str] = Field(None, max_length=200)
    availability: Optional[str] = Field(None, max_length=100)
    budget_range: Optional[str] = Field(None, max_length=100)
    start_date_preference: Optional[str] = Field(None, max_length=100)
    how_heard: Optional[str] = Field(None, max_length=100)
    message: Optional[str] = Field(None, max_length=1000)


class LeadCreate(LeadBase):
    """Schema for creating leads."""
    source: str = "website"  # website, social_media, referral, event, other


class LeadUpdate(BaseModel):
    """Schema for updating leads."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = Field(None, min_length=1, max_length=200)
    phone: Optional[str] = Field(None, max_length=20)
    age: Optional[int] = Field(None, ge=16, le=100)
    education_level: Optional[str] = Field(None, max_length=100)
    interests: Optional[List[str]] = None
    preferred_course: Optional[str] = Field(None, max_length=200)
    availability: Optional[str] = Field(None, max_length=100)
    budget_range: Optional[str] = Field(None, max_length=100)
    start_date_preference: Optional[str] = Field(None, max_length=100)
    status: Optional[LeadStatus] = None
    assigned_to: Optional[uuid.UUID] = None
    notes: Optional[str] = Field(None, max_length=1000)


class LeadResponse(LeadBase):
    """Schema for lead response."""
    id: uuid.UUID
    school_id: uuid.UUID
    source: str
    status: LeadStatus
    assigned_to: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    last_contacted: Optional[datetime]
    conversion_date: Optional[datetime]
    notes: Optional[str]

    class Config:
        from_attributes = True


# Newsletter Schemas
class NewsletterSubscription(BaseModel):
    """Newsletter subscription schema."""
    email: str = Field(..., min_length=1, max_length=200)
    name: Optional[str] = Field(None, max_length=100)
    interests: List[str] = Field(default_factory=list)
    frequency: str = "weekly"  # daily, weekly, monthly
    is_active: bool = True


class NewsletterSubscriptionResponse(BaseModel):
    """Newsletter subscription response."""
    id: uuid.UUID
    school_id: uuid.UUID
    email: str
    name: Optional[str]
    interests: List[str]
    frequency: str
    is_active: bool
    subscribed_at: datetime
    unsubscribed_at: Optional[datetime]
    last_email_sent: Optional[datetime]

    class Config:
        from_attributes = True


# FAQ Schemas
class FAQItem(BaseModel):
    """FAQ item schema."""
    question: str = Field(..., min_length=1, max_length=500)
    answer: str = Field(..., min_length=1, max_length=2000)
    category: str = Field(..., max_length=100)
    order: int = 0
    is_featured: bool = False
    helpful_count: int = 0
    not_helpful_count: int = 0


class FAQItemCreate(FAQItem):
    """Schema for creating FAQ items."""
    pass


class FAQItemUpdate(BaseModel):
    """Schema for updating FAQ items."""
    question: Optional[str] = Field(None, min_length=1, max_length=500)
    answer: Optional[str] = Field(None, min_length=1, max_length=2000)
    category: Optional[str] = Field(None, max_length=100)
    order: Optional[int] = None
    is_featured: Optional[bool] = None


class FAQItemResponse(FAQItem):
    """Schema for FAQ item response."""
    id: uuid.UUID
    school_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Blog Schemas
class BlogPostBase(BaseModel):
    """Base blog post schema."""
    title: str = Field(..., min_length=1, max_length=200)
    slug: str = Field(..., min_length=1, max_length=100)
    excerpt: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    author_name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., max_length=100)
    tags: List[str] = Field(default_factory=list)
    featured_image: Optional[uuid.UUID] = None
    is_published: bool = False
    is_featured: bool = False
    meta_title: Optional[str] = Field(None, max_length=200)
    meta_description: Optional[str] = Field(None, max_length=300)
    published_at: Optional[datetime] = None


class BlogPostCreate(BlogPostBase):
    """Schema for creating blog posts."""
    pass


class BlogPostUpdate(BaseModel):
    """Schema for updating blog posts."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    excerpt: Optional[str] = Field(None, min_length=1, max_length=500)
    content: Optional[str] = Field(None, min_length=1)
    author_name: Optional[str] = Field(None, min_length=1, max_length=100)
    category: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    featured_image: Optional[uuid.UUID] = None
    is_published: Optional[bool] = None
    is_featured: Optional[bool] = None
    meta_title: Optional[str] = Field(None, max_length=200)
    meta_description: Optional[str] = Field(None, max_length=300)
    published_at: Optional[datetime] = None


class BlogPostResponse(BlogPostBase):
    """Schema for blog post response."""
    id: uuid.UUID
    school_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    view_count: int = 0
    read_time: int  # estimated reading time in minutes

    class Config:
        from_attributes = True


# Analytics Schemas
class PageAnalytics(BaseModel):
    """Page analytics data."""
    page_id: uuid.UUID
    page_title: str
    total_views: int
    unique_visitors: int
    average_time_on_page: float  # in seconds
    bounce_rate: Decimal
    traffic_sources: Dict[str, int]  # source -> count
    device_breakdown: Dict[str, int]  # device -> count
    date_range: Dict[str, date]  # {from, to}


class LeadAnalytics(BaseModel):
    """Lead analytics data."""
    total_leads: int
    new_leads: int  # this period
    conversion_rate: Decimal
    leads_by_source: Dict[str, int]
    leads_by_status: Dict[str, int]
    leads_by_course: Dict[str, int]
    average_conversion_time: float  # in days


class SiteAnalytics(BaseModel):
    """Overall site analytics."""
    total_visitors: int
    unique_visitors: int
    page_views: int
    average_session_duration: float  # in seconds
    bounce_rate: Decimal
    top_pages: List[Dict[str, Any]]  # page_id, views, title
    traffic_sources: Dict[str, int]
    device_breakdown: Dict[str, int]
    conversion_funnel: Dict[str, int]  # stage -> count


# Search and Filter Schemas
class PublicSearchRequest(BaseModel):
    """Public site search request."""
    query: str = Field(..., min_length=1, max_length=200)
    search_type: str = "all"  # all, courses, blog, pages, events
    filters: Optional[Dict[str, Any]] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)


class SearchResult(BaseModel):
    """Search result item."""
    id: uuid.UUID
    title: str
    description: str
    url: str
    type: str  # page, course, blog, event
    relevance_score: float
    highlighted_content: Optional[str]


class PublicSearchResponse(BaseModel):
    """Public search response."""
    query: str
    total_results: int
    results: List[SearchResult]
    suggestions: List[str]
    search_time_ms: int


# Menu and Navigation Schemas
class MenuItem(BaseModel):
    """Menu item schema."""
    id: uuid.UUID
    label: str
    url: str
    order: int = 0
    parent_id: Optional[uuid.UUID] = None
    is_active: bool = True
    target: str = "_self"  # _self, _blank
    css_class: Optional[str] = None
    children: List[MenuItem] = Field(default_factory=list)


class NavigationMenu(BaseModel):
    """Navigation menu schema."""
    id: uuid.UUID
    name: str
    location: str  # header, footer, sidebar
    items: List[MenuItem]
    is_active: bool = True


# Settings Schemas
class PublicPortalSettings(BaseModel):
    """Public portal settings."""
    site_title: str
    site_description: str
    site_url: str
    logo_url: Optional[str]
    favicon_url: Optional[str]
    primary_color: str = "#007bff"
    secondary_color: str = "#6c757d"
    contact_email: str
    contact_phone: Optional[str]
    contact_address: Optional[str]
    social_media: Dict[str, str] = Field(default_factory=dict)  # platform -> url
    google_analytics_id: Optional[str]
    facebook_pixel_id: Optional[str]
    google_maps_api_key: Optional[str]
    recaptcha_site_key: Optional[str]
    maintenance_mode: bool = False
    maintenance_message: Optional[str]


class SEOSettings(BaseModel):
    """SEO settings."""
    default_meta_title: str
    default_meta_description: str
    default_keywords: List[str] = Field(default_factory=list)
    og_image: Optional[str]
    twitter_card: str = "summary_large_image"
    json_ld_enabled: bool = True
    sitemap_enabled: bool = True
    robots_txt_content: Optional[str]


# Template Schemas
class PageTemplate(BaseModel):
    """Page template schema."""
    id: uuid.UUID
    name: str
    description: str
    template_type: str  # page, post, course
    html_content: str
    css_content: Optional[str]
    js_content: Optional[str]
    variables: List[str] = Field(default_factory=list)
    is_default: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TemplateCreate(BaseModel):
    """Schema for creating page templates."""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=500)
    template_type: str = Field(..., max_length=50)
    html_content: str = Field(..., min_length=1)
    css_content: Optional[str] = None
    js_content: Optional[str] = None
    variables: List[str] = Field(default_factory=list)
    is_default: bool = False
