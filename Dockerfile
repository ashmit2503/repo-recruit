# Multi-stage Dockerfile for RepoRecruit Backend

# ================================
# Stage 1: Base image with Python
# ================================
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd --gid 1000 appgroup \
    && useradd --uid 1000 --gid appgroup --shell /bin/bash --create-home appuser

# Set working directory
WORKDIR /app

# ================================
# Stage 2: Dependencies builder
# ================================
FROM base as builder

# Copy requirements
COPY backend/requirements/ requirements/

# Install Python dependencies
RUN pip install --upgrade pip \
    && pip wheel --no-cache-dir --wheel-dir /app/wheels -r requirements/production.txt

# ================================
# Stage 3: Development image
# ================================
FROM base as development

# Copy wheels from builder
COPY --from=builder /app/wheels /wheels
COPY backend/requirements/ requirements/

# Install dependencies from wheels
RUN pip install --no-cache-dir --find-links=/wheels -r requirements/development.txt \
    && rm -rf /wheels

# Copy application code
COPY backend/ .

# Change ownership to app user
RUN chown -R appuser:appgroup /app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Default command for development
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ================================
# Stage 4: Production image
# ================================
FROM base as production

# Copy wheels from builder
COPY --from=builder /app/wheels /wheels
COPY backend/requirements/ requirements/

# Install dependencies from wheels
RUN pip install --no-cache-dir --find-links=/wheels -r requirements/production.txt \
    && rm -rf /wheels

# Copy application code
COPY backend/ .

# Create static, media, and log directories
RUN mkdir -p /app/staticfiles /app/media /var/log/reporecruit \
    && chown -R appuser:appgroup /app /var/log/reporecruit

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Run with gunicorn
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4", "--threads", "2"]
