from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.users.models import Company
from apps.jobs.models import Job

User = get_user_model()

class Command(BaseCommand):
    help = 'Seeds database with sample companies and jobs'

    def handle(self, *args, **options):
        self.stdout.write("Seeding jobs...")

        # Create a sample company user if not exists
        email = "techcorp@example.com"
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'user_type': 'company',
                'is_active': True,
                'first_name': 'Tech',
                'last_name': 'Corp'
            }
        )
        if created:
            user.set_password("password123")
            user.save()
            self.stdout.write(f"Created company user: {email}")

        # Create Company Profile
        company, created = Company.objects.get_or_create(
            user=user,
            defaults={
                'name': 'TechCorp Inc.',
                'description': 'Leading tech company innovating in AI and Cloud.',
                'size': 'large',
                'industry': 'Technology',
                'headquarters': 'San Francisco, CA'
            }
        )
        
        # Create Jobs
        jobs_data = [
            {
                'title': 'Senior Full Stack Engineer',
                'description': 'We are looking for a senior engineer to lead our frontend migration.',
                'job_type': 'full_time',
                'experience_level': 'senior',
                'location': 'Remote',
                'remote_option': 'fully_remote',
                'salary_min': 140000,
                'salary_max': 200000,
                'salary_currency': 'USD',
                'required_skills': ['React', 'TypeScript', 'Node.js', 'Python', 'Django'],
                'nice_to_have_skills': ['AWS', 'Docker', 'Kubernetes'],
                'is_active': True,
                'posted_at': timezone.now()
            },
            {
                'title': 'Backend Developer (Python)',
                'description': 'Join our backend team to build scalable APIs.',
                'job_type': 'full_time',
                'experience_level': 'mid',
                'location': 'New York, NY',
                'remote_option': 'remote_region',
                'salary_min': 120000,
                'salary_max': 160000,
                'salary_currency': 'USD',
                'required_skills': ['Python', 'Django', 'PostgreSQL', 'Redis'],
                'nice_to_have_skills': ['Celery', 'React'],
                'is_active': True,
                'posted_at': timezone.now()
            },
             {
                'title': 'Frontend Engineer',
                'description': 'Craft beautiful user interfaces with React.',
                'job_type': 'contract',
                'experience_level': 'junior',
                'location': 'Remote',
                'remote_option': 'fully_remote',
                'salary_min': 60000,
                'salary_max': 90000,
                'salary_currency': 'USD',
                'required_skills': ['React', 'JavaScript', 'CSS', 'HTML'],
                'nice_to_have_skills': ['TypeScript', 'Tailwind'],
                'is_active': True,
                'posted_at': timezone.now()
            }
        ]

        for job_data in jobs_data:
            Job.objects.get_or_create(
                company=company,
                title=job_data['title'],
                defaults=job_data
            )
            
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(jobs_data)} jobs for {company.name}"))
