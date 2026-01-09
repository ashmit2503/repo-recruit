"""
Intelligence API views for developer metrics and analytics.
"""

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ViewSet

from django.shortcuts import get_object_or_404

from apps.users.models import Developer


class DeveloperIntelligenceViewSet(ViewSet):
    """
    API endpoints for developer intelligence data.
    """
    permission_classes = [IsAuthenticated]

    def get_developer(self, request, developer_id=None):
        """Get developer, either by ID or current user."""
        if developer_id:
            # For company access to candidates
            return get_object_or_404(Developer, id=developer_id)
        else:
            return request.user.developer_profile

    @action(detail=False, methods=['get'])
    def summary(self, request, developer_id=None):
        """
        Get executive intelligence summary for a developer.
        Returns format expected by frontend DeveloperIntelligenceSummary interface.
        """
        developer = self.get_developer(request, developer_id)
        
        # Get skills
        from apps.skills.models import Skill
        skills = Skill.objects.filter(developer=developer, is_verified=True).order_by('-proficiency')[:10]
        top_skills = [{
            'id': skill.id,
            'name': skill.name,
            'proficiency': skill.proficiency,
            'is_verified': skill.is_verified,
            'category': skill.skill_type,
        } for skill in skills]
        
        # Get insights
        from apps.users.insights import InsightsEngine
        engine = InsightsEngine(developer)
        
        try:
            strengths_data = engine._detect_strengths()
            # Map 'detail' to 'description' for frontend compatibility
            strengths = [{
                'title': s.get('title', ''),
                'description': s.get('detail', s.get('description', '')),
                'icon': s.get('icon', '✨'),
            } for s in strengths_data]
        except:
            strengths = []
            
        try:
            quick_wins = engine._calculate_quick_wins()
        except:
            quick_wins = []
        
        # Calculate metrics
        analyzed_repos = developer.repositories.filter(analyzed_at__isnull=False).count()
        
        # Convert primary_languages to dict format if it's a list
        languages = developer.primary_languages or {}
        if isinstance(languages, list):
            languages = {lang.get('name', 'Unknown'): lang.get('bytes', 0) for lang in languages if lang.get('name')}
        
        return Response({
            'metrics': {
                'overall_score': developer.overall_score or 0,
                'experience_level': developer.experience_level or 'unknown',
                'specialization': developer.specialization or 'unknown',
                'percentile_rank': 75,  # Placeholder - would need to calculate from all developers
                'total_repositories': developer.total_repositories or 0,
                'analyzed_repositories': analyzed_repos,
                'total_stars': developer.total_stars or 0,
                'contribution_years': developer.contribution_years or 0,
                'primary_languages': languages,
            },
            'top_skills': top_skills,
            'strengths': strengths,
            'quick_wins': quick_wins,
        })

    @action(detail=False, methods=['get'])
    def detailed(self, request, developer_id=None):
        """
        Get detailed intelligence breakdown with all metrics.
        """
        developer = self.get_developer(request, developer_id)
        
        try:
            metrics = developer.intelligence_metrics
        except:
            return Response({
                'has_metrics': False,
                'message': 'Profile not yet analyzed'
            })

        return Response({
            'has_metrics': True,
            'overall_score': metrics.overall_intelligence_score,
            
            # Core scores with breakdowns
            'engineering_maturity': {
                'score': metrics.engineering_maturity_score,
                'breakdown': metrics.engineering_maturity_breakdown,
            },
            'code_quality': {
                'score': metrics.code_quality_score,
                'breakdown': metrics.code_quality_breakdown,
            },
            'collaboration': {
                'score': metrics.collaboration_score,
                'breakdown': metrics.collaboration_breakdown,
            },
            'project_impact': {
                'score': metrics.project_impact_score,
                'breakdown': metrics.project_impact_breakdown,
            },
            'growth_trajectory': {
                'score': metrics.growth_trajectory_score,
                'breakdown': metrics.growth_trajectory_breakdown,
            },

            # Analytics
            'contribution': {
                'total_commits': metrics.total_commits_analyzed,
                'avg_commits_per_week': metrics.avg_commits_per_week,
                'commit_consistency': metrics.commit_consistency_score,
                'commit_message_quality': metrics.commit_message_quality,
                'heatmap': metrics.contribution_heatmap,
            },

            'pr_activity': {
                'prs_opened': metrics.total_prs_opened,
                'prs_merged': metrics.total_prs_merged,
                'merge_rate': metrics.pr_merge_rate,
                'avg_pr_size': metrics.avg_pr_size_lines,
            },

            'skill_evolution': {
                'timeline': metrics.language_timeline,
                'new_technologies': metrics.new_technologies,
                'specialization_index': metrics.specialization_index,
                'frameworks': metrics.frameworks_detected,
            },

            'ownership': {
                'solo_projects': metrics.solo_projects,
                'team_projects': metrics.team_projects,
                'contributions': metrics.contribution_projects,
                'long_maintained': metrics.long_maintained_repos,
            },

            'flags': {
                'risks': metrics.risk_flags,
                'opportunities': metrics.opportunity_flags,
            },

            'work_pattern': metrics.work_pattern,
            'last_analyzed': metrics.last_analysis_at,
        })

    @action(detail=False, methods=['get'])
    def radar(self, request, developer_id=None):
        """
        Get data formatted for radar chart visualization.
        Returns format expected by frontend SkillRadar component.
        """
        developer = self.get_developer(request, developer_id)
        
        try:
            metrics = developer.intelligence_metrics
            radar_data = metrics.get_radar_chart_data()
            
            # Convert to format expected by frontend
            labels = [item['metric'] for item in radar_data]
            your_data = [item['score'] for item in radar_data]
            # Average data would need to be calculated from all developers
            # For now, use placeholder average of 50 for each metric
            average_data = [50, 50, 50, 50, 50]
            
            return Response({
                'labels': labels,
                'your_data': your_data,
                'average_data': average_data,
            })
        except:
            return Response({
                'labels': ['Engineering', 'Code Quality', 'Collaboration', 'Impact', 'Growth'],
                'your_data': [0, 0, 0, 0, 0],
                'average_data': [50, 50, 50, 50, 50],
            })

    @action(detail=False, methods=['get'])
    def timeline(self, request, developer_id=None):
        """
        Get contribution timeline data.
        """
        developer = self.get_developer(request, developer_id)
        
        # Get last 365 days of activity
        from apps.users.developer_metrics import CommitActivity
        from datetime import timedelta
        from django.utils import timezone
        
        start_date = timezone.now().date() - timedelta(days=365)
        activities = CommitActivity.objects.filter(
            developer=developer,
            date__gte=start_date
        ).values('date', 'commit_count', 'lines_added', 'lines_removed')

        return Response({
            'data': list(activities),
            'start_date': start_date,
            'end_date': timezone.now().date(),
        })

    @action(detail=False, methods=['get'])
    def insights(self, request, developer_id=None):
        """
        Get comprehensive insights including strengths, improvements,
        quick wins, and career roadmap based on the RepoRecruit methodology.
        """
        developer = self.get_developer(request, developer_id)
        
        from apps.users.insights import InsightsEngine
        
        engine = InsightsEngine(developer)
        insights = engine.generate_all_insights()
        
        return Response({
            'has_profile': developer.profile_analyzed,
            'overall_score': developer.overall_score or 0,
            'experience_level': developer.experience_level,
            'specialization': developer.specialization,
            **insights
        })

    @action(detail=False, methods=['get'])
    def strengths(self, request, developer_id=None):
        """Get only the strengths section."""
        developer = self.get_developer(request, developer_id)
        
        from apps.users.insights import InsightsEngine
        engine = InsightsEngine(developer)
        
        return Response({
            'strengths': engine._detect_strengths()
        })

    @action(detail=False, methods=['get'])
    def quick_wins(self, request, developer_id=None):
        """Get quick wins - easy improvements with high impact."""
        developer = self.get_developer(request, developer_id)
        
        from apps.users.insights import InsightsEngine
        engine = InsightsEngine(developer)
        
        return Response({
            'quick_wins': engine._calculate_quick_wins()
        })

    @action(detail=False, methods=['get'])
    def career_roadmap(self, request, developer_id=None):
        """Get personalized career progression advice."""
        developer = self.get_developer(request, developer_id)
        
        from apps.users.insights import InsightsEngine
        engine = InsightsEngine(developer)
        
        return Response({
            'roadmap': engine._build_career_roadmap()
        })


class DeveloperComparisonView(APIView):
    """
    Compare multiple developers side-by-side.
    For company hiring workflows.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Compare developers by ID list.
        POST /api/v1/intelligence/compare/
        Body: {"developer_ids": [1, 2, 3]}
        """
        developer_ids = request.data.get('developer_ids', [])
        
        if len(developer_ids) > 5:
            return Response(
                {'error': 'Maximum 5 developers can be compared'},
                status=status.HTTP_400_BAD_REQUEST
            )

        comparisons = []
        for dev_id in developer_ids:
            try:
                developer = Developer.objects.get(id=dev_id)
                metrics = developer.intelligence_metrics
                comparisons.append({
                    'id': dev_id,
                    'name': developer.full_name or developer.github_username,
                    'avatar': developer.github_avatar_url,
                    'overall_score': metrics.overall_intelligence_score,
                    'scores': metrics.get_radar_chart_data(),
                    'work_pattern': metrics.work_pattern,
                    'primary_languages': developer.primary_languages[:3],
                })
            except Exception:
                comparisons.append({
                    'id': dev_id,
                    'error': 'Not found or not analyzed'
                })

        return Response({'comparisons': comparisons})
