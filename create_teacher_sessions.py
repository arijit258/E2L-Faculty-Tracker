"""
Script to create 10 teachers with 10 sessions each (random dates in January 2026)
with login credentials

Run this script from the faculty_tracker directory:
    python create_teacher_sessions.py

Make sure migrations are applied first!
"""

import os
import sys
import random
from datetime import date, timedelta

# Get the directory where this script is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# Add the script directory to Python path
sys.path.insert(0, SCRIPT_DIR)

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'faculty_tracker.settings')

import django
django.setup()

from django.contrib.auth.models import User
from faculty.models import Program, Subject, Department, Teacher, Session, ClassRoom
from accounts.models import TeacherProfile


def generate_teacher_credentials():
    """Generate 10 unique teacher data sets with credentials"""
    
    teachers_data = [
        {
            'first_name': 'John',
            'last_name': 'Anderson',
            'email': 'john.anderson@faculty.edu',
            'department': 'Computer Science',
            'qualification': 'Ph.D',
            'specialization': 'Artificial Intelligence',
            'employee_id': 'T001'
        },
        {
            'first_name': 'Sarah',
            'last_name': 'Mitchell',
            'email': 'sarah.mitchell@faculty.edu',
            'department': 'Information Technology',
            'qualification': 'M.Tech',
            'specialization': 'Data Science',
            'employee_id': 'T002'
        },
        {
            'first_name': 'Michael',
            'last_name': 'Roberts',
            'email': 'michael.roberts@faculty.edu',
            'department': 'Electronics & Communication',
            'qualification': 'Ph.D',
            'specialization': 'Embedded Systems',
            'employee_id': 'T003'
        },
        {
            'first_name': 'Emily',
            'last_name': 'Thompson',
            'email': 'emily.thompson@faculty.edu',
            'department': 'Computer Science',
            'qualification': 'M.Tech',
            'specialization': 'Cybersecurity',
            'employee_id': 'T004'
        },
        {
            'first_name': 'David',
            'last_name': 'Garcia',
            'email': 'david.garcia@faculty.edu',
            'department': 'Mechanical Engineering',
            'qualification': 'Ph.D',
            'specialization': 'Robotics',
            'employee_id': 'T005'
        },
        {
            'first_name': 'Jennifer',
            'last_name': 'Martinez',
            'email': 'jennifer.martinez@faculty.edu',
            'department': 'Civil Engineering',
            'qualification': 'M.Tech',
            'specialization': 'Structural Engineering',
            'employee_id': 'T006'
        },
        {
            'first_name': 'James',
            'last_name': 'Wilson',
            'email': 'james.wilson@faculty.edu',
            'department': 'Information Technology',
            'qualification': 'Ph.D',
            'specialization': 'Cloud Computing',
            'employee_id': 'T007'
        },
        {
            'first_name': 'Lisa',
            'last_name': 'Brown',
            'email': 'lisa.brown@faculty.edu',
            'department': 'Computer Science',
            'qualification': 'M.Tech',
            'specialization': 'Machine Learning',
            'employee_id': 'T008'
        },
        {
            'first_name': 'Robert',
            'last_name': 'Taylor',
            'email': 'robert.taylor@faculty.edu',
            'department': 'Electronics & Communication',
            'qualification': 'Ph.D',
            'specialization': 'VLSI Design',
            'employee_id': 'T009'
        },
        {
            'first_name': 'Amanda',
            'last_name': 'Davis',
            'email': 'amanda.davis@faculty.edu',
            'department': 'Mechanical Engineering',
            'qualification': 'M.Tech',
            'specialization': 'CAD/CAM',
            'employee_id': 'T010'
        },
    ]
    
    return teachers_data


def get_random_time():
    """Generate random start and end times for a session"""
    start_hour = random.choice([8, 9, 10, 11, 13, 14, 15])
    duration = random.choice([1, 1.5, 2, 2.5, 3])
    end_hour = start_hour + int(duration)
    end_minute = 30 if duration % 1 == 0.5 else 0
    
    # Format times as HH:MM
    start_min = '30' if (start_hour % 1 == 0.5) else '00'
    end_min = f"{end_minute:02d}"
    
    start_time = f"{start_hour:02d}:{start_min}"
    end_time = f"{end_hour:02d}:{end_min}"
    
    return start_time, end_time, duration


