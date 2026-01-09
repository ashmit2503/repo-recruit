"""
URL configuration for RepoRecruit project.

API versioning is handled with /api/v1/ prefix.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health_check(request):
    """Health check endpoint for load balancers and monitoring."""
    return JsonResponse({
        'status': 'healthy',
        'service': 'reporecruit-api',
    })


# API v1 URL patterns
api_v1_patterns = [
    path('auth/', include('apps.users.urls.auth_urls')),
    path('developers/', include('apps.users.urls.developer_urls')),
    path('companies/', include('apps.users.urls.company_urls')),
    path('github/', include('apps.github.urls')),
    path('repositories/', include('apps.repositories.urls')),
    path('skills/', include('apps.skills.urls')),
    path('jobs/', include('apps.jobs.urls')),
    path('matches/', include('apps.matching.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('conversations/', include('apps.conversations.urls')),  # Workflow-driven hiring communication
]

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Health check
    path('api/v1/health/', health_check, name='health-check'),
    
    # API v1
    path('api/v1/', include(api_v1_patterns)),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug toolbar
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns
    
    # API documentation
    from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
    urlpatterns += [
        path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
        path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    ]
