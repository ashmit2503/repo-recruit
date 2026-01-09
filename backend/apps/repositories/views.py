"""
Views for Repository app.
"""

from django_filters import rest_framework as filters
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Repository
from django.db import models
from .serializers import (
    RepositoryListSerializer,
    RepositorySerializer,
    RepositoryUpdateSerializer,
)


class RepositoryFilter(filters.FilterSet):
    """Filters for repository list."""
    
    language = filters.CharFilter(field_name='primary_language', lookup_expr='iexact')
    min_stars = filters.NumberFilter(field_name='stars', lookup_expr='gte')
    min_score = filters.NumberFilter(field_name='quality_score', lookup_expr='gte')
    has_tests = filters.BooleanFilter()
    has_ci = filters.BooleanFilter()
    is_featured = filters.BooleanFilter()
    
    class Meta:
        model = Repository
        fields = ['language', 'min_stars', 'min_score', 'has_tests', 'has_ci', 'is_featured']


class RepositoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for repository management.
    
    GET /api/v1/repositories/ - List developer's repositories
    GET /api/v1/repositories/{id}/ - Get repository details
    PATCH /api/v1/repositories/{id}/ - Update repository settings
    """
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = RepositoryFilter
    search_fields = ['name', 'description']
    ordering_fields = ['quality_score', 'stars', 'updated_at', 'name']
    ordering = ['-quality_score']

    def get_serializer_class(self):
        if self.action == 'list':
            return RepositoryListSerializer
        elif self.action in ['update', 'partial_update']:
            return RepositoryUpdateSerializer
        return RepositorySerializer

    def get_queryset(self):
        """Return repositories for the current developer."""
        user = self.request.user
        
        if not user.is_developer:
            return Repository.objects.none()
        
        base_qs = Repository.objects.filter(developer=user.developer_profile)
        
        # For list action, exclude hidden repos by default (unless explicitly requested)
        # For all other actions (retrieve, update, delete), include hidden repos
        if self.action == 'list':
            return base_qs.exclude(is_hidden=True)
        
        return base_qs

    @action(detail=False, methods=['get'])
    def all(self, request):
        """Get all repositories including hidden ones."""
        if not request.user.is_developer:
            return Response({'error': 'User is not a developer'}, status=403)
        
        repos = Repository.objects.filter(developer=request.user.developer_profile)
        serializer = RepositoryListSerializer(repos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get only featured repositories."""
        if not request.user.is_developer:
            return Response({'error': 'User is not a developer'}, status=403)
        
        repos = Repository.objects.filter(
            developer=request.user.developer_profile,
            is_featured=True
        )
        serializer = RepositoryListSerializer(repos, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def toggle_featured(self, request, pk=None):
        """Toggle featured status of a repository."""
        repo = self.get_object()
        repo.is_featured = not repo.is_featured
        repo.save(update_fields=['is_featured'])
        return Response({'is_featured': repo.is_featured})

    @action(detail=True, methods=['post'])
    def toggle_hidden(self, request, pk=None):
        """Toggle hidden status of a repository."""
        repo = self.get_object()
        repo.is_hidden = not repo.is_hidden
        repo.save(update_fields=['is_hidden'])
        return Response({'is_hidden': repo.is_hidden})

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get repository statistics for the developer."""
        if not request.user.is_developer:
            return Response({'error': 'User is not a developer'}, status=403)
        
        repos = Repository.objects.filter(developer=request.user.developer_profile)
        
        total = repos.count()
        analyzed = repos.filter(analyzed_at__isnull=False).count()
        avg_score = repos.aggregate(avg=models.Avg('quality_score'))['avg'] or 0
        total_stars = repos.aggregate(total=models.Sum('stars'))['total'] or 0
        
        # Language distribution
        language_counts = {}
        for repo in repos:
            if repo.primary_language:
                language_counts[repo.primary_language] = language_counts.get(repo.primary_language, 0) + 1
        
        top_languages = sorted(language_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return Response({
            'total_repositories': total,
            'analyzed_repositories': analyzed,
            'average_quality_score': round(avg_score, 1),
            'total_stars': total_stars,
            'featured_count': repos.filter(is_featured=True).count(),
            'hidden_count': repos.filter(is_hidden=True).count(),
            'with_tests': repos.filter(has_tests=True).count(),
            'with_ci': repos.filter(has_ci=True).count(),
            'top_languages': [{'name': lang, 'count': count} for lang, count in top_languages],
        })


