"""
Management command to seed the database with comprehensive test data.
Creates 100+ developers, 5+ companies, and various job postings.
"""

import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth import get_user_model

from apps.users.models import Developer, Company
from apps.repositories.models import Repository
from apps.skills.models import Skill
from apps.jobs.models import Job

User = get_user_model()

# Tech stacks for different specializations
TECH_STACKS = {
    'frontend': {
        'languages': ['JavaScript', 'TypeScript', 'HTML', 'CSS', 'SCSS'],
        'frameworks': ['React', 'Vue', 'Angular', 'Next.js', 'Svelte', 'Tailwind CSS'],
        'tools': ['Webpack', 'Vite', 'Jest', 'Cypress', 'Storybook'],
    },
    'backend': {
        'languages': ['Python', 'Java', 'Go', 'Rust', 'PHP', 'Ruby'],
        'frameworks': ['Django', 'FastAPI', 'Flask', 'Spring Boot', 'Express', 'Laravel', 'Rails'],
        'tools': ['PostgreSQL', 'MySQL', 'Redis', 'RabbitMQ', 'Celery'],
    },
    'fullstack': {
        'languages': ['JavaScript', 'TypeScript', 'Python', 'Go'],
        'frameworks': ['React', 'Node.js', 'Django', 'Next.js', 'Express'],
        'tools': ['Docker', 'PostgreSQL', 'MongoDB', 'Redis', 'GraphQL'],
    },
    'mobile': {
        'languages': ['Swift', 'Kotlin', 'Dart', 'TypeScript', 'Java'],
        'frameworks': ['React Native', 'Flutter', 'SwiftUI', 'Jetpack Compose'],
        'tools': ['Xcode', 'Android Studio', 'Firebase', 'Fastlane'],
    },
    'devops': {
        'languages': ['Python', 'Go', 'Bash', 'HCL'],
        'frameworks': ['Terraform', 'Ansible', 'Pulumi'],
        'tools': ['Docker', 'Kubernetes', 'AWS', 'GCP', 'Azure', 'Jenkins', 'GitHub Actions'],
    },
    'data': {
        'languages': ['Python', 'R', 'SQL', 'Scala'],
        'frameworks': ['Pandas', 'NumPy', 'TensorFlow', 'PyTorch', 'Spark'],
        'tools': ['Jupyter', 'Airflow', 'dbt', 'Snowflake', 'BigQuery'],
    },
    'ml': {
        'languages': ['Python', 'Julia', 'R'],
        'frameworks': ['TensorFlow', 'PyTorch', 'Scikit-learn', 'Keras', 'Hugging Face'],
        'tools': ['CUDA', 'MLflow', 'Weights & Biases', 'Docker', 'AWS SageMaker'],
    },
    'security': {
        'languages': ['Python', 'Go', 'C', 'Rust'],
        'frameworks': ['OWASP', 'Metasploit'],
        'tools': ['Burp Suite', 'Nmap', 'Wireshark', 'Terraform', 'Vault'],
    },
}

EXPERIENCE_LEVELS = ['junior', 'mid', 'senior', 'lead', 'principal']
EXPERIENCE_YEARS = {'junior': (0, 2), 'mid': (2, 5), 'senior': (5, 10), 'lead': (8, 15), 'principal': (12, 25)}

LOCATIONS = [
    'San Francisco, CA', 'New York, NY', 'Seattle, WA', 'Austin, TX', 'Boston, MA',
    'Denver, CO', 'Los Angeles, CA', 'Chicago, IL', 'Portland, OR', 'Miami, FL',
    'London, UK', 'Berlin, Germany', 'Amsterdam, Netherlands', 'Toronto, Canada',
    'Sydney, Australia', 'Singapore', 'Tokyo, Japan', 'Bangalore, India',
    'Remote', 'Paris, France', 'Dublin, Ireland', 'Tel Aviv, Israel',
]

