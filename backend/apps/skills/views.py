"""Views for Skills app."""

from rest_framework import permissions, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Skill, SkillDefinition
from .serializers import SkillSerializer, SkillListSerializer, SkillDefinitionSerializer
from .services import get_popular_skills, search_skills


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for developer skills.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return SkillListSerializer
        return SkillSerializer
    
    def get_queryset(self):
        """Return skills for the current developer."""
        if not self.request.user.is_developer:
            return Skill.objects.none()
        return Skill.objects.filter(developer=self.request.user.developer_profile)
    
    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """Group skills by type."""
        if not request.user.is_developer:
            return Response({'error': 'User is not a developer'}, status=403)
        
        skills = Skill.objects.filter(developer=request.user.developer_profile)
        
        grouped = {}
        for skill in skills:
            skill_type = skill.skill_type
            if skill_type not in grouped:
                grouped[skill_type] = []
            grouped[skill_type].append(SkillListSerializer(skill).data)
        
        return Response(grouped)
    
    @action(detail=False, methods=['get'])
    def popular(self, request):
        """Get popular skills across platform."""
        limit = int(request.query_params.get('limit', 50))
        skills = get_popular_skills(limit=limit)
        return Response(skills)
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Search skills for autocomplete."""
        query = request.query_params.get('q', '')
        if len(query) < 2:
            return Response([])
        
        limit = int(request.query_params.get('limit', 20))
        results = search_skills(query, limit=limit)
        return Response(results)
