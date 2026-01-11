from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.http import HttpResponseForbidden
from django.contrib.auth.models import User
from django.db.models import Sum as DjangoSum
from django.db import models as db_models

from .models import TeacherProfile, SubjectAdditionRequest, ClassLog
from .forms import TeacherSignupForm, TeacherProfileForm, SubjectRequestForm, ClassLogForm


def is_owner(user):
    """Check if user is an owner (admin)"""
    return user.is_staff or user.is_superuser


def teacher_signup(request):
    """Teacher registration view"""
    if request.user.is_authenticated:
        if is_owner(request.user):
            return redirect('accounts:owner_dashboard')
        return redirect('accounts:teacher_dashboard')
    
    if request.method == 'POST':
        form = TeacherSignupForm(request.POST)
        profile_form = TeacherProfileForm(request.POST, request.FILES)
        if form.is_valid() and profile_form.is_valid():
            user = form.save()
            
            # The post_save signal already creates a TeacherProfile
            # So we need to update it instead of creating a new one
            try:
                profile = user.teacher_profile
                # Update the existing profile with form data
                for key, value in profile_form.cleaned_data.items():
                    if value is not None and value != '':
                        setattr(profile, key, value)
                profile.save()
            except TeacherProfile.DoesNotExist:
                # In case signal didn't fire, create manually
                profile = profile_form.save(commit=False)
                profile.user = user
                profile.save()
            
            messages.success(request, 'Registration successful! Your account is pending admin approval.')
            return redirect('accounts:login')
    else:
        form = TeacherSignupForm()
        profile_form = TeacherProfileForm()
    
    return render(request, 'accounts/teacher_signup.html', {
        'form': form,
        'profile_form': profile_form,
    })


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        if is_owner(request.user):
            return redirect('accounts:owner_dashboard')
        return redirect('accounts:teacher_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            
            if is_owner(user):
                return redirect('accounts:owner_dashboard')
            return redirect('accounts:teacher_dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'accounts/login.html')


@login_required
def user_logout(request):
    """User logout view"""
    logout(request)
    messages.info(request, 'You have been successfully logged out.')
    return redirect('accounts:login')


@login_required
def teacher_dashboard(request):
    """Teacher dashboard view - for regular teachers only"""
    if is_owner(request.user):
        # Redirect owners to faculty dashboard
        return redirect('faculty:dashboard')
    
    profile = get_object_or_404(TeacherProfile, user=request.user)
    
    # Get teacher's class logs
    class_logs = ClassLog.objects.filter(teacher=profile).order_by('-date')[:10]
    
    # Get pending subject requests
    pending_requests = SubjectAdditionRequest.objects.filter(
        teacher=profile,
        status='pending'
    ).count()
    
    # Calculate monthly teaching hours
    now = timezone.now()
    monthly_hours = ClassLog.objects.filter(
        teacher=profile,
        date__year=now.year,
        date__month=now.month,
        status='completed'
    ).aggregate(
        total_duration=db_models.Sum('duration')
    )['total_duration'] or 0
    
    # Get assigned subjects from faculty app
    from faculty.models import Teacher as FacultyTeacher
    assigned_subjects = []
    faculty_teacher = None
    faculty_teacher_error = None
    faculty_teacher_id = None
    teacher_email = profile.user.email
    
    try:
        # First, let's check if any faculty.Teacher exists with this email
        all_faculty_teachers = FacultyTeacher.objects.filter(email=teacher_email)
        teacher_count = all_faculty_teachers.count()
        
        if teacher_count > 0:
            # Use the first one
            faculty_teacher = all_faculty_teachers.first()
            faculty_teacher_id = faculty_teacher.id
            # Fetch all assigned subjects
            assigned_subjects = list(faculty_teacher.subjects.all().order_by('program', 'semester', 'name'))
        else:
            # No faculty record found - this is the issue
            faculty_teacher_error = f"No faculty record found for email: {teacher_email}. Teacher approval may not have created the record properly."
    except Exception as e:
        faculty_teacher_error = f"Error fetching subjects: {str(e)}"
        faculty_teacher = None
    
    # Get all subject requests for this teacher (for the table)
    all_subject_requests = SubjectAdditionRequest.objects.filter(
        teacher=profile
    ).order_by('-created_at')
    
    # Get schedule slots count (if faculty teacher exists)
    schedule_slots_count = 0
    if faculty_teacher:
        schedule_slots_count = faculty_teacher.weekly_slots.filter(is_active=True).count()
    
    context = {
        'profile': profile,
        'class_logs': class_logs,
        'pending_requests': pending_requests,
        'monthly_hours': monthly_hours,
        'assigned_subjects': assigned_subjects,
        'all_subject_requests': all_subject_requests,
        'faculty_teacher': faculty_teacher,
        'faculty_teacher_error': faculty_teacher_error,
        'faculty_teacher_id': faculty_teacher_id,
        'teacher_email': teacher_email,
        'schedule_slots_count': schedule_slots_count,
    }
    return render(request, 'accounts/teacher_dashboard.html', context)


@login_required
@user_passes_test(is_owner)
def owner_dashboard_view(request):
    """Owner dashboard view - redirect to faculty dashboard"""
    return redirect('faculty:dashboard')


@login_required
@user_passes_test(is_owner)
def manage_teachers(request):
    """Manage teachers view - redirect to faculty teacher list"""
    return redirect('faculty:teacher_list')


@login_required
@user_passes_test(is_owner)
def approve_teacher(request, teacher_id):
    """Approve teacher view"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to perform this action.')

    teacher = get_object_or_404(TeacherProfile, id=teacher_id)

    if request.method == 'POST':
        teacher.is_approved = True
        teacher.approval_date = timezone.now()
        teacher.approved_by = request.user
        teacher.save()

        # Create corresponding Teacher record in faculty app
        _create_faculty_teacher(teacher)

        messages.success(request, f'Teacher {teacher.full_name} has been approved successfully.')

    return redirect('faculty:teacher_list')


def _create_faculty_teacher(profile):
    """Create a faculty.Teacher record from accounts.TeacherProfile"""
    from faculty.models import Teacher as FacultyTeacher
    from faculty.models import Department

    # Check if faculty Teacher already exists
    existing = FacultyTeacher.objects.filter(email=profile.user.email).first()
    if existing:
        return existing  # Return existing record instead of just returning

    # Get or create department
    department = None
    if profile.department:
        department, _ = Department.objects.get_or_create(name=profile.department)

    # Create the Teacher record
    teacher = FacultyTeacher.objects.create(
        first_name=profile.user.first_name or '',
        last_name=profile.user.last_name or '',
        email=profile.user.email,
        phone=profile.phone or '',
        address=profile.address or '',
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        photo=profile.photo,
        employee_id=profile.employee_id or f"T-{profile.id:05d}",
        qualification=profile.qualification or '',
        specialization=profile.specialization or '',
        experience_years=profile.experience_years,
        status='active',
        emergency_contact_name=profile.emergency_contact_name or '',
        emergency_contact_phone=profile.emergency_contact_phone or '',
        hire_date=profile.hire_date,
    )
    
    # Add department if it exists (ManyToManyField)
    if department:
        teacher.departments.add(department)
    
    return teacher


@login_required
@user_passes_test(is_owner)
def reject_teacher(request, teacher_id):
    """Reject teacher view"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to perform this action.')
    
    teacher = get_object_or_404(TeacherProfile, id=teacher_id)
    
    if request.method == 'POST':
        teacher.is_approved = False
        teacher.save()
        
        messages.warning(request, f'Teacher {teacher.full_name}\'s application has been rejected.')
    
    return redirect('faculty:teacher_list')


@login_required
@user_passes_test(is_owner)
def sync_faculty_teacher(request, teacher_id):
    """Sync/create faculty Teacher record for a teacher"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to perform this action.')
    
    teacher = get_object_or_404(TeacherProfile, id=teacher_id)
    
    # Create or get the faculty Teacher record
    faculty_teacher = _create_faculty_teacher(teacher)
    
    messages.success(request, f'Faculty record synced for {teacher.full_name}. Faculty Teacher ID: {faculty_teacher.id}')
    
    # Return to the teacher detail or list
    if 'next' in request.GET:
        return redirect(request.GET['next'])
    return redirect('faculty:teacher_list')


@login_required
def teacher_profile(request):
    """Teacher profile view"""
    profile = get_object_or_404(TeacherProfile, user=request.user)
    
    if request.method == 'POST':
        form = TeacherProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile has been updated.')
            return redirect('accounts:teacher_profile')
    else:
        form = TeacherProfileForm(instance=profile)
    
    context = {'profile': profile, 'form': form}
    return render(request, 'accounts/teacher_profile.html', context)


@login_required
def teacher_sync_faculty(request):
    """Teacher syncs their own faculty record"""
    if is_owner(request.user):
        return HttpResponseForbidden('This page is for teachers only.')
    
    profile = get_object_or_404(TeacherProfile, user=request.user)
    
    if not profile.is_approved:
        messages.warning(request, 'Your account has not been approved yet.')
        return redirect('accounts:teacher_dashboard')
    
    # Try to create/get the faculty Teacher record
    try:
        faculty_teacher = _create_faculty_teacher(profile)
        messages.success(request, f'Your faculty record has been synced. Faculty Teacher ID: {faculty_teacher.id}')
    except Exception as e:
        messages.error(request, f'Error syncing faculty record: {str(e)}')
    
    return redirect('accounts:teacher_dashboard')


@login_required
def log_class(request):
    """Log class view"""
    if is_owner(request.user):
        return HttpResponseForbidden('Only teachers can log classes.')

    profile = get_object_or_404(TeacherProfile, user=request.user)

    if not profile.is_active_teacher:
        messages.warning(request, 'Your account has not been approved yet. You cannot log classes.')
        return redirect('accounts:teacher_dashboard')

    # Check if teacher has a corresponding faculty Teacher record
    from faculty.models import Teacher as FacultyTeacher
    try:
        faculty_teacher = FacultyTeacher.objects.filter(email=profile.user.email).first()
    except:
        faculty_teacher = None

    # Check if teacher has any assigned subjects
    if faculty_teacher:
        assigned_subjects = faculty_teacher.subjects.filter(is_active=True)
    else:
        assigned_subjects = []

    if not assigned_subjects:
        # No subjects assigned - show prompt to request a subject
        messages.info(request, 'You have not been assigned any subjects yet. Please request a subject to log classes.')
        context = {
            'no_subjects': True,
            'can_request_subject': profile.is_active_teacher,
        }
        return render(request, 'accounts/log_class.html', context)

    if request.method == 'POST':
        form = ClassLogForm(request.POST, teacher=profile)
        if form.is_valid():
            class_log = form.save(commit=False)
            class_log.teacher = profile
            class_log.save()

            # Also create a Session entry in faculty app so admin can see it
            try:
                from faculty.models import Teacher as FacultyTeacher
                from faculty.models import Session as FacultySession

                # Get the faculty Teacher record
                faculty_teacher = FacultyTeacher.objects.filter(email=profile.user.email).first()

                if faculty_teacher and class_log.subject:
                    # Calculate day of week from date
                    day_of_week_map = {
                        0: 'monday', 1: 'tuesday', 2: 'wednesday', 3: 'thursday',
                        4: 'friday', 5: 'saturday', 6: 'sunday'
                    }
                    day_of_week = day_of_week_map[class_log.date.weekday()]

                    # Create Session entry with all fields including topics_covered
                    FacultySession.objects.create(
                        teacher=faculty_teacher,
                        subject=class_log.subject,
                        date=class_log.date,
                        day_of_week=day_of_week,
                        start_time=class_log.start_time,
                        end_time=class_log.end_time,
                        duration=class_log.duration,
                        mode=class_log.mode,
                        topics_covered=class_log.topics_covered,
                        room=class_log.location or '',
                        status='completed' if class_log.status == 'completed' else 'scheduled',
                        notes=class_log.notes
                    )
            except Exception as e:
                # Log the error but don't fail the class log submission
                print(f"Error creating Session from ClassLog: {e}")

            messages.success(request, 'Class log has been saved successfully.')
            return redirect('accounts:teacher_dashboard')
    else:
        form = ClassLogForm(teacher=profile)

    context = {
        'form': form,
        'no_subjects': False,
        'assigned_subjects_count': assigned_subjects.count(),
    }
    return render(request, 'accounts/log_class.html', context)


@login_required
def class_history(request):
    """Class history view"""
    if is_owner(request.user):
        return HttpResponseForbidden('This page is for teachers only.')
    
    profile = get_object_or_404(TeacherProfile, user=request.user)
    
    # Get filter parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    status = request.GET.get('status')
    
    logs = ClassLog.objects.filter(teacher=profile).order_by('-date', '-start_time')
    
    if start_date:
        logs = logs.filter(date__gte=start_date)
    if end_date:
        logs = logs.filter(date__lte=end_date)
    if status:
        logs = logs.filter(status=status)
    
    # Calculate total hours
    total_hours = logs.aggregate(DjangoSum('duration'))['duration__sum'] or 0
    
    context = {
        'logs': logs,
        'total_hours': total_hours,
        'start_date': start_date,
        'end_date': end_date,
        'status': status,
    }
    return render(request, 'accounts/class_history.html', context)


@login_required
def request_subject(request):
    """Request subject addition or access view"""
    if is_owner(request.user):
        return HttpResponseForbidden('This page is for teachers only.')

    profile = get_object_or_404(TeacherProfile, user=request.user)

    if not profile.is_active_teacher:
        messages.warning(request, 'Your account has not been approved yet. You cannot request subjects.')
        return redirect('accounts:teacher_dashboard')

    if request.method == 'POST':
        form = SubjectRequestForm(request.POST)
        if form.is_valid():
            subject_request = form.save(commit=False)
            subject_request.teacher = profile
            subject_request.save()
            if subject_request.request_type == 'new':
                messages.success(request, 'Subject addition request has been submitted. Waiting for admin approval.')
            else:
                messages.success(request, f'Access request for "{subject_request.existing_subject.name}" has been submitted. Waiting for admin approval.')
            return redirect('accounts:teacher_dashboard')
    else:
        form = SubjectRequestForm()

    context = {'form': form}
    return render(request, 'accounts/request_subject.html', context)


@login_required
@user_passes_test(is_owner)
def manage_subject_requests(request):
    """Manage subject requests view"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to access this page.')
    
    requests = SubjectAdditionRequest.objects.all().order_by('-created_at')
    
    # Filter conditions
    filter_status = request.GET.get('status')
    if filter_status:
        requests = requests.filter(status=filter_status)
    
    context = {
        'requests': requests,
        'filter_status': filter_status,
    }
    return render(request, 'accounts/manage_subject_requests.html', context)


@login_required
@user_passes_test(is_owner)
def approve_subject_request(request, request_id):
    """Approve subject request view"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to perform this action.')

    subject_request = get_object_or_404(SubjectAdditionRequest, id=request_id)

    if request.method == 'POST':
        from faculty.models import Subject
        from faculty.models import Program
        
        # Get the corresponding faculty Teacher object for this TeacherProfile
        faculty_teacher = None
        
        # First check if the teacher profile is approved
        if not subject_request.teacher.is_approved:
            messages.error(request, f'Cannot grant access: Teacher {subject_request.teacher.full_name} has not been approved yet. Please approve the teacher first.')
            return redirect('faculty:dashboard')
        
        # Get or create faculty Teacher record using the helper function
        try:
            faculty_teacher = _create_faculty_teacher(subject_request.teacher)
        except Exception as e:
            messages.error(request, f'Error creating faculty record: {str(e)}')
            return redirect('faculty:dashboard')
        
        if not faculty_teacher:
            messages.error(request, f'Cannot find faculty record for teacher {subject_request.teacher.full_name}. Please ensure the teacher has been approved.')
            return redirect('faculty:dashboard')

        if subject_request.request_type == 'existing':
            # For existing subject access requests, assign the teacher to the subject
            if subject_request.existing_subject:
                subject_request.existing_subject.teachers.add(faculty_teacher)
                # Refresh to ensure it's saved
                subject_request.existing_subject.refresh_from_db()
                
                # Update request status
                subject_request.status = 'approved'
                subject_request.reviewed_by = request.user
                subject_request.reviewed_at = timezone.now()
                subject_request.review_notes = f'Access granted to existing subject "{subject_request.existing_subject.name}".'
                subject_request.save()
                
                messages.success(request, f'Teacher {subject_request.teacher.full_name} has been granted access to "{subject_request.existing_subject.name}".')
            else:
                messages.error(request, 'No subject selected for this request.')
        else:
            # For new subject requests
            program = subject_request.program

            # Check if subject already exists with same code and program
            existing_subject = Subject.objects.filter(
                code=subject_request.subject_code,
                program=program
            ).first()

            if existing_subject:
                # Subject already exists - assign teacher to it
                existing_subject.teachers.add(faculty_teacher)
                existing_subject.refresh_from_db()
                subject_request.status = 'approved'
                subject_request.reviewed_by = request.user
                subject_request.reviewed_at = timezone.now()
                subject_request.review_notes = f'Subject already exists. Teacher assigned to existing subject.'
                subject_request.save()
                messages.info(request, f'Subject "{subject_request.subject_name}" already exists in {program.name}. Teacher has been assigned to it.')
            else:
                # Create new subject
                new_subject = Subject.objects.create(
                    name=subject_request.subject_name,
                    code=subject_request.subject_code,
                    subject_type=subject_request.subject_type,
                    semester=subject_request.semester,
                    credits=subject_request.credits,
                    description=subject_request.description,
                    program=program,
                )

                # Assign the requesting teacher to this subject
                new_subject.teachers.add(faculty_teacher)
                new_subject.refresh_from_db()

                # Update request status
                subject_request.status = 'approved'
                subject_request.reviewed_by = request.user
                subject_request.reviewed_at = timezone.now()
                subject_request.save()

                messages.success(request, f'Subject "{subject_request.subject_name}" has been added and teacher has been assigned.')

    return redirect('faculty:dashboard')


@login_required
@user_passes_test(is_owner)
def reject_subject_request(request, request_id):
    """Reject subject request view"""
    if not is_owner(request.user):
        return HttpResponseForbidden('You do not have permission to perform this action.')
    
    subject_request = get_object_or_404(SubjectAdditionRequest, id=request_id)
    
    if request.method == 'POST':
        subject_request.status = 'rejected'
        subject_request.reviewed_by = request.user
        subject_request.reviewed_at = timezone.now()
        subject_request.review_notes = request.POST.get('review_notes', '')
        subject_request.save()
        
        messages.warning(request, f'Subject request "{subject_request.subject_name}" has been rejected.')
    
    return redirect('faculty:dashboard')


# Wrapper views for schedule management (to avoid circular imports)
from django.views import View
from django.http import JsonResponse


class TeacherScheduleViewWrapper(View):
    """Wrapper for teacher's weekly schedule management view"""
    
    def get(self, request):
        """Show teacher's weekly schedule"""
        from faculty.views import TeacherScheduleView
        return TeacherScheduleView.as_view()(request)
    
    def post(self, request):
        """Add a new schedule slot"""
        from faculty.views import TeacherScheduleView
        return TeacherScheduleView.as_view()(request)


class DeleteScheduleSlotViewWrapper(View):
    """Wrapper for deleting a schedule slot"""
    
    def post(self, request, slot_id):
        from faculty.views import DeleteScheduleSlotView
        return DeleteScheduleSlotView.as_view()(request, slot_id=slot_id)


# Alias the wrapper functions for use in urls.py
def teacher_schedule_view(request):
    """Wrapper function for teacher schedule view"""
    return TeacherScheduleViewWrapper.as_view()(request)


def delete_schedule_slot_view(request, slot_id):
    """Wrapper function for deleting schedule slot"""
    return DeleteScheduleSlotViewWrapper.as_view()(request, slot_id=slot_id)