FIRST_NAMES = [
    'James', 'Emma', 'Liam', 'Olivia', 'Noah', 'Ava', 'William', 'Sophia', 'Benjamin', 'Isabella',
    'Lucas', 'Mia', 'Henry', 'Charlotte', 'Alexander', 'Amelia', 'Daniel', 'Harper', 'Matthew', 'Evelyn',
    'Michael', 'Luna', 'Sebastian', 'Camila', 'Jack', 'Aria', 'Owen', 'Sofia', 'Theodore', 'Scarlett',
    'Aiden', 'Emily', 'Samuel', 'Layla', 'Ryan', 'Chloe', 'John', 'Victoria', 'David', 'Madison',
    'Joseph', 'Eleanor', 'Luke', 'Grace', 'Andrew', 'Nora', 'Gabriel', 'Riley', 'Anthony', 'Zoey',
    'Dylan', 'Hannah', 'Isaac', 'Lily', 'Ethan', 'Ellie', 'Joshua', 'Violet', 'Christopher', 'Aurora',
    'Jacob', 'Savannah', 'Logan', 'Audrey', 'Caleb', 'Brooklyn', 'Nathan', 'Bella', 'Eli', 'Claire',
    'Adrian', 'Skylar', 'Hunter', 'Lucy', 'Connor', 'Paisley', 'Jayden', 'Everly', 'Mason', 'Anna',
    'Raj', 'Priya', 'Chen', 'Wei', 'Yuki', 'Sakura', 'Ahmed', 'Fatima', 'Carlos', 'Maria',
    'Pavel', 'Elena', 'Andrei', 'Natasha', 'Sven', 'Ingrid', 'Lars', 'Freya', 'Marco', 'Giulia',
]

LAST_NAMES = [
    'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez',
    'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin',
    'Lee', 'Perez', 'Thompson', 'White', 'Harris', 'Sanchez', 'Clark', 'Ramirez', 'Lewis', 'Robinson',
    'Walker', 'Young', 'Allen', 'King', 'Wright', 'Scott', 'Torres', 'Nguyen', 'Hill', 'Flores',
    'Green', 'Adams', 'Nelson', 'Baker', 'Hall', 'Rivera', 'Campbell', 'Mitchell', 'Carter', 'Roberts',
    'Chen', 'Kumar', 'Patel', 'Singh', 'Kim', 'Park', 'Yamamoto', 'Tanaka', 'Sato', 'Mueller',
    'Schmidt', 'Schneider', 'Fischer', 'Weber', 'Meyer', 'Wagner', 'Becker', 'Schulz', 'Hoffmann', 'Koch',
    'Rossi', 'Russo', 'Ferrari', 'Esposito', 'Bianchi', 'Romano', 'Colombo', 'Ricci', 'Marino', 'Greco',
]

REPO_NAMES = [
    'awesome-{tech}', '{tech}-starter', '{tech}-boilerplate', '{tech}-template', '{tech}-example',
    '{tech}-demo', '{tech}-tutorial', 'learn-{tech}', '{tech}-playground', '{tech}-sandbox',
    '{tech}-cli', '{tech}-api', '{tech}-sdk', '{tech}-toolkit', '{tech}-utils',
    '{tech}-dashboard', '{tech}-admin', '{tech}-portal', '{tech}-platform', '{tech}-service',
    'my-{tech}-app', '{tech}-project', '{tech}-sample', '{tech}-poc', '{tech}-prototype',
    'open-{tech}', '{tech}-core', '{tech}-framework', '{tech}-library', '{tech}-module',
    'e-commerce-{tech}', 'social-{tech}', 'blog-{tech}', 'chat-{tech}', 'todo-{tech}',
]

REPO_DESCRIPTIONS = [
    'A modern {tech} application with best practices',
    'Production-ready {tech} boilerplate',
    'Full-featured {tech} starter template',
    'Learning resources and examples for {tech}',
    'CLI tool built with {tech}',
    'RESTful API implementation using {tech}',
    'Dashboard application powered by {tech}',
    'Microservice architecture with {tech}',
    'Real-time application using {tech}',
    'Scalable {tech} solution for enterprise',
    'Open-source {tech} library',
    'Performance-optimized {tech} toolkit',
    'Cross-platform {tech} implementation',
    'Cloud-native {tech} service',
    'AI-powered {tech} application',
]

