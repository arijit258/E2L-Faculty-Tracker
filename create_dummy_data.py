"""
Dummy data creation script for Faculty Tracker
Run this after migrations to populate test data
"""

import random
from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction


def create_dummy_data():
    """Create dummy data for testing the Faculty Tracker system"""
    
    print("Creating dummy data...")
    
    try:
        from django.contrib.auth.models import User
        from faculty.models import Program, Subject, Department, Teacher, Session, Room
        from accounts.models import TeacherProfile, SubjectAdditionRequest, ClassLog
        
        # Clear existing data
        print("Clearing existing data...")
        ClassLog.objects.all().delete()
        SubjectAdditionRequest.objects.all().delete()
        TeacherProfile.objects.all().delete()
        Session.objects.all().delete()
        Subject.objects.all().delete()
        Teacher.objects.all().delete()
        Program.objects.all().delete()
        Department.objects.all().delete()
        Room.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        
        # Create Departments
        print("Creating departments...")
        departments = [
            ('CSE', 'Computer Science & Engineering'),
            ('IT', 'Information Technology'),
            ('ECE', 'Electronics & Communication Engineering'),
            ('ME', 'Mechanical Engineering'),
            ('CE', 'Civil Engineering'),
        ]
        
        dept_objects = []
        for code, name in departments:
            dept = Department.objects.create(
                name=name,
                code=code,
                description=f'Department of {name}'
            )
            dept_objects.append(dept)
            print(f"  Created department: {name}")
        
        # Create Programs
        print("Creating programs...")
        programs_data = [
            ('Computer Science Engineering', 'CSE', 'CSE'),
            ('Information Technology', 'IT', 'IT'),
            ('Electronics & Communication', 'ECE', 'ECE'),
            ('Mechanical Engineering', 'ME', 'ME'),
            ('Civil Engineering', 'CE', 'CE'),
            ('Data Science', 'DS', 'CSE'),
            ('Artificial Intelligence', 'AI', 'CSE'),
        ]
        
        prog_objects = []
        for name, code, dept_code in programs_data:
            dept = Department.objects.get(code=dept_code)
            program = Program.objects.create(
                name=name,
                code=code,
                department=dept,
                description=f'{name} Program'
            )
            prog_objects.append(program)
            print(f"  Created program: {name}")
        
        # Create Rooms
        print("Creating rooms...")
        rooms_data = [
            ('101', 'Building A', 50),
            ('102', 'Building A', 50),
            ('201', 'Building B', 60),
            ('301', 'Building C', 40),
            ('401', 'Building D', 30),
            ('LAB1', 'Building A', 30),
            ('LAB2', 'Building B', 30),
        ]
        
        for room_no, building, capacity in rooms_data:
            Room.objects.create(
                room_number=room_no,
                building=building,
                capacity=capacity
            )
            print(f"  Created room: {room_no}, {building}")
        
        # Create Teachers (users with profiles)
        print("Creating teachers...")
        teachers_data = [
            ('John', 'Smith', 'john.smith@email.com', 'CSE', 'Ph.D', 'Machine Learning', 5),
            ('Sarah', 'Johnson', 'sarah.j@email.com', 'CSE', 'M.Tech', 'Data Structures', 3),
            ('Michael', 'Brown', 'michael.b@email.com', 'IT', 'Ph.D', 'Web Technologies', 7),
            ('Emily', 'Davis', 'emily.d@email.com', 'ECE', 'M.Tech', 'Signal Processing', 4),
            ('David', 'Wilson', 'david.w@email.com', 'ME', 'Ph.D', 'Thermodynamics', 6),
            ('Lisa', 'Anderson', 'lisa.a@email.com', 'CSE', 'M.Tech', 'Database Systems', 2),
            ('James', 'Taylor', 'james.t@email.com', 'CE', 'M.Tech', 'Structural Analysis', 8),
            ('Jennifer', 'Martinez', 'jennifer.m@email.com', 'IT', 'Ph.D', 'Cloud Computing', 4),
        ]
        
        teacher_profiles = []
        for first_name, last_name, email, dept_code, qual, spec, exp in teachers_data:
            dept = Department.objects.get(code=dept_code)
            user = User.objects.create_user(
                username=email.split('@')[0],
                email=email,
                password='teacher123',
                first_name=first_name,
                last_name=last_name
            )
            
            profile = TeacherProfile.objects.create(
                user=user,
                department=dept.name,
                qualification=qual,
                specialization=spec,
                experience_years=exp,
                hourly_rate=random.randint(500, 1500) / 100,
                is_approved=True,  # Auto-approve for testing
                approval_date=timezone.now(),
            )
            teacher_profiles.append(profile)
            print(f"  Created teacher: {first_name} {last_name}")
        
        # Create Subjects
        print("Creating subjects...")
        subjects_data = [
            ('Python Programming', 'CS101', 'theory', 1, 4, 'CSE', 'CSE'),
            ('Data Structures', 'CS102', 'both', 2, 4, 'CSE', 'CSE'),
            ('Database Management', 'CS201', 'theory', 3, 3, 'CSE', 'CSE'),
            ('Machine Learning', 'CS301', 'both', 4, 4, 'CSE', 'CSE'),
            ('Web Development', 'IT101', 'both', 1, 4, 'IT', 'IT'),
            ('Cloud Computing', 'IT201', 'theory', 3, 3, 'IT', 'IT'),
            ('Digital Electronics', 'EC101', 'both', 1, 4, 'ECE', 'ECE'),
            ('Signal Processing', 'EC201', 'theory', 3, 4, 'ECE', 'ECE'),
            ('Engineering Mechanics', 'ME101', 'theory', 1, 3, 'ME', 'ME'),
            ('Thermodynamics', 'ME201', 'theory', 3, 4, 'ME', 'ME'),
            ('Structural Analysis', 'CE201', 'theory', 3, 4, 'CE', 'CE'),
            ('Concrete Technology', 'CE301', 'practical', 5, 3, 'CE', 'CE'),
        ]
        
        subject_objects = []
        for name, code, s_type, sem, credits, prog_code, dept_code in subjects_data:
            program = Program.objects.get(code=prog_code)
            subject = Subject.objects.create(
                name=name,
                code=code,
                subject_type=s_type,
                semester=sem,
                credits=credits,
                program=program,
                description=f'{name} course material'
            )
            subject_objects.append(subject)
            print(f"  Created subject: {name}")
        
        # Create Sessions
        print("Creating sessions...")
        rooms = Room.objects.all()
        today = datetime.now().date()
        
        for i, subject in enumerate(subject_objects[:8]):  # Create sessions for first 8 subjects
            for week in range(4):  # 4 weeks of sessions
                session_date = today + timedelta(weeks=week, days=random.randint(0, 4))
                
                # Random teacher teaching this subject
                teacher = random.choice(teacher_profiles)
                
                Session.objects.create(
                    subject=subject,
                    teacher=teacher.user,
                    room=random.choice(rooms),
                    day_of_week=random.randint(0, 5),
                    start_time=f'{random.randint(8, 15)}:00',
                    end_time=f'{random.randint(9, 16)}:00',
                    session_type='regular'
                )
        
        print(f"  Created sessions")
        
        # Create Class Logs
        print("Creating class logs...")
        for profile in teacher_profiles:
            # Create 5-15 class logs for each teacher
            num_logs = random.randint(5, 15)
            for _ in range(num_logs):
                log_date = today - timedelta(days=random.randint(0, 30))
                start_hour = random.randint(8, 15)
                end_hour = start_hour + random.randint(1, 3)
                
                ClassLog.objects.create(
                    teacher=profile,
                    subject=random.choice(subject_objects),
                    date=log_date,
                    start_time=f'{start_hour}:00',
                    end_time=f'{end_hour}:00',
                    duration=end_hour - start_hour,
                    topics_covered=f"Covered chapters {random.randint(1, 10)} and {random.randint(11, 20)}",
                    room=f"Room {random.randint(100, 400)}",
                    status=random.choice(['completed', 'completed', 'completed', 'scheduled', 'cancelled']),
                    notes='Good class participation'
                )
        
        print(f"  Created class logs")
        
        # Create Pending Subject Requests
        print("Creating subject requests...")
        requests_data = [
            ('Blockchain Technology', 'CS401', 'theory', 4, 3, 'CSE', 'Learning blockchain fundamentals'),
            ('DevOps Practices', 'IT301', 'both', 4, 4, 'IT', 'CI/CD and automation'),
            ('IoT Fundamentals', 'EC301', 'both', 4, 3, 'ECE', 'Internet of Things concepts'),
        ]
        
        for name, code, s_type, sem, credits, prog_code, reason in requests_data:
            program = Program.objects.get(code=prog_code)
            teacher = random.choice(teacher_profiles)
            
            SubjectAdditionRequest.objects.create(
                teacher=teacher,
                program=program,
                subject_name=name,
                subject_code=code,
                subject_type=s_type,
                semester=sem,
                credits=credits,
                reason=reason,
                status='pending'
            )
        
        print(f"  Created subject requests")
        
        print("\n" + "="*50)
        print("Dummy data created successfully!")
        print("="*50)
        print("\nTest Accounts:")
        print("  Admin: Use your superuser credentials")
        print("  Teacher: teacher1@email.com / teacher123")
        print("  Teachers are auto-approved for testing")
        print("\nEndpoints:")
        print("  /admin/ - Admin panel")
        print("  /accounts/login/ - Login page")
        print("  /accounts/signup/ - Teacher registration")
        print("  /accounts/owner/dashboard/ - Admin dashboard")
        print("  /accounts/teacher/dashboard/ - Teacher dashboard")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    import os
    import django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'faculty_tracker.settings')
    django.setup()
    create_dummy_data()
