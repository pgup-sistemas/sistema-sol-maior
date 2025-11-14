// Global JavaScript for SolMaior - Performance Optimized

// API Client with auth and caching
const API_BASE = '/api';
const API_CACHE = new Map(); // Simple in-memory cache
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

function getHeaders() {
    return {
        'Content-Type': 'application/json',
        'X-School-Id': sessionStorage.getItem('schoolId') || localStorage.getItem('schoolId') || '',
    };
}

// Cached API calls for better performance
async function cachedApiGet(endpoint, ttl = CACHE_TTL) {
    const cacheKey = endpoint;
    const cached = API_CACHE.get(cacheKey);

    if (cached && (Date.now() - cached.timestamp) < ttl) {
        return cached.data;
    }

    const data = await apiGet(endpoint);
    API_CACHE.set(cacheKey, { data, timestamp: Date.now() });
    return data;
}

async function apiGet(endpoint) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
        headers: getHeaders()
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    return await response.json();
}

async function apiPost(endpoint, data) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify(data)
    });
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    return await response.json();
}

// Toast notifications
function showToast(message, type = 'info') {
    // Implementation here
    console.log(`[${type}] ${message}`);
}

// Format currency
function formatCurrency(value) {
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);
}

// Format date
function formatDate(date) {
    return new Intl.DateTimeFormat('pt-BR').format(new Date(date));
}

// Performance optimizations
document.addEventListener('DOMContentLoaded', function() {
    // Lazy load images
    initLazyLoading();

    // Optimize form submissions
    initFormOptimizations();

    // Preload critical resources
    preloadCriticalResources();
});

// Lazy loading for images
function initLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');
    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.classList.remove('lazy');
                observer.unobserve(img);
            }
        });
    });

    images.forEach(img => imageObserver.observe(img));
}

// Form submission optimizations
function initFormOptimizations() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Processando...';
            }
        });
    });
}

// Preload critical resources
function preloadCriticalResources() {
    // Preload common icons and assets
    const criticalAssets = [
        '/static/css/output.css',
        '/static/js/main.js'
    ];

    criticalAssets.forEach(asset => {
        const link = document.createElement('link');
        link.rel = 'preload';
        link.href = asset;
        link.as = asset.endsWith('.css') ? 'style' : 'script';
        document.head.appendChild(link);
    });
}

// Debounce function for search inputs
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Optimized search with debouncing
function initSearchOptimizations() {
    const searchInputs = document.querySelectorAll('input[type="search"], input[data-search]');
    searchInputs.forEach(input => {
        input.addEventListener('input', debounce(function(e) {
            performSearch(e.target.value);
        }, 300));
    });
}

async function performSearch(query) {
    if (query.length < 2) return;

    try {
        const results = await cachedApiGet(`/search?q=${encodeURIComponent(query)}`);
        updateSearchResults(results);
    } catch (error) {
        console.error('Search failed:', error);
    }
}

function updateSearchResults(results) {
    const container = document.getElementById('search-results');
    if (container) {
        container.innerHTML = results.map(item =>
            `<div class="p-2 hover:bg-gray-100 cursor-pointer">${item.title}</div>`
        ).join('');
    }
}