COMPANY_DATA = [
    {
        'name': 'TechCorp Global',
        'description': 'Leading enterprise software company building next-generation cloud solutions.',
        'website': 'https://techcorp.example.com',
        'size': 'enterprise',
        'industry': 'Enterprise Software',
        'location': 'San Francisco, CA',
    },
    {
        'name': 'StartupX',
        'description': 'Fast-growing fintech startup revolutionizing digital payments.',
        'website': 'https://startupx.example.com',
        'size': 'medium',
        'industry': 'Fintech',
        'location': 'New York, NY',
    },
    {
        'name': 'DataDriven AI',
        'description': 'Cutting-edge AI/ML company focused on enterprise AI solutions.',
        'website': 'https://datadriven.example.com',
        'size': 'medium',
        'industry': 'Artificial Intelligence',
        'location': 'Seattle, WA',
    },
    {
        'name': 'CloudScale Systems',
        'description': 'Infrastructure and DevOps company providing cloud-native solutions.',
        'website': 'https://cloudscale.example.com',
        'size': 'medium',
        'industry': 'Cloud Infrastructure',
        'location': 'Austin, TX',
    },
    {
        'name': 'MobileFirst Labs',
        'description': 'Mobile app development studio creating award-winning apps.',
        'website': 'https://mobilefirst.example.com',
        'size': 'small',
        'industry': 'Mobile Development',
        'location': 'Los Angeles, CA',
    },
    {
        'name': 'SecureNet Technologies',
        'description': 'Cybersecurity company protecting enterprise systems.',
        'website': 'https://securenet.example.com',
        'size': 'large',
        'industry': 'Cybersecurity',
        'location': 'Boston, MA',
    },
    {
        'name': 'HealthTech Innovations',
        'description': 'Digital health platform connecting patients with providers.',
        'website': 'https://healthtech.example.com',
        'size': 'medium',
        'industry': 'Healthcare Technology',
        'location': 'Chicago, IL',
    },
]

