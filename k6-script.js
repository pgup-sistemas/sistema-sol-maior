import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const loginTrend = new Trend('login_duration');
const dashboardTrend = new Trend('dashboard_duration');
const apiTrend = new Trend('api_duration');

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 50 },   // Ramp up to 50 users over 2 minutes
    { duration: '5m', target: 50 },   // Stay at 50 users for 5 minutes
    { duration: '2m', target: 100 },  // Ramp up to 100 users over 2 minutes
    { duration: '5m', target: 100 },  // Stay at 100 users for 5 minutes
    { duration: '2m', target: 200 },  // Ramp up to 200 users over 2 minutes
    { duration: '5m', target: 200 },  // Stay at 200 users for 5 minutes
    { duration: '2m', target: 0 },    // Ramp down to 0 users over 2 minutes
  ],
  thresholds: {
    http_req_duration: ['p(95)<500'], // 95% of requests should be below 500ms
    http_req_failed: ['rate<0.1'],    // Error rate should be below 10%
    errors: ['rate<0.1'],             // Custom error rate
  },
};

// Base URL from environment
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';

// Test data
const testUsers = [
  { email: 'admin@solmaior.com', password: 'admin123', tenant: 'demo' },
  { email: 'secretary@solmaior.com', password: 'secretary123', tenant: 'demo' },
  { email: 'teacher@solmaior.com', password: 'teacher123', tenant: 'demo' },
];

export default function () {
  // Select random user for this iteration
  const user = testUsers[Math.floor(Math.random() * testUsers.length)];

  // Test public pages (no auth required)
  testPublicPages();

  // Test authentication
  const authToken = testAuthentication(user);
  if (!authToken) {
    errorRate.add(1);
    return;
  }

  // Test authenticated pages
  testAuthenticatedPages(authToken);

  // Test API endpoints
  testApiEndpoints(authToken);

  // Random sleep between 1-5 seconds
  sleep(Math.random() * 4 + 1);
}

function testPublicPages() {
  const pages = [
    '/',
    '/sobre',
    '/cursos',
    '/professores',
    '/recitais',
    '/biblioteca',
    '/contato'
  ];

  pages.forEach(page => {
    const response = http.get(`${BASE_URL}${page}`);
    check(response, {
      [`public_page_${page}_status`]: (r) => r.status === 200,
      [`public_page_${page}_duration`]: (r) => r.timings.duration < 1000,
    });
  });
}

function testAuthentication(user) {
  const payload = {
    email: user.email,
    password: user.password,
    tenant_code: user.tenant,
  };

  const response = http.post(`${BASE_URL}/auth/login`, JSON.stringify(payload), {
    headers: {
      'Content-Type': 'application/json',
    },
  });

  const checkResult = check(response, {
    'login_status': (r) => r.status === 200,
    'login_has_token': (r) => r.json().access_token !== undefined,
    'login_duration': (r) => r.timings.duration < 2000,
  });

  loginTrend.add(response.timings.duration);

  if (checkResult) {
    return response.json().access_token;
  }

  return null;
}

function testAuthenticatedPages(token) {
  const headers = {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  };

  // Test dashboard
  const dashboardResponse = http.get(`${BASE_URL}/dashboard/`, { headers });
  const dashboardCheck = check(dashboardResponse, {
    'dashboard_status': (r) => r.status === 200,
    'dashboard_duration': (r) => r.timings.duration < 1000,
  });
  dashboardTrend.add(dashboardResponse.timings.duration);

  // Test some common pages
  const pages = [
    '/students/',
    '/lessons/',
    '/payments/',
    '/reports/',
  ];

  pages.forEach(page => {
    const response = http.get(`${BASE_URL}${page}`, { headers });
    check(response, {
      [`page_${page.replace('/', '_')}_status`]: (r) => r.status === 200,
      [`page_${page.replace('/', '_')}_duration`]: (r) => r.timings.duration < 1500,
    });
  });
}

function testApiEndpoints(token) {
  const headers = {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  };

  // Test various API endpoints
  const endpoints = [
    '/api/students/',
    '/api/lessons/',
    '/api/payments/',
    '/api/dashboard/summary',
  ];

  endpoints.forEach(endpoint => {
    const response = http.get(`${BASE_URL}${endpoint}`, { headers });
    const checkResult = check(response, {
      [`api_${endpoint.replace('/', '_')}_status`]: (r) => r.status === 200,
      [`api_${endpoint.replace('/', '_')}_duration`]: (r) => r.timings.duration < 1000,
    });

    apiTrend.add(response.timings.duration);

    if (!checkResult) {
      errorRate.add(1);
    }
  });

  // Test POST endpoints (lighter load)
  if (Math.random() < 0.1) { // Only 10% of users test writes
    const createResponse = http.post(`${BASE_URL}/api/students/`, JSON.stringify({
      name: 'Test User',
      email: `test${Date.now()}@example.com`,
      date_of_birth: '2000-01-01'
    }), { headers });

    check(createResponse, {
      'api_create_status': (r) => r.status === 201 || r.status === 400, // 400 is OK for validation errors
    });
  }
}

// Setup function - runs before the test starts
export function setup() {
  // Warm up the application
  console.log('Starting performance test warmup...');

  // Test basic connectivity
  const response = http.get(`${BASE_URL}/healthz`);
  if (response.status !== 200) {
    console.error(`Health check failed: ${response.status}`);
    return;
  }

  console.log('Warmup complete. Starting load test...');
}

// Teardown function - runs after the test completes
export function teardown(data) {
  console.log('Performance test completed.');
}