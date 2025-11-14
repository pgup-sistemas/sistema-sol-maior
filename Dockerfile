# ==========================================
# SolMaior Production Dockerfile
# Multi-stage build for optimized image
# ==========================================

# ==========================================
# BUILD STAGE: Python dependencies
# ==========================================
FROM python:3.11-slim as python-builder

# Install system dependencies for Python packages
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy Python requirements
COPY backend/pyproject.toml backend/poetry.lock* ./

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir poetry && \
    poetry config virtualenvs.create false && \
    poetry install --no-dev --no-interaction --no-ansi

# ==========================================
# BUILD STAGE: Node.js assets
# ==========================================
FROM node:18-alpine as node-builder

WORKDIR /app

# Copy package files
COPY backend/package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy source files
COPY backend/ ./

# Build CSS and JS assets
RUN npm run build:css

# ==========================================
# PRODUCTION STAGE
# ==========================================
FROM python:3.11-slim

# Install runtime system dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    libffi7 \
    curl \
    nginx \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Create app user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set work directory
WORKDIR /app

# Copy Python dependencies from builder
COPY --from=python-builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=python-builder /usr/local/bin /usr/local/bin

# Copy application code
COPY backend/ ./

# Copy built assets from node builder
COPY --from=node-builder /app/src/solmaior_backend/static/css/output.css /app/src/solmaior_backend/static/css/output.css

# Create necessary directories
RUN mkdir -p /app/logs /app/instance /var/log/supervisor

# Set permissions
RUN chown -R appuser:appuser /app

# Copy configuration files
COPY docker/nginx.conf /etc/nginx/sites-available/default
COPY docker/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1

# Expose ports
EXPOSE 8000

# Switch to non-root user
USER appuser

# Set environment variables
ENV FLASK_APP=solmaior_backend
ENV FLASK_ENV=production
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1

# Start application with supervisor
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]