JOB_TEMPLATES = [
    {
        'title': 'Senior Frontend Engineer',
        'description': '''We're looking for a Senior Frontend Engineer to help build the next generation of our web platform.

**Responsibilities:**
- Design and implement new features for our web application
- Collaborate with designers and product managers
- Mentor junior developers and conduct code reviews
- Optimize application performance and user experience

**What we offer:**
- Competitive salary and equity
- Remote-friendly work environment
- Health, dental, and vision insurance''',
        'required_skills': ['React', 'TypeScript', 'JavaScript', 'CSS', 'HTML'],
        'nice_to_have': ['Next.js', 'GraphQL', 'Tailwind CSS', 'Testing'],
        'experience_level': 'senior',
        'job_type': 'full_time',
        'remote_option': 'hybrid',
        'salary_min': 150000,
        'salary_max': 200000,
    },
    {
        'title': 'Backend Engineer',
        'description': '''Join our backend team to build scalable APIs and services.

**Responsibilities:**
- Design and implement RESTful APIs
- Work with databases and optimize queries
- Build microservices architecture
- Implement security best practices''',
        'required_skills': ['Python', 'Django', 'PostgreSQL', 'REST API'],
        'nice_to_have': ['Redis', 'Celery', 'Docker', 'AWS'],
        'experience_level': 'mid',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 120000,
        'salary_max': 160000,
    },
    {
        'title': 'Full Stack Developer',
        'description': '''We need a versatile Full Stack Developer to work across our entire tech stack.

**What you'll do:**
- Build features end-to-end from database to UI
- Work in a fast-paced startup environment
- Ship code to production multiple times per day''',
        'required_skills': ['JavaScript', 'React', 'Node.js', 'PostgreSQL'],
        'nice_to_have': ['TypeScript', 'Python', 'MongoDB', 'Docker'],
        'experience_level': 'mid',
        'job_type': 'full_time',
        'remote_option': 'onsite',
        'salary_min': 130000,
        'salary_max': 170000,
    },
    {
        'title': 'DevOps Engineer',
        'description': '''Join our platform team to build and maintain cloud infrastructure.

**Responsibilities:**
- Manage Kubernetes clusters and container orchestration
- Implement CI/CD pipelines
- Monitor and improve system reliability
- Automate infrastructure with Terraform''',
        'required_skills': ['Kubernetes', 'Docker', 'AWS', 'Terraform', 'Linux'],
        'nice_to_have': ['Python', 'Go', 'Prometheus', 'GitOps'],
        'experience_level': 'senior',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 160000,
        'salary_max': 220000,
    },
    {
        'title': 'Machine Learning Engineer',
        'description': '''Help us build AI-powered features that delight our users.

**What you'll work on:**
- Develop and deploy ML models to production
- Build data pipelines for model training
- Collaborate with data scientists on model optimization''',
        'required_skills': ['Python', 'TensorFlow', 'PyTorch', 'Machine Learning'],
        'nice_to_have': ['Kubernetes', 'MLflow', 'Spark', 'NLP'],
        'experience_level': 'senior',
        'job_type': 'full_time',
        'remote_option': 'hybrid',
        'salary_min': 180000,
        'salary_max': 250000,
    },
    {
        'title': 'Junior Software Engineer',
        'description': '''Great opportunity for early-career developers to learn and grow.

**What you'll do:**
- Work alongside senior engineers on real projects
- Learn best practices for software development
- Participate in code reviews and design discussions''',
        'required_skills': ['JavaScript', 'Python', 'Git'],
        'nice_to_have': ['React', 'Node.js', 'SQL'],
        'experience_level': 'junior',
        'job_type': 'full_time',
        'remote_option': 'onsite',
        'salary_min': 80000,
        'salary_max': 110000,
    },
    {
        'title': 'Mobile Developer (iOS)',
        'description': '''Build beautiful iOS applications used by millions.

**Responsibilities:**
- Develop new features for our iOS app
- Work with designers on pixel-perfect UIs
- Optimize app performance and battery usage''',
        'required_skills': ['Swift', 'iOS', 'SwiftUI', 'Xcode'],
        'nice_to_have': ['UIKit', 'Core Data', 'Combine', 'CI/CD'],
        'experience_level': 'mid',
        'job_type': 'full_time',
        'remote_option': 'hybrid',
        'salary_min': 140000,
        'salary_max': 180000,
    },
    {
        'title': 'Data Engineer',
        'description': '''Build the data infrastructure that powers our analytics.

**What you'll do:**
- Design and maintain data pipelines
- Build ETL processes for large-scale data
- Optimize data warehouse performance''',
        'required_skills': ['Python', 'SQL', 'Spark', 'Airflow'],
        'nice_to_have': ['Snowflake', 'dbt', 'Kafka', 'AWS'],
        'experience_level': 'mid',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 140000,
        'salary_max': 190000,
    },
    {
        'title': 'Security Engineer',
        'description': '''Protect our systems and customer data from threats.

**Responsibilities:**
- Conduct security assessments and penetration testing
- Implement security controls and monitoring
- Train engineering teams on security best practices''',
        'required_skills': ['Security', 'Python', 'Linux', 'Networking'],
        'nice_to_have': ['AWS', 'Kubernetes', 'SIEM', 'Penetration Testing'],
        'experience_level': 'senior',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 170000,
        'salary_max': 230000,
    },
    {
        'title': 'Lead Software Engineer',
        'description': '''Lead a team of engineers and drive technical excellence.

**Responsibilities:**
- Lead a team of 5-8 engineers
- Define technical direction and architecture
- Mentor and grow team members''',
        'required_skills': ['Python', 'System Design', 'Leadership', 'Architecture'],
        'nice_to_have': ['React', 'AWS', 'Microservices', 'Agile'],
        'experience_level': 'lead',
        'job_type': 'full_time',
        'remote_option': 'hybrid',
        'salary_min': 200000,
        'salary_max': 280000,
    },
    {
        'title': 'React Native Developer',
        'description': '''Build cross-platform mobile apps with React Native.

**What you'll do:**
- Develop features for iOS and Android
- Optimize app performance
- Write reusable components''',
        'required_skills': ['React Native', 'JavaScript', 'TypeScript', 'Mobile'],
        'nice_to_have': ['iOS', 'Android', 'Redux', 'Firebase'],
        'experience_level': 'mid',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 130000,
        'salary_max': 170000,
    },
    {
        'title': 'Go Backend Engineer',
        'description': '''Build high-performance services in Go.

**Responsibilities:**
- Design and implement Go microservices
- Work with gRPC and REST APIs
- Optimize for performance and scalability''',
        'required_skills': ['Go', 'Microservices', 'PostgreSQL', 'gRPC'],
        'nice_to_have': ['Kubernetes', 'Redis', 'AWS', 'Protocol Buffers'],
        'experience_level': 'senior',
        'job_type': 'full_time',
        'remote_option': 'remote',
        'salary_min': 160000,
        'salary_max': 210000,
    },
]


