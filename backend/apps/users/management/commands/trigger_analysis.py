from django.core.management.base import BaseCommand
from apps.users.models import Developer
from apps.repositories.tasks import analyze_developer_profile
import time

class Command(BaseCommand):
    help = 'Triggers analysis for the first developer found'

    def handle(self, *args, **options):
        self.stdout.write("Looking for developer profile...")
        developer = Developer.objects.first()
        
        if not developer:
            self.stdout.write(self.style.ERROR("No developer profile found!"))
            return

        self.stdout.write(f"Found developer: {developer.github_username} (ID: {developer.id})")
        self.stdout.write(f"Current Status: {developer.analysis_status} (In Progress: {developer.analysis_in_progress})")

        if not developer.is_github_connected:
            self.stdout.write(self.style.ERROR("GitHub not connected for this developer."))
            return

        self.stdout.write("Resetting status and triggering analysis...")
        developer.analysis_in_progress = True
        developer.analysis_status = "Manual Trigger Started"
        developer.save()

        try:
            # We call the function directly if EAGER is on, but .delay() is safer to test the whole flow
            # If EAGER is True, .delay() runs synchronously anyway.
            result = analyze_developer_profile.delay(developer.id)
            self.stdout.write(self.style.SUCCESS(f"Task dispatched. Result: {result}"))
            
            # Wait a bit if synchronous
            time.sleep(2)
            developer.refresh_from_db()
            self.stdout.write(f"Post-Task Status: {developer.analysis_status}")
            self.stdout.write(f"Analyzed Repos: {developer.total_repositories}")

            if hasattr(developer, 'intelligence_metrics'):
                metrics = developer.intelligence_metrics
                self.stdout.write(self.style.SUCCESS(f"Intelligence Metrics Found! Overall Score: {metrics.overall_intelligence_score}"))
            else:
                self.stdout.write(self.style.WARNING("No Intelligence Metrics found."))
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error executing task: {e}"))
            import traceback
            traceback.print_exc()
