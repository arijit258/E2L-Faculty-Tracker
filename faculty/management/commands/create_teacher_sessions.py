"""
Django management command to create 10 teachers with 10 sessions each.
Run with: python manage.py create_teacher_sessions --clear

Features:
- Creates 10 teachers with User accounts and TeacherProfiles for login
- Creates 10 sessions per teacher (100 total sessions) with random dates in January 2026
- Outputs login credentials for all teachers
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta, date
import random
from faculty.models import Department, Teacher, Program, Subject, Session, ClassRoom
from accounts.models import TeacherProfile


class Command(BaseCommand):
    help = 'Create 10 teachers with login credentials and 10 sessions each (random dates in January 2026)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing teacher and session data before creating new data'
        )

    def handle(self, *args, **options):
        clear_data = options['clear']

        self.stdout.write(self.style.NOTICE('=' * 70))
        self.stdout.write(self.style.NOTICE('Creating 10 Teachers with 10 Sessions Each'))
        self.stdout.write(self.style.NOTICE('Sessions dated: January 1-31, 2026'))
        self.stdout.write(self.style.NOTICE('=' * 70))

        # Clear existing data if requested
        if clear_data:
            self.clear_data()
            self.stdout.write(self.style.WARNING('Cleared existing teacher and session data.'))

        # Create required data
        self.create_departments()
        self.create_classrooms()
        self.create_programs()
        self.create_subjects()

        # Create 10 teachers with login credentials
        credentials_report = self.create_teachers(10)

        # Create 10 sessions per teacher (100 total) with random dates in January 2026
        self.create_sessions_per_teacher(10)

        # Print login credentials
        self.print_credentials(credentials_report)

        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('Dummy data created successfully!'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.HTTP_INFO(f'\nSummary:'))
        self.stdout.write(self.style.HTTP_INFO(f'  - {Department.objects.count()} Departments'))
        self.stdout.write(self.style.HTTP_INFO(f'  - {Program.objects.count()} Programs'))
        self.stdout.write(self.style.HTTP_INFO(f'  - {Subject.objects.count()} Subjects'))
        self.stdout.write(self.style.HTTP_INFO(f'  - {Teacher.objects.count()} Teachers'))
        self.stdout.write(self.style.HTTP_INFO(f'  - {Session.objects.count()} Sessions'))
        self.stdout.write(self.style.HTTP_INFO(f'\nAll teachers are automatically approved.'))
        self.stdout.write(self.style.HTTP_INFO(f'All sessions are dated in January 2026.'))
        self.stdout.write(self.style.HTTP_INFO('\nRun: python manage.py runserver'))

    def clear_data(self):
        """Clear existing teacher and session data"""
        Session.objects.all().delete()
        TeacherProfile.objects.all().delete()
        Teacher.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        Subject.objects.all().delete()
        Program.objects.all().delete()
        ClassRoom.objects.all().delete()
        Department.objects.all().delete()
        self.stdout.write(self.style.WARNING('Cleared all existing data...'))

    def create_departments(self):
        """Create department records"""
        self.stdout.write(self.style.HTTP_INFO('\nCreating Departments...'))

        departments_data = [
            {'name': 'Computer Science', 'description': 'Computer Science and Engineering'},
            {'name': 'Information Technology', 'description': 'IT and Software Development'},
            {'name': 'Electronics & Communication', 'description': 'Electronics and Communication Engineering'},
            {'name': 'Mechanical Engineering', 'description': 'Mechanical Engineering'},
            {'name': 'Civil Engineering', 'description': 'Civil Engineering'},
        ]

        for dept_data in departments_data:
            dept, created = Department.objects.get_or_create(
                name=dept_data['name'],
                defaults=dept_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Created: {dept.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'  Already exists: {dept.name}'))

    def create_classrooms(self):
        """Create classroom records"""
        self.stdout.write(self.style.HTTP_INFO('\nCreating Classrooms...'))

        classrooms_data = [
            {'name': 'Room 101', 'building': 'Building A', 'capacity': 50},
            {'name': 'Room 102', 'building': 'Building A', 'capacity': 50},
            {'name': 'Room 201', 'building': 'Building B', 'capacity': 60},
            {'name': 'Room 301', 'building': 'Building C', 'capacity': 40},
            {'name': 'Room 401', 'building': 'Building D', 'capacity': 30},
            {'name': 'Lab 1', 'building': 'Building A', 'capacity': 30},
            {'name': 'Lab 2', 'building': 'Building B', 'capacity': 30},
            {'name': 'Lab 3', 'building': 'Building C', 'capacity': 25},
        ]

        for room_data in classrooms_data:
            room, created = ClassRoom.objects.get_or_create(
                name=room_data['name'],
                defaults={
                    'building': room_data['building'],
                    'capacity': room_data['capacity'],
                    'room_type': 'classroom'
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Created: {room.name}, {room.building}'))
            else:
                self.stdout.write(self.style.WARNING(f'  Already exists: {room.name}'))

    def create_programs(self):
        """Create program records"""
        self.stdout.write(self.style.HTTP_INFO('\nCreating Programs...'))

        programs_data = [
            {'name': 'Computer Science Engineering', 'code': 'CSE', 'program_type': 'btech'},
            {'name': 'Information Technology', 'code': 'IT', 'program_type': 'btech'},
            {'name': 'Electronics & Communication', 'code': 'ECE', 'program_type': 'btech'},
            {'name': 'Mechanical Engineering', 'code': 'ME', 'program_type': 'btech'},
            {'name': 'Civil Engineering', 'code': 'CE', 'program_type': 'btech'},
        ]

        for prog_data in programs_data:
            prog, created = Program.objects.get_or_create(
                code=prog_data['code'],
                defaults={
                    'name': prog_data['name'],
                    'description': f"{prog_data['name']} Program",
                    'program_type': prog_data['program_type'],
                    'duration_years': 4
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Created: {prog.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'  Already exists: {prog.name}'))

    def create_subjects(self):
        """Create subjects for each program"""
        self.stdout.write(self.style.HTTP_INFO('\nCreating Subjects...'))

        subjects_data = [
            ('Python Programming', 'CS101', 'theory', 1, 4, 'CSE'),
            ('Data Structures', 'CS102', 'both', 2, 4, 'CSE'),
            ('Machine Learning', 'CS301', 'both', 4, 4, 'CSE'),
            ('Web Development', 'IT101', 'both', 1, 4, 'IT'),
            ('Cloud Computing', 'IT201', 'theory', 3, 3, 'IT'),
            ('Digital Electronics', 'EC101', 'both', 1, 4, 'ECE'),
            ('Signal Processing', 'EC201', 'theory', 3, 4, 'ECE'),
            ('Engineering Mechanics', 'ME101', 'theory', 1, 3, 'ME'),
            ('Thermodynamics', 'ME201', 'theory', 3, 4, 'ME'),
            ('Structural Analysis', 'CE201', 'theory', 3, 4, 'CE'),
        ]

        created_count = 0
        for name, code, s_type, sem, credits, prog_code in subjects_data:
            try:
                program = Program.objects.get(code=prog_code)
                subject, created = Subject.objects.get_or_create(
                    code=code,
                    program=program,
                    defaults={
                        'name': name,
                        'subject_type': s_type,
                        'semester': sem,
                        'credits': credits,
                        'description': f'{name} course material'
                    }
                )
                if created:
                    created_count += 1
                    self.stdout.write(self.style.SUCCESS(f'  Created: {name}'))
                else:
                    self.stdout.write(self.style.WARNING(f'  Already exists: {name}'))
            except Program.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'  Program not found: {prog_code}'))

        self.stdout.write(self.style.SUCCESS(f'  Created {created_count} subjects'))

    def create_teachers(self, count):
        """Create teacher records with User accounts and login credentials"""
        self.stdout.write(self.style.HTTP_INFO(f'\nCreating {count} Teachers with Login Credentials...'))

        teachers_data = [
            {'first_name': 'John', 'last_name': 'Anderson', 'email': 'john.anderson@faculty.edu',
             'department': 'Computer Science', 'qualification': 'Ph.D', 'specialization': 'Artificial Intelligence'},
            {'first_name': 'Sarah', 'last_name': 'Mitchell', 'email': 'sarah.mitchell@faculty.edu',
             'department': 'Information Technology', 'qualification': 'M.Tech', 'specialization': 'Data Science'},
            {'first_name': 'Michael', 'last_name': 'Roberts', 'email': 'michael.roberts@faculty.edu',
             'department': 'Electronics & Communication', 'qualification': 'Ph.D', 'specialization': 'Embedded Systems'},
            {'first_name': 'Emily', 'last_name': 'Thompson', 'email': 'emily.thompson@faculty.edu',
             'department': 'Computer Science', 'qualification': 'M.Tech', 'specialization': 'Cybersecurity'},
            {'first_name': 'David', 'last_name': 'Garcia', 'email': 'david.garcia@faculty.edu',
             'department': 'Mechanical Engineering', 'qualification': 'Ph.D', 'specialization': 'Robotics'},
            {'first_name': 'Jennifer', 'last_name': 'Martinez', 'email': 'jennifer.martinez@faculty.edu',
             'department': 'Civil Engineering', 'qualification': 'M.Tech', 'specialization': 'Structural Engineering'},
            {'first_name': 'James', 'last_name': 'Wilson', 'email': 'james.wilson@faculty.edu',
             'department': 'Information Technology', 'qualification': 'Ph.D', 'specialization': 'Cloud Computing'},
            {'first_name': 'Lisa', 'last_name': 'Brown', 'email': 'lisa.brown@faculty.edu',
             'department': 'Computer Science', 'qualification': 'M.Tech', 'specialization': 'Machine Learning'},
            {'first_name': 'Robert', 'last_name': 'Taylor', 'email': 'robert.taylor@faculty.edu',
             'department': 'Electronics & Communication', 'qualification': 'Ph.D', 'specialization': 'VLSI Design'},
            {'first_name': 'Amanda', 'last_name': 'Davis', 'email': 'amanda.davis@faculty.edu',
             'department': 'Mechanical Engineering', 'qualification': 'M.Tech', 'specialization': 'CAD/CAM'},
        ]

        departments = list(Department.objects.all())
        credentials_report = []

        for i, data in enumerate(teachers_data):
            # Generate password
            password = f"Teacher@{i + 1:03d}"

            # Create username from email
            username = data['email'].split('@')[0]

            # Check if user already exists
            if User.objects.filter(username=username).exists():
                self.stdout.write(self.style.WARNING(f'  Skipping: User {username} already exists'))
                continue

            # Create User account
            user = User.objects.create_user(
                username=username,
                email=data['email'],
                password=password,
                first_name=data['first_name'],
                last_name=data['last_name']
            )

            # Create Teacher profile
            dept = departments[i % len(departments)] if departments else None
            teacher = Teacher.objects.create(
                first_name=data['first_name'],
                last_name=data['last_name'],
                email=data['email'],
                phone=f"555-{1000 + i}",
                qualification=data['qualification'],
                specialization=data['specialization'],
                experience_years=random.randint(2, 15),
                hourly_rate=random.uniform(500, 2000),
                employee_id=f"T{str(i + 1).zfill(3)}",
                status='active'
            )
            
            # Add department using ManyToMany relationship
            if dept:
                teacher.departments.add(dept)

            # Create TeacherProfile (for accounts app login)
            profile = TeacherProfile.objects.get(user=user)
            profile.department = data['department']
            profile.qualification = data['qualification']
            profile.specialization = data['specialization']
            profile.experience_years = teacher.experience_years
            profile.hourly_rate = teacher.hourly_rate
            profile.is_approved = True
            profile.employee_id = teacher.employee_id
            profile.save()

            # Store credentials for report
            credentials_report.append({
                'name': f"{data['first_name']} {data['last_name']}",
                'username': username,
                'password': password,
                'email': data['email'],
                'employee_id': teacher.employee_id
            })

            self.stdout.write(self.style.SUCCESS(f'  Created: {teacher.full_name} (User: {username})'))

        self.stdout.write(self.style.SUCCESS(f'  Created {len(credentials_report)} teachers with login credentials'))

        return credentials_report

    def create_sessions_per_teacher(self, sessions_per_teacher):
        """Create exactly 10 sessions for each teacher with random dates in January 2026"""
        self.stdout.write(self.style.HTTP_INFO(f'\nCreating {sessions_per_teacher} sessions per teacher (January 2026)...'))

        teachers = list(Teacher.objects.filter(status='active'))
        rooms = list(ClassRoom.objects.all())
        subjects = list(Subject.objects.all())

        if not teachers:
            self.stdout.write(self.style.ERROR('  No teachers found.'))
            return

        # January 2026 date range
        jan_2026_start = date(2026, 1, 1)
        jan_2026_end = date(2026, 1, 31)
        days_in_january = (jan_2026_end - jan_2026_start).days + 1

        # Days of the week mapping
        days_of_week = [
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
        ]

        time_slots = [
            ('08:00', '09:00', 1.0),
            ('09:00', '10:00', 1.0),
            ('10:00', '11:00', 1.0),
            ('11:00', '12:00', 1.0),
            ('13:00', '14:00', 1.0),
            ('14:00', '15:00', 1.0),
            ('15:00', '16:00', 1.0),
            ('09:00', '11:00', 2.0),
            ('10:00', '12:00', 2.0),
            ('13:00', '15:00', 2.0),
            ('14:00', '16:00', 2.0),
        ]

        total_sessions = 0

        for teacher in teachers:
            created_for_teacher = 0

            for session_num in range(1, sessions_per_teacher + 1):
                # Random date in January 2026
                random_days = random.randint(0, days_in_january - 1)
                session_date = jan_2026_start + timedelta(days=random_days)

                # Get day of week
                day_idx = session_date.weekday()
                if day_idx > 5:  # Skip Sunday
                    day_idx = 5
                day_name, day_display = days_of_week[day_idx]

                # Random time slot
                start_time_str, end_time_str, duration = random.choice(time_slots)
                start_time = datetime.strptime(start_time_str, '%H:%M').time()
                end_time = datetime.strptime(end_time_str, '%H:%M').time()

                # Pick random subject
                subject = random.choice(subjects)

                # Pick random room
                room = random.choice(rooms) if rooms else None

                # Create session
                session = Session.objects.create(
                    teacher=teacher,
                    subject=subject,
                    date=session_date,
                    day_of_week=day_name,
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    room=f"{room.name}, {room.building}" if room else "Room TBD",
                    status='completed',
                    notes=f'Class for {subject.name}'
                )

                created_for_teacher += 1
                total_sessions += 1

            self.stdout.write(self.style.SUCCESS(f'  {teacher.full_name}: {created_for_teacher} sessions created'))

        self.stdout.write(self.style.SUCCESS(f'\n  Total sessions created: {total_sessions}'))
        self.stdout.write(self.style.SUCCESS(f'  Date range: January 1-31, 2026'))

    def print_credentials(self, credentials_report):
        """Print login credentials for all teachers"""
        self.stdout.write(self.style.HTTP_INFO('\n' + '=' * 70))
        self.stdout.write(self.style.HTTP_INFO('LOGIN CREDENTIALS FOR ALL TEACHERS'))
        self.stdout.write(self.style.HTTP_INFO('=' * 70))
        self.stdout.write(self.style.HTTP_INFO(f"{'#':<3} {'Name':<25} {'Username':<20} {'Password':<15} {'Email'}"))
        self.stdout.write(self.style.HTTP_INFO('-' * 100))

        for idx, cred in enumerate(credentials_report, 1):
            self.stdout.write(self.style.HTTP_INFO(
                f"{idx:<3} {cred['name']:<25} {cred['username']:<20} {cred['password']:<15} {cred['email']}"
            ))

        self.stdout.write(self.style.HTTP_INFO('=' * 70))
        self.stdout.write(self.style.SUCCESS('All teachers are automatically approved and can log in immediately.'))
        self.stdout.write(self.style.HTTP_INFO('Login URL: http://127.0.0.1:8000/accounts/login/'))
        self.stdout.write(self.style.HTTP_INFO('=' * 70 + '\n'))