class Command(BaseCommand):
    help = 'Seed database with comprehensive test data (100+ developers, 5+ companies, jobs)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--developers',
            type=int,
            default=100,
            help='Number of developers to create (default: 100)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing test data before seeding'
        )

    def handle(self, *args, **options):
        num_developers = options['developers']
        
        if options['clear']:
            self.stdout.write('Clearing existing test data...')
            self._clear_test_data()
        
        self.stdout.write(self.style.SUCCESS(f'\n=== Seeding Database with Test Data ===\n'))
        
        # Create companies
        companies = self._create_companies()
        self.stdout.write(self.style.SUCCESS(f'Created {len(companies)} companies'))
        
        # Create jobs
        jobs = self._create_jobs(companies)
        self.stdout.write(self.style.SUCCESS(f'Created {len(jobs)} jobs'))
        
        # Create developers
        developers = self._create_developers(num_developers)
        self.stdout.write(self.style.SUCCESS(f'Created {len(developers)} developers'))
        
        # Calculate matches
        self.stdout.write('\nCalculating matches (this may take a while)...')
        self._calculate_all_matches(jobs, developers)
        
        # Print summary
        self._print_summary(companies, developers)

    def _clear_test_data(self):
        """Clear existing test users (emails ending with @test.reporecruit.com)"""
        from apps.matching.models import Match
        from apps.jobs.models import Job
        from apps.skills.models import Skill
        from apps.repositories.models import Repository
        
        # Delete matches first
        Match.objects.filter(developer__user__email__endswith='@test.reporecruit.com').delete()
        Match.objects.filter(job__company__user__email__endswith='@test.reporecruit.com').delete()
        
        # Delete jobs
        Job.objects.filter(company__user__email__endswith='@test.reporecruit.com').delete()
        
        # Delete developer skills
        Skill.objects.filter(developer__user__email__endswith='@test.reporecruit.com').delete()
        
        # Delete repositories
        Repository.objects.filter(developer__user__email__endswith='@test.reporecruit.com').delete()
        
        # Delete developer profiles
        Developer.objects.filter(user__email__endswith='@test.reporecruit.com').delete()
        
        # Delete company profiles
        Company.objects.filter(user__email__endswith='@test.reporecruit.com').delete()
        # Also delete orphaned companies (no user)
        Company.objects.filter(user__isnull=True).delete()
        
        # Delete users last
        User.objects.filter(email__endswith='@test.reporecruit.com').delete()

    def _create_companies(self):
        """Create company users and profiles."""
        companies = []
        
        for i, data in enumerate(COMPANY_DATA, 1):
            email = f"company{i}@test.reporecruit.com"
            password = "TestPass123!"
            
            # Skip if already exists with company profile
            try:
                user = User.objects.get(email=email)
                try:
                    company = user.company_profile
                    companies.append({
                        'company': company,
                        'email': email,
                        'password': password,
                        'name': data['name'],
                    })
                    self.stdout.write(f"  Skipped (exists): {data['name']} ({email})")
                    continue
                except Company.DoesNotExist:
                    # User exists but no company profile - delete and recreate
                    user.delete()
            except User.DoesNotExist:
                pass
            
            # Create user (this also creates a Company via signal)
            user = User.objects.create_user(
                email=email,
                password=password,
                user_type='company',
                is_email_verified=True,
            )
            
            # Update the auto-created company profile (signal creates it)
            company = user.company_profile
            company.name = data['name']
            company.description = data['description']
            company.website = data['website']
            company.size = data['size']
            company.industry = data['industry']
            company.headquarters = data['location']
            company.founded_year = random.randint(2005, 2022)
            company.save()
            
            companies.append({
                'company': company,
                'email': email,
                'password': password,
                'name': data['name'],
            })
            
            self.stdout.write(f"  Created company: {data['name']} ({email})")
        
        return companies

    def _create_jobs(self, companies):
        """Create job postings for companies."""
        jobs = []
        
        for company_data in companies:
            company = company_data['company']
            
            # Each company gets 2-4 job postings
            num_jobs = random.randint(2, 4)
            job_templates = random.sample(JOB_TEMPLATES, min(num_jobs, len(JOB_TEMPLATES)))
            
            for template in job_templates:
                # Skip if similar job exists
                if Job.objects.filter(company=company, title=template['title']).exists():
                    continue
                    
                location = company.headquarters if template['remote_option'] == 'onsite' else random.choice(LOCATIONS)
                
                job = Job.objects.create(
                    company=company,
                    title=template['title'],
                    description=template['description'],
                    job_type=template['job_type'],
                    experience_level=template['experience_level'],
                    years_experience=EXPERIENCE_YEARS[template['experience_level']][0],
                    location=location,
                    remote_option=template['remote_option'],
                    salary_min=template['salary_min'],
                    salary_max=template['salary_max'],
                    salary_currency='USD',
                    required_skills=template['required_skills'],
                    nice_to_have_skills=template['nice_to_have'],
                    is_active=True,
                    posted_at=timezone.now() - timedelta(days=random.randint(1, 30)),
                    benefits=['Health Insurance', 'Dental', 'Vision', '401k', 'Remote Work', 'Unlimited PTO'],
                )
                
                jobs.append(job)
                self.stdout.write(f"  Created job: {job.title} at {company.name}")
        
        return jobs

    def _create_developers(self, count):
        """Create developer users with profiles, repositories, and skills."""
        developers = []
        used_names = set()
        
        for i in range(1, count + 1):
            # Generate unique name
            attempts = 0
            while attempts < 100:
                first_name = random.choice(FIRST_NAMES)
                last_name = random.choice(LAST_NAMES)
                full_name = f"{first_name} {last_name}"
                if full_name not in used_names:
                    used_names.add(full_name)
                    break
                attempts += 1
            
            email = f"dev{i}@test.reporecruit.com"
            password = "TestPass123!"
            username = f"{first_name.lower()}{last_name.lower()}{random.randint(1, 999)}"
            
            # Skip if already exists
            if User.objects.filter(email=email).exists():
                self.stdout.write(f"  Skipped (exists): {email}")
                continue
            
            # Determine specialization and experience
            specialization = random.choice(list(TECH_STACKS.keys()))
            experience_level = random.choice(EXPERIENCE_LEVELS)
            years_range = EXPERIENCE_YEARS[experience_level]
            contribution_years = random.randint(years_range[0], years_range[1])
            
            # Create user (this also creates a Developer via signal)
            user = User.objects.create_user(
                email=email,
                password=password,
                user_type='developer',
                is_email_verified=True,
            )
            
            # Calculate scores based on experience
            base_score = {
                'junior': random.uniform(30, 50),
                'mid': random.uniform(50, 70),
                'senior': random.uniform(70, 85),
                'lead': random.uniform(80, 92),
                'principal': random.uniform(88, 98),
            }[experience_level]
            
            # Remote preference
            remote_pref = random.choice(['required', 'preferred', 'no_preference', 'onsite'])
            
            # Salary expectations based on experience
            salary_base = {
                'junior': (60000, 100000),
                'mid': (100000, 150000),
                'senior': (140000, 200000),
                'lead': (180000, 260000),
                'principal': (220000, 350000),
            }[experience_level]
            
            # Update the auto-created developer profile (signal creates it)
            developer = user.developer_profile
            developer.github_username = username
            developer.name = full_name
            developer.bio = f"{experience_level.capitalize()} {specialization} developer with {contribution_years} years of experience."
            developer.location = random.choice(LOCATIONS)
            developer.avatar_url = f"https://api.dicebear.com/7.x/avataaars/svg?seed={username}"
            developer.profile_url = f"https://github.com/{username}"
            developer.github_id = random.randint(1000000, 9999999)
            developer.total_repositories = random.randint(5, 50)
            developer.total_stars = random.randint(0, 500) * (1 if experience_level == 'junior' else 2 if experience_level == 'mid' else 5)
            developer.total_forks = random.randint(0, 100)
            developer.overall_score = round(base_score, 1)
            developer.contribution_years = contribution_years
            developer.experience_level = experience_level
            developer.specialization = specialization
            developer.profile_analyzed = True
            developer.analysis_date = timezone.now()
            developer.looking_for_job = random.random() > 0.2  # 80% looking for job
            developer.remote_preference = remote_pref
            developer.preferred_locations = [random.choice(LOCATIONS) for _ in range(random.randint(1, 3))]
            developer.expected_salary_min = salary_base[0] + random.randint(0, 20000)
            developer.expected_salary_max = salary_base[1] + random.randint(0, 30000)
            developer.salary_currency = 'USD'
            developer.profile_visibility = 'public'
            developer.save()
            
            # Create repositories
            self._create_repositories_for_developer(developer, specialization, experience_level)
            
            # Create skills
            self._create_skills_for_developer(developer, specialization, experience_level)
            
            developers.append({
                'developer': developer,
                'email': email,
                'password': password,
                'name': full_name,
                'specialization': specialization,
                'experience_level': experience_level,
            })
            
            if len(developers) % 10 == 0:
                self.stdout.write(f"  Created {len(developers)}/{count} developers...")
        
        return developers

    def _create_repositories_for_developer(self, developer, specialization, experience_level):
        """Create repositories for a developer."""
        tech_stack = TECH_STACKS[specialization]
        
        num_repos = {
            'junior': random.randint(3, 8),
            'mid': random.randint(8, 15),
            'senior': random.randint(12, 25),
            'lead': random.randint(15, 30),
            'principal': random.randint(20, 40),
        }[experience_level]
        
        for j in range(num_repos):
            # Select technologies
            main_lang = random.choice(tech_stack['languages'])
            frameworks = random.sample(tech_stack['frameworks'], min(2, len(tech_stack['frameworks'])))
            tools = random.sample(tech_stack['tools'], min(2, len(tech_stack['tools'])))
            
            # Generate repo name
            tech_name = main_lang.lower().replace(' ', '-').replace('#', 'sharp').replace('+', 'plus')
            name_template = random.choice(REPO_NAMES)
            repo_name = name_template.format(tech=tech_name)
            
            # Generate description
            desc_template = random.choice(REPO_DESCRIPTIONS)
            description = desc_template.format(tech=main_lang)
            
            # Languages distribution
            languages = {main_lang: random.randint(50000, 200000)}
            if random.random() > 0.5:
                other_langs = [l for l in tech_stack['languages'] if l != main_lang]
                if other_langs:
                    secondary = random.choice(other_langs)
                    languages[secondary] = random.randint(10000, 50000)
            
            # Quality score based on experience
            quality_base = {
                'junior': (40, 65),
                'mid': (55, 75),
                'senior': (65, 85),
                'lead': (75, 92),
                'principal': (82, 98),
            }[experience_level]
            
            created_at = timezone.now() - timedelta(days=random.randint(30, 365 * 5))
            
            Repository.objects.create(
                developer=developer,
                github_id=random.randint(100000000, 999999999),
                name=f"{repo_name}-{j+1}",
                full_name=f"{developer.github_username}/{repo_name}-{j+1}",
                description=description,
                html_url=f"https://github.com/{developer.github_username}/{repo_name}-{j+1}",
                languages=languages,
                topics=frameworks + tools + [main_lang.lower().replace('#', 'sharp').replace('+', 'plus')],
                stars=random.randint(0, 100) * (1 if experience_level == 'junior' else 3),
                forks=random.randint(0, 20),
                watchers=random.randint(0, 50),
                size_kb=random.randint(100, 10000),
                is_fork=random.random() < 0.1,
                created_at=created_at,
                updated_at=created_at + timedelta(days=random.randint(1, 365)),
                pushed_at=timezone.now() - timedelta(days=random.randint(1, 180)),
                quality_score=random.uniform(quality_base[0], quality_base[1]),
                analyzed_at=timezone.now(),
                total_commits=random.randint(10, 500),
                has_readme=True,
                has_tests=random.random() > 0.3,
                has_ci=random.random() > 0.5,
            )

    def _create_skills_for_developer(self, developer, specialization, experience_level):
        """Create skill entries for a developer."""
        tech_stack = TECH_STACKS[specialization]
        
        # Proficiency ranges by experience
        prof_range = {
            'junior': (30, 60),
            'mid': (50, 75),
            'senior': (65, 90),
            'lead': (75, 95),
            'principal': (85, 100),
        }[experience_level]
        
        # Add language skills
        num_langs = min(random.randint(2, 4), len(tech_stack['languages']))
        for lang in random.sample(tech_stack['languages'], num_langs):
            Skill.objects.create(
                developer=developer,
                name=lang,
                normalized_name=lang.lower().replace(' ', '-').replace('#', 'sharp').replace('+', 'plus'),
                skill_type='language',
                proficiency=random.randint(prof_range[0], prof_range[1]),
                project_count=random.randint(2, 15),
            )
        
        # Add framework skills
        num_frameworks = min(random.randint(2, 4), len(tech_stack['frameworks']))
        for framework in random.sample(tech_stack['frameworks'], num_frameworks):
            Skill.objects.create(
                developer=developer,
                name=framework,
                normalized_name=framework.lower().replace('.', '').replace(' ', '-'),
                skill_type='framework',
                proficiency=random.randint(prof_range[0], prof_range[1]),
                project_count=random.randint(1, 10),
            )
        
        # Add tool skills
        num_tools = min(random.randint(2, 4), len(tech_stack['tools']))
        for tool in random.sample(tech_stack['tools'], num_tools):
            Skill.objects.create(
                developer=developer,
                name=tool,
                normalized_name=tool.lower().replace(' ', '-'),
                skill_type='tool',
                proficiency=random.randint(max(prof_range[0] - 10, 20), prof_range[1] - 5),
                project_count=random.randint(1, 8),
            )

    def _calculate_all_matches(self, jobs, developers):
        """Calculate matches for all jobs."""
        from apps.matching.algorithm import calculate_and_save_match
        
        for job in jobs:
            try:
                match_count = 0
                
                for dev_data in developers:
                    developer = dev_data['developer']
                    if developer.looking_for_job:
                        try:
                            match = calculate_and_save_match(developer, job)
                            if match:
                                match_count += 1
                        except Exception:
                            pass
                
                self.stdout.write(f"  Job '{job.title}' matched with {match_count} developers")
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"  Error matching job {job.id}: {e}"))

    def _print_summary(self, companies, developers):
        """Print summary with login credentials."""
        self.stdout.write(self.style.SUCCESS('\n' + '=' * 70))
        self.stdout.write(self.style.SUCCESS('DATABASE SEEDING COMPLETE'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        
        self.stdout.write(self.style.SUCCESS('\n COMPANY ACCOUNTS:'))
        self.stdout.write('-' * 70)
        self.stdout.write(f"{'Email':<40} {'Company Name':<30}")
        self.stdout.write('-' * 70)
        for c in companies:
            self.stdout.write(f"{c['email']:<40} {c['name']:<30}")
        self.stdout.write(f"\nPassword for all companies: TestPass123!")
        
        self.stdout.write(self.style.SUCCESS('\n DEVELOPER ACCOUNTS:'))
        self.stdout.write('-' * 85)
        self.stdout.write(f"{'Email':<35} {'Name':<22} {'Level':<12} {'Stack':<15}")
        self.stdout.write('-' * 85)
        
        # Group by experience level for cleaner output
        by_level = {}
        for d in developers:
            level = d['experience_level']
            if level not in by_level:
                by_level[level] = []
            by_level[level].append(d)
        
        # Show first 3 of each level
        for level in EXPERIENCE_LEVELS:
            if level in by_level:
                self.stdout.write(f"\n  {level.upper()} ({len(by_level[level])} total):")
                for d in by_level[level][:3]:
                    self.stdout.write(f"  {d['email']:<35} {d['name']:<22} {d['experience_level']:<12} {d['specialization']:<15}")
                if len(by_level[level]) > 3:
                    self.stdout.write(f"  ... and {len(by_level[level]) - 3} more {level} developers")
        
        self.stdout.write(f"\nPassword for all developers: TestPass123!")
        
        self.stdout.write(self.style.SUCCESS('\n SUMMARY:'))
        self.stdout.write(f"  - Total Companies: {len(companies)}")
        self.stdout.write(f"  - Total Jobs: {Job.objects.filter(is_active=True).count()}")
        self.stdout.write(f"  - Total Developers: {Developer.objects.count()}")
        self.stdout.write(f"  - Total Repositories: {Repository.objects.count()}")
        self.stdout.write(f"  - Total Skills: {Skill.objects.count()}")
        
        from apps.matching.models import Match
        self.stdout.write(f"  - Total Matches: {Match.objects.count()}")
        
        self.stdout.write(self.style.SUCCESS('\nAll test accounts created successfully!'))
        self.stdout.write('   Use any email above with password: TestPass123!\n')
