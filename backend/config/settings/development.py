"""
Development-specific Django settings.
"""

from .base import *

# Debug mode enabled
DEBUG = True

# Allow all hosts in development
ALLOWED_HOSTS = ['*']

# Add debug toolbar in development
INSTALLED_APPS += ['debug_toolbar', 'drf_spectacular']

MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')

# Debug toolbar configuration
INTERNAL_IPS = ['127.0.0.1', 'localhost']

# Show browsable API in development
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
)

# API Documentation
REST_FRAMEWORK['DEFAULT_SCHEMA_CLASS'] = 'drf_spectacular.openapi.AutoSchema'

SPECTACULAR_SETTINGS = {
    'TITLE': 'RepoRecruit API',
    'DESCRIPTION': 'AI-Powered GitHub Portfolio Analyzer & Developer-Job Matching Platform',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

# Disable throttling in development
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []

# Allow any origin in development CORS
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]
CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# Email backend for development (console)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Celery async mode - set to False to run tasks in the background via Celery worker
# This is important for long-running tasks like GitHub profile analysis
CELERY_TASK_ALWAYS_EAGER = False
