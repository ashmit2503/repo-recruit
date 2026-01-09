"""
Django settings package for RepoRecruit.
Uses split settings for different environments.
"""

import os

# Determine which settings module to use based on environment
env = os.environ.get('DJANGO_ENV', 'development')

if env == 'production':
    from .production import *
else:
    from .development import *