def create_dummy_teachers_and_sessions():
    """Create 10 teachers with 10 sessions each (random dates in January 2026)"""
    
    print("=" * 70)
    print("Creating Teachers and Sessions for January 2026")
    print("=" * 70)
    print()
    
    try:
        # Delete existing data to avoid conflicts
        print("Cleaning up existing data...")
        Session.objects.all().delete()
        TeacherProfile.objects.all().delete()
        Teacher.objects.all().delete()
        User.objects.filter(is_superuser=False).delete()
        print("Cleanup complete.\n")
        
        # Create or get departments
        print("Setting up departments...")
        department_names = [
            'Computer Science',
            'Information Technology',
            'Electronics & Communication',
            'Mechanical Engineering',
            'Civil Engineering',
        ]
        
        dept_objects = {}
        for name in department_names:
            dept, created = Department.objects.get_or_create(
                name=name,
                defaults={'description': f'Department of {name}'}
            )
            dept_objects[name] = dept
            print(f"  {'Created' if created else 'Found'}: {name}")
        print()
        
        # Create or get programs
        print("Setting up programs...")
        programs_data = [
            ('Computer Science Engineering', 'CSE'),
            ('Information Technology', 'IT'),
            ('Electronics & Communication', 'ECE'),
            ('Mechanical Engineering', 'ME'),
            ('Civil Engineering', 'CE'),
        ]
        
        prog_objects = {}
        for name, code in programs_data:
            prog, created = Program.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'description': f'{name} Program',
                    'program_type': 'btech',
                    'duration_years': 4
                }
            )
            prog_objects[code] = prog
            print(f"  {'Created' if created else 'Found'}: {name}")
        print()
        
        # Create or get subjects
        print("Setting up subjects...")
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
        
        subject_objects = []
        for name, code, s_type, sem, credits, prog_code in subjects_data:
            prog = prog_objects[prog_code]
            subj, created = Subject.objects.get_or_create(
                code=code,
                program=prog,
                defaults={
                    'name': name,
                    'subject_type': s_type,
                    'semester': sem,
                    'credits': credits,
                    'description': f'{name} course material'
                }
            )
            subject_objects.append(subj)
            print(f"  {'Created' if created else 'Found'}: {name}")
        print()
        
        # Create or get classrooms
        print("Setting up classrooms...")
        rooms_data = [
            ('Room 101', 'Building A', 50),
            ('Room 102', 'Building A', 50),
            ('Room 201', 'Building B', 60),
            ('Room 301', 'Building C', 40),
            ('Room 401', 'Building D', 30),
            ('Lab 1', 'Building A', 30),
            ('Lab 2', 'Building B', 30),
            ('Lab 3', 'Building C', 25),
        ]
        
        room_objects = []
        for room_name, building, capacity in rooms_data:
            room, created = ClassRoom.objects.get_or_create(
                name=room_name,
                defaults={
                    'building': building,
                    'capacity': capacity,
                    'room_type': 'classroom'
                }
            )
            room_objects.append(room)
            print(f"  {'Created' if created else 'Found'}: {room_name}, {building}")
        print()
        
        # Generate teacher data
        teachers_data = generate_teacher_credentials()
        
        # Days of the week mapping
        days_of_week = [
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
        ]
        
        # January 2026 date range
        jan_2026_start = date(2026, 1, 1)
        jan_2026_end = date(2026, 1, 31)
        days_in_january = (jan_2026_end - jan_2026_start).days + 1
        
        print("=" * 70)
        print("Creating Teachers")
        print("=" * 70)
        print()
        
        # Create teachers and their sessions
        created_teachers = []
        credentials_report = []
        
        for idx, teacher_info in enumerate(teachers_data, 1):
            print(f"Creating Teacher {idx}: {teacher_info['first_name']} {teacher_info['last_name']}")
            
            # Generate password
            password = f"Teacher@{idx:03d}"
            
            # Create user
            username = teacher_info['email'].split('@')[0]
            user = User.objects.create_user(
                username=username,
                email=teacher_info['email'],
                password=password,
                first_name=teacher_info['first_name'],
                last_name=teacher_info['last_name']
            )
            
            # Create teacher profile
            dept = dept_objects.get(teacher_info['department'], dept_objects['Computer Science'])
            teacher = Teacher.objects.create(
                first_name=teacher_info['first_name'],
                last_name=teacher_info['last_name'],
                email=teacher_info['email'],
                phone=f"555-{1000 + idx}",
                department=dept,
                qualification=teacher_info['qualification'],
                specialization=teacher_info['specialization'],
                experience_years=random.randint(2, 15),
                hourly_rate=random.uniform(500, 2000),
                employee_id=teacher_info['employee_id'],
                status='active'
            )
            
            # Create teacher profile (for accounts app) - signal auto-creates, just update it
            profile = TeacherProfile.objects.get(user=user)
            profile.department = teacher_info['department']
            profile.qualification = teacher_info['qualification']
            profile.specialization = teacher_info['specialization']
            profile.experience_years = teacher.experience_years
            profile.hourly_rate = teacher.hourly_rate
            profile.is_approved = True
            profile.employee_id = teacher_info['employee_id']
            profile.save()
            
            created_teachers.append({
                'user': user,
                'teacher': teacher,
                'profile': profile
            })
            
            # Store credentials for report
            credentials_report.append({
                'name': f"{teacher_info['first_name']} {teacher_info['last_name']}",
                'email': teacher_info['email'],
                'username': username,
                'password': password,
                'employee_id': teacher_info['employee_id']
            })
            
            print(f"  User created: {username}")
            print(f"  Profile created")
            
            # Create 10 sessions for this teacher
            print(f"  Creating 10 sessions...")
            
            session_dates = []
            for session_num in range(1, 11):
                # Random date in January 2026
                random_days = random.randint(0, days_in_january - 1)
                session_date = jan_2026_start + timedelta(days=random_days)
                
                # Get day of week
                day_idx = session_date.weekday()
                if day_idx > 5:  # Skip Sunday
                    day_idx = 5
                day_name, day_display = days_of_week[day_idx]
                
                # Generate random time
                start_time, end_time, duration = get_random_time()
                
                # Pick random subject
                subject = random.choice(subject_objects)
                
                # Pick random room
                room = random.choice(room_objects)
                
                # Create session
                session = Session.objects.create(
                    teacher=teacher,
                    subject=subject,
                    date=session_date,
                    day_of_week=day_name,
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    room=f"{room.name}, {room.building}",
                    status='completed'
                )
                
                session_dates.append({
                    'number': session_num,
                    'date': session_date.strftime('%Y-%m-%d'),
                    'day': day_display,
                    'subject': subject.name,
                    'time': f"{start_time} - {end_time}"
                })
            
            # Sort sessions by date for cleaner output
            session_dates.sort(key=lambda x: x['date'])
            
            for sess in session_dates:
                print(f"    Session {sess['number']:2d}: {sess['date']} ({sess['day']}) - {sess['subject']} at {sess['time']}")
            
            print()
        
        # Print credentials report
        print("=" * 70)
        print("LOGIN CREDENTIALS FOR ALL TEACHERS")
        print("=" * 70)
        print()
        print(f"{'#':<3} {'Name':<25} {'Username':<20} {'Password':<15} {'Email'}")
        print("-" * 100)
        
        for idx, cred in enumerate(credentials_report, 1):
            print(f"{idx:<3} {cred['name']:<25} {cred['username']:<20} {cred['password']:<15} {cred['email']}")
        
        print()
        print("=" * 70)
        print("SUMMARY")
        print("=" * 70)
        print(f"Total Teachers Created: {len(created_teachers)}")
        print(f"Total Sessions Created: {len(created_teachers) * 10}")
        print(f"Date Range: January 1-31, 2026")
        print()
        print("All teachers have been automatically approved.")
        print("All sessions are marked as 'completed'.")
        print()
        print("=" * 70)
        
        return created_teachers
        
    except Exception as e:
        print(f"Error creating data: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    create_dummy_teachers_and_sessions()
