from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.views.generic.base import View
from django.urls import reverse_lazy, reverse
from django.http import HttpResponse, JsonResponse
from django.db import models
from django.db.models import Count, Sum, Avg
from django.db.models.functions import TruncWeek, TruncDay
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.core.paginator import Paginator
from datetime import datetime, timedelta
import csv
import io
from xhtml2pdf import pisa
from .models import Teacher, Subject, Session, Department, Attendance, ClassRoom, Program, WeeklyScheduleSlot
from .forms import TeacherForm, SubjectForm, SessionForm, DepartmentForm, AttendanceForm, ClassRoomForm, ProgramForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User


def is_owner(user):
    """Check if user is an owner (admin)"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)


class DashboardView(View):
    """Dashboard view with overview statistics and charts"""

    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get(self, request):
        # Get current date and time
        now = timezone.now()
        today = now.date()
        current_time = now.time()
        
        # Get date filter from request
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Build date filter for sessions
        session_filter = {}
        if start_date:
            session_filter['created_at__date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['created_at__date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Basic statistics
        total_teachers = Teacher.objects.count()
        active_teachers = Teacher.objects.filter(status='active').count()
        total_subjects = Subject.objects.count()
        active_subjects = Subject.objects.filter(is_active=True).count()
        total_programs = Program.objects.count()
        
        # Sessions with optional date filtering
        sessions_qs = Session.objects.filter(**session_filter) if session_filter else Session.objects.all()
        total_sessions = sessions_qs.count()
        scheduled_sessions = sessions_qs.filter(status='scheduled').count()
        
        # Today's classes
        today_name = today.strftime('%A').lower()
        todays_sessions = sessions_qs.filter(
            day_of_week=today_name,
            status='scheduled'
        ).select_related('teacher', 'subject').order_by('start_time')
        
        # Upcoming sessions (next 7 days)
        upcoming_sessions = sessions_qs.filter(
            status='scheduled'
        ).select_related('teacher', 'subject')[:10]
        
        # Teachers by department (with sessions in date range)
        teachers_by_department = []
        departments = Department.objects.all()
        for dept in departments:
            count = sessions_qs.filter(teacher__departments=dept).values('teacher').distinct().count()
            if count > 0:
                teachers_by_department.append({
                    'department__name': dept.name,
                    'count': count
                })
        
        # If no data with filter, show all departments with teacher counts
        if not teachers_by_department and not start_date and not end_date:
            teachers_by_department = list(Teacher.objects.values(
                'departments__name'
            ).annotate(count=Count('id')).filter(departments__isnull=False))
        
        # Sessions per day of week (with date filtering if provided)
        sessions_per_day = []
        day_order = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        day_labels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        
        if start_date or end_date:
            for day, label in zip(day_order, day_labels):
                count = sessions_qs.filter(day_of_week=day).count()
                sessions_per_day.append({
                    'day_of_week': day,
                    'count': count
                })
        else:
            sessions_per_day = list(Session.objects.values(
                'day_of_week'
            ).annotate(count=Count('id')))
        
        # Hours taught per teacher (top 10) - with date filtering
        if start_date or end_date:
            # Get teachers who have sessions in the date range
            teacher_ids = sessions_qs.values_list('teacher_id', flat=True).distinct()
            teacher_hours_qs = Teacher.objects.filter(
                id__in=teacher_ids
            ).annotate(
                total_hours=Sum('session__duration')
            ).order_by('-total_hours')[:10]
        else:
            teacher_hours_qs = Teacher.objects.annotate(
                total_hours=Sum('session__duration')
            ).order_by('-total_hours')[:10]
        
        # Serialize teacher hours for JavaScript
        teacher_hours = [
            {
                'first_name': t.first_name,
                'last_name': t.last_name,
                'total_hours': float(t.total_hours) if t.total_hours else 0
            }
            for t in teacher_hours_qs
        ]
        
        # Get pending counts from accounts
        try:
            from accounts.models import TeacherProfile, SubjectAdditionRequest
            pending_teachers = TeacherProfile.objects.filter(
                status='pending',
                is_approved=False
            ).count()
            pending_subject_requests = SubjectAdditionRequest.objects.filter(status='pending').count()
            subject_requests = SubjectAdditionRequest.objects.filter(status='pending').select_related('teacher', 'teacher__user', 'program', 'existing_subject', 'existing_subject__program')[:10]
        except:
            pending_teachers = 0
            pending_subject_requests = 0
            subject_requests = []
        
        # Recent activities (mock data for demo)
        recent_activities = [
            {
                'icon': 'fa-user-plus',
                'color': 'success',
                'title': 'New Teacher Added',
                'description': 'John Smith was added to the system',
                'time': '2 hours ago'
            },
            {
                'icon': 'fa-calendar-plus',
                'color': 'primary',
                'title': 'Class Scheduled',
                'description': 'Mathematics class scheduled for Monday',
                'time': '4 hours ago'
            },
            {
                'icon': 'fa-book',
                'color': 'info',
                'title': 'New Course Added',
                'description': 'Data Science course has been created',
                'time': '1 day ago'
            },
            {
                'icon': 'fa-exclamation-triangle',
                'color': 'warning',
                'title': 'Schedule Conflict',
                'description': 'Conflict detected for Room 101',
                'time': '2 days ago'
            },
        ]
        
        context = {
            'total_teachers': total_teachers,
            'active_teachers': active_teachers,
            'total_subjects': total_subjects,
            'active_subjects': active_subjects,
            'total_programs': total_programs,
            'total_sessions': total_sessions,
            'scheduled_sessions': scheduled_sessions,
            'todays_sessions': todays_sessions,
            'upcoming_sessions': upcoming_sessions,
            'teachers_by_department': list(teachers_by_department),
            'sessions_per_day': list(sessions_per_day),
            'teacher_hours': teacher_hours,
            'recent_activities': recent_activities,
            'today': today,
            'start_date': start_date,
            'end_date': end_date,
            'pending_teachers': pending_teachers,
            'pending_subject_requests': pending_subject_requests,
            'subject_requests': subject_requests,
        }
        
        return render(request, 'faculty/dashboard.html', context)


class TeacherListView(ListView):
    """List all teachers with search and filtering"""

    model = Teacher
    template_name = 'faculty/teacher_list.html'
    context_object_name = 'teachers'
    paginate_by = 10

    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_queryset(self):
        # Only show teachers whose profiles are approved (status='approved')
        # Get Teacher records where the corresponding TeacherProfile has status='approved'
        from accounts.models import TeacherProfile
        
        # Get approved teacher emails
        approved_emails = TeacherProfile.objects.filter(
            status='approved'
        ).values_list('user__email', flat=True)
        
        queryset = Teacher.objects.filter(
            email__in=approved_emails
        ).prefetch_related('departments').all()
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                models.Q(first_name__icontains=search) |
                models.Q(last_name__icontains=search) |
                models.Q(email__icontains=search) |
                models.Q(employee_id__icontains=search)
            )
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Filter by department
        department = self.request.GET.get('department')
        if department:
            queryset = queryset.filter(departments__id=department)
        
        return queryset.order_by('last_name', 'first_name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = Department.objects.all()
        
        # Get pending teacher approvals from accounts
        try:
            from accounts.models import TeacherProfile
            # Count only profiles that are truly pending (status='pending' and not yet approved)
            pending_approvals = TeacherProfile.objects.filter(
                status='pending',
                is_approved=False
            ).count()
            context['pending_approvals'] = pending_approvals
            
            # If filtering by pending, show pending profiles
            if self.request.GET.get('status') == 'pending':
                context['pending_teacher_profiles'] = TeacherProfile.objects.filter(
                    status='pending',
                    is_approved=False
                ).select_related('user', 'user__teacher_profile').order_by('-created_at')
            
            # If filtering by rejected, show rejected profiles
            if self.request.GET.get('status') == 'rejected':
                context['rejected_teacher_profiles'] = TeacherProfile.objects.filter(
                    status='rejected'
                ).select_related('user', 'user__teacher_profile').order_by('-updated_at')
        except:
            context['pending_approvals'] = 0
            context['pending_teacher_profiles'] = []
            context['rejected_teacher_profiles'] = []
        
        return context


class TeacherApprovalView(View):
    """Approve or reject a teacher registration"""

    def get(self, request, teacher_id):
        """Handle GET requests - show approval form with department selection"""
        from accounts.models import TeacherProfile
        
        try:
            if '@' in str(teacher_id):
                teacher_profile = TeacherProfile.objects.get(user__email=teacher_id)
            else:
                teacher_profile = TeacherProfile.objects.get(id=teacher_id)
            
            context = {
                'teacher_profile': teacher_profile,
                'departments': Department.objects.all().order_by('name'),
            }
            return render(request, 'faculty/teacher_approval.html', context)
        except TeacherProfile.DoesNotExist:
            messages.error(request, 'Teacher profile not found.')
            return redirect('faculty:teacher_list')

    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def post(self, request, teacher_id):
        action = request.POST.get('action')
        selected_departments = request.POST.getlist('departments')
        from accounts.models import TeacherProfile

        try:
            if '@' in str(teacher_id):
                teacher_profile = TeacherProfile.objects.get(user__email=teacher_id)
            else:
                teacher_profile = TeacherProfile.objects.get(id=teacher_id)

            if action == 'approve':
                teacher_profile.is_approved = True
                teacher_profile.status = 'approved'
                teacher_profile.approval_date = timezone.now()
                teacher_profile.approved_by = request.user
                teacher_profile.save()
                
                # Create corresponding Teacher record in faculty app with selected departments
                self._create_faculty_teacher(teacher_profile, selected_departments)

                messages.success(request, f'Teacher {teacher_profile.full_name} has been approved successfully.')
            elif action == 'reject':
                teacher_profile.is_approved = False
                teacher_profile.status = 'rejected'
                teacher_profile.save()
                messages.warning(request, f'Teacher {teacher_profile.full_name} has been rejected.')

        except TeacherProfile.DoesNotExist:
            messages.error(request, 'Teacher profile not found.')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        # Redirect to teacher list with cache-busting parameter
        return redirect(f'{reverse("faculty:teacher_list")}?_={timezone.now().timestamp()}')

    def _create_faculty_teacher(self, profile, department_ids=None):
        """Create a faculty.Teacher record from accounts.TeacherProfile"""
        from .models import Teacher, Department

        # Check if faculty Teacher already exists
        existing_teacher = Teacher.objects.filter(email=profile.user.email).first()
        if existing_teacher:
            # Update departments if provided
            if department_ids:
                departments = Department.objects.filter(id__in=department_ids)
                existing_teacher.departments.set(departments)
            return existing_teacher

        # Create the Teacher record
        teacher = Teacher.objects.create(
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

        # Add departments if provided
        if department_ids:
            departments = Department.objects.filter(id__in=department_ids)
            teacher.departments.set(departments)
        
        return teacher


class TeacherDetailView(DetailView):
    """View detailed teacher profile"""
    
    model = Teacher
    template_name = 'faculty/teacher_detail.html'
    context_object_name = 'teacher'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        teacher = self.object
        
        # Get date range from request parameters
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        
        # Build session filter
        session_filter = {'teacher': teacher}
        if start_date:
            session_filter['date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Get teacher's sessions with optional date filtering
        sessions = Session.objects.filter(**session_filter).select_related(
            'subject', 'subject__program'
        ).order_by('-date', '-start_time')
        
        # Paginate sessions (20 per page)
        paginator = Paginator(sessions, 20)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Calculate statistics
        total_hours = sum(session.duration for session in sessions)
        total_sessions_count = sessions.count()
        
        # Get attendance records
        attendance_filter = {'teacher': teacher}
        if start_date:
            attendance_filter['date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            attendance_filter['date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        attendance_records = Attendance.objects.filter(**attendance_filter).select_related(
            'session', 'session__subject'
        ).order_by('-date')[:20]
        
        # Get weekly schedule slots
        weekly_slots = teacher.weekly_slots.filter(is_active=True).select_related(
            'subject', 'subject__program'
        ).order_by('day_of_week', 'start_time')
        
        # Organize weekly slots by day
        weekly_schedule_by_day = {}
        for day_num in range(7):
            day_slots = [s for s in weekly_slots if s.day_of_week == day_num]
            if day_slots:
                weekly_schedule_by_day[day_num] = day_slots
        
        context['sessions'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['page_obj'] = page_obj
        context['paginator'] = paginator
        context['total_hours'] = total_hours
        context['total_sessions_count'] = total_sessions_count
        context['attendance_records'] = attendance_records
        context['start_date'] = start_date
        context['end_date'] = end_date
        context['weekly_slots'] = weekly_slots
        context['weekly_schedule_by_day'] = weekly_schedule_by_day
        context['days_of_week'] = WeeklyScheduleSlot.DAYS_OF_WEEK
        return context


class TeacherCreateView(CreateView):
    """Create new teacher"""

    model = Teacher
    form_class = TeacherForm
    template_name = 'faculty/teacher_form.html'
    success_url = reverse_lazy('faculty:teacher_list')

    def form_valid(self, form):
        messages.success(self.request, 'Teacher added successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = Department.objects.all().order_by('name')
        return context


class TeacherUpdateView(UpdateView):
    """Update existing teacher"""

    model = Teacher
    form_class = TeacherForm
    template_name = 'faculty/teacher_form.html'
    success_url = reverse_lazy('faculty:teacher_list')

    def form_valid(self, form):
        messages.success(self.request, 'Teacher updated successfully!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['departments'] = Department.objects.all().order_by('name')
        return context


class TeacherDeleteView(DeleteView):
    """Delete teacher"""

    model = Teacher
    template_name = 'faculty/teacher_confirm_delete.html'
    success_url = reverse_lazy('faculty:teacher_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Teacher deleted successfully!')
        return super().delete(request, *args, **kwargs)


class SubjectListView(ListView):
    """List all subjects"""
    
    model = Subject
    template_name = 'faculty/subject_list.html'
    context_object_name = 'subjects'
    paginate_by = 15
    
    def get_queryset(self):
        queryset = Subject.objects.select_related('program', 'program').all()
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                models.Q(name__icontains=search) |
                models.Q(code__icontains=search)
            )
        
        # Filter by program
        program = self.request.GET.get('program')
        if program:
            queryset = queryset.filter(program_id=program)
        
        subject_type = self.request.GET.get('type')
        if subject_type:
            queryset = queryset.filter(subject_type=subject_type)
        
        is_active = self.request.GET.get('is_active')
        if is_active:
            queryset = queryset.filter(is_active=(is_active == 'true'))
        
        return queryset.order_by('program', 'semester', 'code')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['programs'] = Program.objects.all()
        return context


class SubjectCreateView(CreateView):
    """Create new subject"""

    model = Subject
    form_class = SubjectForm
    template_name = 'faculty/subject_form.html'
    success_url = reverse_lazy('faculty:subject_list')

    def form_valid(self, form):
        messages.success(self.request, 'Subject added successfully!')
        return super().form_valid(form)


class SubjectUpdateView(UpdateView):
    """Update existing subject"""

    model = Subject
    form_class = SubjectForm
    template_name = 'faculty/subject_form.html'
    success_url = reverse_lazy('faculty:subject_list')

    def form_valid(self, form):
        messages.success(self.request, 'Subject updated successfully!')
        return super().form_valid(form)


class SubjectDeleteView(DeleteView):
    """Delete subject"""

    model = Subject
    template_name = 'faculty/subject_confirm_delete.html'
    success_url = reverse_lazy('faculty:subject_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Subject deleted successfully!')
        return super().delete(request, *args, **kwargs)


class SessionListView(ListView):
    """List all sessions with filtering"""
    
    model = Session
    template_name = 'faculty/schedule.html'
    context_object_name = 'sessions'
    paginate_by = 15
    
    def get_queryset(self):
        queryset = Session.objects.select_related(
            'teacher', 'subject'
        ).prefetch_related('teacher__departments').all()
        
        # Filters
        teacher = self.request.GET.get('teacher')
        if teacher:
            queryset = queryset.filter(teacher_id=teacher)
        
        day = self.request.GET.get('day_of_week')
        if day:
            queryset = queryset.filter(day_of_week=day)
        
        subject = self.request.GET.get('subject')
        if subject:
            queryset = queryset.filter(subject_id=subject)
        
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-date', 'start_time')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['teachers'] = Teacher.objects.filter(status='active')
        context['subjects'] = Subject.objects.filter(is_active=True)
        return context


class SessionCreateView(CreateView):
    """Create new session"""

    model = Session
    form_class = SessionForm
    template_name = 'faculty/session_form.html'
    success_url = reverse_lazy('faculty:schedule')

    def form_valid(self, form):
        messages.success(self.request, 'Session scheduled successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add New Session'
        return context


class SessionUpdateView(UpdateView):
    """Update existing session"""

    model = Session
    form_class = SessionForm
    template_name = 'faculty/session_form.html'
    success_url = reverse_lazy('faculty:schedule')

    def form_valid(self, form):
        messages.success(self.request, 'Session updated successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Edit Session'
        return context


class SessionDeleteView(DeleteView):
    """Delete session"""

    model = Session
    template_name = 'faculty/session_confirm_delete.html'
    success_url = reverse_lazy('faculty:schedule')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Session deleted successfully!')
        return super().delete(request, *args, **kwargs)


class DepartmentListView(ListView):
    """List all departments"""

    model = Department
    template_name = 'faculty/department_list.html'
    context_object_name = 'departments'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add teacher count per department using ManyToManyField
        for dept in context['departments']:
            dept.teacher_count = dept.teachers.count()
        return context


class DepartmentCreateView(CreateView):
    """Create new department"""

    model = Department
    form_class = DepartmentForm
    template_name = 'faculty/department_form.html'
    success_url = reverse_lazy('faculty:department_list')

    def form_valid(self, form):
        messages.success(self.request, 'Department added successfully!')
        return super().form_valid(form)


class DepartmentUpdateView(UpdateView):
    """Update existing department"""

    model = Department
    form_class = DepartmentForm
    template_name = 'faculty/department_form.html'
    success_url = reverse_lazy('faculty:department_list')

    def form_valid(self, form):
        messages.success(self.request, 'Department updated successfully!')
        return super().form_valid(form)


class DepartmentDeleteView(DeleteView):
    """Delete department"""

    model = Department
    template_name = 'faculty/department_confirm_delete.html'
    success_url = reverse_lazy('faculty:department_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Department deleted successfully!')
        return super().delete(request, *args, **kwargs)


class ProgramListView(ListView):
    """List all programs"""
    
    model = Program
    template_name = 'faculty/program_list.html'
    context_object_name = 'programs'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add subject count per program
        for prog in context['programs']:
            prog.subject_count = Subject.objects.filter(program=prog).count()
        return context


class ProgramCreateView(CreateView):
    """Create new program"""

    model = Program
    form_class = ProgramForm
    template_name = 'faculty/program_form.html'
    success_url = reverse_lazy('faculty:program_list')

    def form_valid(self, form):
        messages.success(self.request, 'Program added successfully!')
        return super().form_valid(form)


class ProgramUpdateView(UpdateView):
    """Update existing program"""

    model = Program
    form_class = ProgramForm
    template_name = 'faculty/program_form.html'
    success_url = reverse_lazy('faculty:program_list')

    def form_valid(self, form):
        messages.success(self.request, 'Program updated successfully!')
        return super().form_valid(form)


class ProgramDeleteView(DeleteView):
    """Delete program"""

    model = Program
    template_name = 'faculty/program_confirm_delete.html'
    success_url = reverse_lazy('faculty:program_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Program deleted successfully!')
        return super().delete(request, *args, **kwargs)


class ReportsView(View):
    """Reports and analytics view"""
    
    def get(self, request):
        # Get date range from request parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Base queryset for sessions with optional date filtering
        session_filter = {}
        if start_date:
            session_filter['date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Teacher utilization report with optional date filtering
        teacher_utilization_base = Teacher.objects.annotate(
            total_hours=Sum('session__duration'),
            session_count=Count('session')
        ).order_by('-total_hours')
        
        # Apply date filtering if dates are provided
        if start_date or end_date:
            # Filter teachers who have sessions in the date range
            session_qs = Session.objects.filter(**session_filter) if session_filter else Session.objects.all()
            teacher_ids_with_sessions = session_qs.values_list('teacher_id', flat=True).distinct()
            teacher_utilization = teacher_utilization_base.filter(id__in=teacher_ids_with_sessions)
        else:
            teacher_utilization = teacher_utilization_base
        
        # Department-wise statistics
        department_stats = []
        departments = Department.objects.all()
        for dept in departments:
            teacher_count = Teacher.objects.filter(departments=dept).count()
            
            # Count subjects through teachers in this department
            subject_count = Subject.objects.filter(teachers__departments=dept).distinct().count()
            
            # Count sessions through teachers in this department
            session_qs = Session.objects.filter(teacher__departments=dept)
            if start_date:
                session_qs = session_qs.filter(date__gte=datetime.strptime(start_date, '%Y-%m-%d').date())
            if end_date:
                session_qs = session_qs.filter(date__lte=datetime.strptime(end_date, '%Y-%m-%d').date())
            session_count = session_qs.count()
            
            department_stats.append({
                'id': dept.id,
                'name': dept.name,
                'teacher_count': teacher_count,
                'subject_count': subject_count,
                'session_count': session_count
            })
        
        # Weekly session trends (last 8 weeks from end date or now)
        weekly_trends = []
        end_reference = datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else timezone.now().date()
        for i in range(8):
            week_start = end_reference - timedelta(weeks=i)
            week_end = week_start + timedelta(days=6)
            week_filter = {'date__range': [week_start, week_end]}
            if start_date:
                week_filter['date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
            count = Session.objects.filter(**week_filter).count()
            weekly_trends.insert(0, {
                'week': f'Week {8-i}',
                'count': count
            })
        
        # Calculate totals
        total_sessions = Session.objects.filter(**session_filter).count() if session_filter else Session.objects.count()
        total_hours = Session.objects.filter(**session_filter).aggregate(total=Sum('duration'))['total'] or 0
        
        # Serialize teacher utilization for JavaScript
        teacher_utilization_list = [
            {
                'first_name': t.first_name,
                'last_name': t.last_name,
                'total_hours': float(t.total_hours) if t.total_hours else 0,
                'session_count': t.session_count or 0,
            }
            for t in teacher_utilization
        ]
        
        context = {
            'teacher_utilization': teacher_utilization_list,
            'department_stats': department_stats,
            'weekly_trends': weekly_trends,
            'start_date': start_date,
            'end_date': end_date,
            'total_sessions': total_sessions,
            'total_hours': float(total_hours),
        }
        
        return render(request, 'faculty/reports.html', context)


def check_session_conflicts(request):
    """AJAX view to check for session conflicts"""
    if request.method == 'GET':
        teacher_id = request.GET.get('teacher_id')
        day_of_week = request.GET.get('day_of_week')
        start_time = request.GET.get('start_time')
        end_time = request.GET.get('end_time')
        exclude_id = request.GET.get('exclude_id')
        
        if not all([teacher_id, day_of_week, start_time, end_time]):
            return JsonResponse({'has_conflict': False, 'message': 'Incomplete data'})
        
        try:
            # Convert time strings to time objects
            start = datetime.strptime(start_time, '%H:%M').time()
            end = datetime.strptime(end_time, '%H:%M').time()
            
            # Query for conflicts
            conflicts = Session.objects.filter(
                teacher_id=teacher_id,
                day_of_week=day_of_week,
                status='scheduled'
            )
            
            if exclude_id:
                conflicts = conflicts.exclude(pk=exclude_id)
            
            for session in conflicts:
                if (start < session.end_time and end > session.start_time):
                    return JsonResponse({
                        'has_conflict': True,
                        'message': f'Conflict with {session.subject.name} ({session.start_time} - {session.end_time})'
                    })
            
            return JsonResponse({'has_conflict': False, 'message': 'No conflicts found'})
            
        except Exception as e:
            return JsonResponse({'has_conflict': False, 'message': str(e)})
    
    return JsonResponse({'has_conflict': False, 'message': 'Invalid request'})


def get_all_teachers(request):
    """AJAX view to get all active teachers for autocomplete search"""
    teachers = Teacher.objects.filter(status='active').values(
        'id', 'first_name', 'last_name', 'email', 'specialization'
    )

    teacher_list = []
    for t in teachers:
        teacher_list.append({
            'id': t['id'],
            'name': f"{t['first_name']} {t['last_name']}",
            'email': t['email'],
            'specialization': t['specialization'] or ''
        })

    return JsonResponse({'teachers': teacher_list})


def get_teacher_subjects(request):
    """AJAX view to get subjects assigned to a teacher"""
    teacher_id = request.GET.get('teacher_id')

    if not teacher_id:
        return JsonResponse({'subjects': []})

    try:
        # Get subjects assigned to the teacher
        subjects = Subject.objects.filter(
            teachers__id=teacher_id
        ).distinct().values('id', 'code', 'name', 'program__name')

        return JsonResponse({'subjects': list(subjects)})
    except Exception as e:
        return JsonResponse({'subjects': [], 'error': str(e)})


class ExportPDFView(View):
    """Export Faculty Report as PDF"""
    
    def get(self, request):
        # Get date range from request parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Build session filter
        session_filter = {}
        if start_date:
            session_filter['created_at__date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['created_at__date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Gather all data
        teachers = Teacher.objects.all().order_by('last_name', 'first_name')
        departments = Department.objects.all()
        programs = Program.objects.all()
        subjects = Subject.objects.all()
        
        # Filter sessions based on date range
        sessions = Session.objects.filter(**session_filter).order_by('created_at') if session_filter else Session.objects.all().order_by('created_at')
        
        # Build teacher performance data with date filtering
        teacher_performance = []
        for teacher in teachers:
            teacher_sessions = sessions.filter(teacher=teacher)
            session_count = teacher_sessions.count()
            total_duration = teacher_sessions.aggregate(total=Sum('duration'))['total'] or 0
            
            teacher_performance.append({
                'teacher': teacher,
                'sessions_conducted': session_count,
                'total_duration': float(total_duration),
            })
        
        # Filter to only include teachers with activity in the date range
        active_teachers = [tp for tp in teacher_performance if tp['sessions_conducted'] > 0]
        
        # Calculate total duration for summary
        total_duration_all = sum(tp['total_duration'] for tp in active_teachers)
        
        context = {
            'teachers': teachers,
            'departments': departments,
            'programs': programs,
            'subjects': subjects,
            'sessions': sessions,
            'teacher_performance': active_teachers,
            'total_duration_all': total_duration_all,
            'generated_date': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            'start_date': start_date,
            'end_date': end_date,
        }
        
        # Render HTML template
        html = render_to_string('faculty/report_pdf.html', context)
        
        # Convert to PDF using xhtml2pdf
        result = io.BytesIO()
        pdf = pisa.pisaDocument(io.BytesIO(html.encode('UTF-8')), result)
        
        if pdf.err:
            # If PDF generation fails, return HTML instead
            response = HttpResponse(html, content_type='text/html')
            response['Content-Disposition'] = f'attachment; filename="faculty_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.html"'
            return response
        
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="faculty_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        return response


class ExportExcelView(View):
    """Export Schedule Report as Excel (CSV format)"""
    
    def get(self, request):
        # Get filter parameters
        teacher_id = request.GET.get('teacher')
        day = request.GET.get('day')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        sessions = Session.objects.select_related('teacher', 'subject', 'subject__program').all()
        
        if teacher_id:
            sessions = sessions.filter(teacher_id=teacher_id)
        if day:
            sessions = sessions.filter(day_of_week=day)
        if start_date:
            sessions = sessions.filter(created_at__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date())
        if end_date:
            sessions = sessions.filter(created_at__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date())
        
        sessions = sessions.order_by('day_of_week', 'start_time')
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="schedule_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Day', 'Time', 'Teacher', 'Subject', 'Program', 'Room', 'Duration (hrs)', 'Status'])
        
        for session in sessions:
            writer.writerow([
                session.get_day_of_week_display(),
                f"{session.start_time} - {session.end_time}",
                str(session.teacher),
                session.subject.name,
                session.subject.program.name,
                session.room or 'N/A',
                session.duration,
                session.get_status_display()
            ])
        
        return response


class ExportCSVView(View):
    """Export Attendance Data as CSV"""
    
    def get(self, request):
        # Get filter parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Build filter
        filter_kwargs = {}
        if start_date:
            filter_kwargs['date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            filter_kwargs['date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Get attendance records with related data
        attendance_query = Attendance.objects.select_related(
            'teacher', 'session', 'session__subject'
        ).all().order_by('-date')
        
        if filter_kwargs:
            attendance_records = attendance_query.filter(**filter_kwargs)[:500]
        else:
            attendance_records = attendance_query[:500]
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="attendance_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Date', 'Teacher', 'Subject', 'Session Date', 'Status', 'Check In', 'Check Out', 'Notes'])
        
        for record in attendance_records:
            writer.writerow([
                record.date,
                str(record.teacher),
                record.session.subject.name if record.session and record.session.subject else 'N/A',
                record.session.date if record.session else 'N/A',
                record.get_status_display(),
                record.check_in_time or 'N/A',
                record.check_out_time or 'N/A',
                record.notes[:100] if record.notes else ''  # Limit notes to 100 chars
            ])
        
        return response


class ExportTeacherDetailsView(View):
    """Export Teacher Details with Classes and Timings as Excel"""
    
    def get(self, request):
        # Get filter parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Build session filter
        session_filter = {}
        if start_date:
            session_filter['created_at__date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['created_at__date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Get all teachers
        teachers = Teacher.objects.all().order_by('last_name', 'first_name')
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="teacher_details_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Teacher Name', 'Employee ID', 'Email', 'Department', 'Qualification',
            'Subject', 'Program', 'Day', 'Time', 'Room', 'Duration (hrs)', 'Status', 'Session Date'
        ])
        
        for teacher in teachers:
            # Get sessions for this teacher with optional date filtering
            sessions_qs = Session.objects.select_related('subject', 'subject__program').filter(teacher=teacher)
            if session_filter:
                sessions_qs = sessions_qs.filter(**session_filter)
            
            sessions = sessions_qs.order_by('day_of_week', 'start_time')
            
            if sessions:
                for session in sessions:
                    departments = teacher.departments.all()
                    dept_names = ', '.join([d.name for d in departments]) if departments.exists() else 'N/A'
                    writer.writerow([
                        str(teacher),
                        teacher.employee_id,
                        teacher.email,
                        dept_names,
                        teacher.qualification or 'N/A',
                        session.subject.name,
                        session.subject.program.name,
                        session.get_day_of_week_display(),
                        f"{session.start_time} - {session.end_time}",
                        session.room or 'N/A',
                        session.duration,
                        session.get_status_display(),
                        session.date
                    ])
            else:
                # Write teacher row with no sessions
                departments = teacher.departments.all()
                dept_names = ', '.join([d.name for d in departments]) if departments.exists() else 'N/A'
                writer.writerow([
                    str(teacher),
                    teacher.employee_id,
                    teacher.email,
                    dept_names,
                    teacher.qualification or 'N/A',
                    'No sessions', '', '', '', '', 0, '', ''
                ])
        
        return response


class ExportSingleTeacherView(View):
    """Export individual teacher profile details with classes to Excel"""
    
    def get(self, request, pk):
        # Get teacher
        teacher = get_object_or_404(Teacher, pk=pk)
        
        # Get filter parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Build session filter
        session_filter = {'teacher': teacher}
        if start_date:
            session_filter['created_at__date__gte'] = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            session_filter['created_at__date__lte'] = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Get teacher's sessions
        sessions = Session.objects.select_related(
            'subject', 'subject__program'
        ).filter(**session_filter).order_by('day_of_week', 'start_time')
        
        # Calculate summary statistics
        total_sessions = sessions.count()
        total_hours = sessions.aggregate(total=Sum('duration'))['total'] or 0
        
        # Get assigned subjects
        assigned_subjects = teacher.subjects.all().select_related('program')
        
        # Get attendance records
        attendance_records = Attendance.objects.filter(
            teacher=teacher
        ).select_related('session', 'session__subject').order_by('-date')[:100]
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="teacher_profile_{teacher.employee_id}_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        
        # Write header
        writer.writerow(['=' * 50])
        writer.writerow(['FACULTY TRACKER - TEACHER PROFILE REPORT'])
        writer.writerow(['=' * 50])
        writer.writerow([])
        
        # Teacher Personal Information Section
        writer.writerow(['PERSONAL INFORMATION'])
        writer.writerow(['Full Name', f"{teacher.first_name} {teacher.last_name}"])
        writer.writerow(['Employee ID', teacher.employee_id])
        writer.writerow(['Email', teacher.email])
        writer.writerow(['Phone', teacher.phone])
        writer.writerow(['Address', teacher.address or 'N/A'])
        writer.writerow(['Date of Birth', teacher.date_of_birth or 'N/A'])
        writer.writerow(['Gender', teacher.get_gender_display()])
        writer.writerow([])
        
        # Professional Information Section
        writer.writerow(['PROFESSIONAL INFORMATION'])
        writer.writerow(['Department', ', '.join([d.name for d in teacher.departments.all()]) or 'Not Assigned'])
        writer.writerow(['Qualification', teacher.qualification or 'N/A'])
        writer.writerow(['Specialization', teacher.specialization or 'N/A'])
        writer.writerow(['Experience (Years)', teacher.experience_years])
        writer.writerow(['Hourly Rate', teacher.hourly_rate])
        writer.writerow(['Status', teacher.get_status_display()])
        writer.writerow(['Hire Date', teacher.hire_date or 'N/A'])
        writer.writerow([])
        
        # Emergency Contact Section
        writer.writerow(['EMERGENCY CONTACT'])
        writer.writerow(['Contact Name', teacher.emergency_contact_name or 'N/A'])
        writer.writerow(['Contact Phone', teacher.emergency_contact_phone or 'N/A'])
        writer.writerow([])
        
        # Assigned Subjects Section
        writer.writerow(['ASSIGNED SUBJECTS'])
        writer.writerow(['Subject Code', 'Subject Name', 'Program', 'Type', 'Semester'])
        for subject in assigned_subjects:
            writer.writerow([
                subject.code,
                subject.name,
                subject.program.name,
                subject.get_subject_type_display(),
                subject.semester if subject.semester else 'N/A'
            ])
        if not assigned_subjects:
            writer.writerow(['No subjects assigned'])
        writer.writerow([])
        
        # Summary Statistics Section
        writer.writerow(['CLASS SUMMARY'])
        writer.writerow(['Period', f"{start_date or 'All Time'} to {end_date or 'Present'}"])
        writer.writerow(['Total Classes Conducted', total_sessions])
        writer.writerow(['Total Teaching Hours', float(total_hours)])
        writer.writerow([])
        
        # Detailed Classes Section
        writer.writerow(['DETAILED CLASSES'])
        writer.writerow(['Day', 'Date', 'Time', 'Subject', 'Program', 'Room', 'Duration (hrs)', 'Status', 'Notes'])
        for session in sessions:
            writer.writerow([
                session.get_day_of_week_display(),
                session.date,
                f"{session.start_time} - {session.end_time}",
                session.subject.name,
                session.subject.program.name,
                session.room or 'N/A',
                session.duration,
                session.get_status_display(),
                session.notes[:100] if session.notes else ''
            ])
        if not sessions:
            writer.writerow(['No classes scheduled'])
        writer.writerow([])
        
        # Attendance Records Section
        writer.writerow(['ATTENDANCE RECORDS'])
        writer.writerow(['Date', 'Subject', 'Status', 'Check In', 'Check Out', 'Notes'])
        for record in attendance_records:
            writer.writerow([
                record.date,
                record.session.subject.name if record.session and record.session.subject else 'N/A',
                record.get_status_display(),
                record.check_in_time or 'N/A',
                record.check_out_time or 'N/A',
                record.notes[:100] if record.notes else ''
            ])
        if not attendance_records:
            writer.writerow(['No attendance records'])
        writer.writerow([])
        
        # Footer
        writer.writerow(['=' * 50])
        writer.writerow([f'Report Generated: {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}'])
        writer.writerow(['Faculty Tracker System'])
        writer.writerow(['=' * 50])
        
        return response


class TeacherScheduleView(View):
    """Teacher's weekly schedule management view"""
    
    def get(self, request):
        """Show teacher's weekly schedule"""
        from accounts.models import TeacherProfile
        
        # Get the teacher profile from accounts app
        try:
            teacher_profile = TeacherProfile.objects.get(user=request.user)
            # Get or create the corresponding Teacher record
            teacher = Teacher.objects.get(email=request.user.email)
        except (TeacherProfile.DoesNotExist, Teacher.DoesNotExist):
            messages.error(request, 'Teacher profile not found. Please contact administrator.')
            return redirect('accounts:teacher_dashboard')
        
        # Get all schedule slots for this teacher
        slots = teacher.weekly_slots.filter(is_active=True).select_related('subject', 'subject__program').order_by('day_of_week', 'start_time')
        
        # Organize slots by day
        schedule_by_day = {}
        for day_num in range(7):
            day_slots = [s for s in slots if s.day_of_week == day_num]
            if day_slots:
                schedule_by_day[day_num] = day_slots
        
        # Get assigned subjects for the form
        assigned_subjects = teacher.assigned_subjects.filter(is_active=True)
        
        context = {
            'teacher': teacher,
            'schedule_by_day': schedule_by_day,
            'assigned_subjects': assigned_subjects,
            'days_of_week': WeeklyScheduleSlot.DAYS_OF_WEEK,
        }
        
        return render(request, 'accounts/teacher_schedule.html', context)
    
    def post(self, request):
        """Add a new schedule slot"""
        from accounts.models import TeacherProfile
        
        try:
            teacher_profile = TeacherProfile.objects.get(user=request.user)
            teacher = Teacher.objects.get(email=request.user.email)
        except (TeacherProfile.DoesNotExist, Teacher.DoesNotExist):
            messages.error(request, 'Teacher profile not found.')
            return redirect('accounts:teacher_schedule')
        
        # Get form data
        subject_id = request.POST.get('subject')
        day_of_week = request.POST.get('day_of_week')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        room = request.POST.get('room', '')
        notes = request.POST.get('notes', '')
        
        # Validate data
        if not all([subject_id, day_of_week, start_time, end_time]):
            messages.error(request, 'Please fill in all required fields.')
            return redirect('accounts:teacher_schedule')
        
        try:
            subject = Subject.objects.get(id=subject_id)
            
            # Check for time format
            from datetime import datetime
            start = datetime.strptime(start_time, '%H:%M').time()
            end = datetime.strptime(end_time, '%H:%M').time()
            
            if start >= end:
                messages.error(request, 'End time must be after start time.')
                return redirect('accounts:teacher_schedule')
            
            # Check for overlapping slots
            overlapping = teacher.weekly_slots.filter(
                day_of_week=day_of_week,
                is_active=True
            )
            
            for slot in overlapping:
                if (start < slot.end_time and end > slot.start_time):
                    messages.error(request, 
                        f'You already have a class scheduled on {slot.get_day_name()} '
                        f'from {slot.start_time} to {slot.end_time}.'
                    )
                    return redirect('accounts:teacher_schedule')
            
            # Create the slot
            WeeklyScheduleSlot.objects.create(
                teacher=teacher,
                subject=subject,
                day_of_week=day_of_week,
                start_time=start,
                end_time=end,
                room=room,
                notes=notes
            )
            
            messages.success(request, 'Schedule slot added successfully!')
            
        except Subject.DoesNotExist:
            messages.error(request, 'Invalid subject selected.')
        except ValueError as e:
            messages.error(request, f'Error: {str(e)}')
        
        return redirect('accounts:teacher_schedule')


class DeleteScheduleSlotView(View):
    """Delete a schedule slot"""
    
    def post(self, request, slot_id):
        from accounts.models import TeacherProfile
        
        try:
            teacher_profile = TeacherProfile.objects.get(user=request.user)
            teacher = Teacher.objects.get(email=request.user.email)
        except (TeacherProfile.DoesNotExist, Teacher.DoesNotExist):
            return JsonResponse({'success': False, 'error': 'Teacher profile not found.'})
        
        try:
            slot = WeeklyScheduleSlot.objects.get(id=slot_id, teacher=teacher)
            slot.delete()
            return JsonResponse({'success': True})
        except WeeklyScheduleSlot.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Slot not found.'})


class ScheduleConflictReportView(View):
    """View for detecting and displaying schedule conflicts - Redirects to Schedule Analysis"""
    
    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        """Redirect to schedule analysis with conflicts showing"""
        program_id = request.GET.get('program')
        url = reverse('faculty:schedule_analysis') + '?show_conflicts=yes'
        if program_id:
            url += f'&program={program_id}'
        return redirect(url)


class ExportScheduleView(View):
    """Export schedule to CSV"""
    
    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        """Export all schedules to CSV"""
        teacher_id = request.GET.get('teacher')
        
        if teacher_id:
            teacher = get_object_or_404(Teacher, id=teacher_id)
            slots = teacher.weekly_slots.filter(is_active=True).select_related(
                'subject', 'subject__program'
            ).order_by('day_of_week', 'start_time')
        else:
            slots = WeeklyScheduleSlot.objects.filter(
                is_active=True
            ).select_related(
                'teacher', 'subject', 'subject__program'
            ).order_by('teacher__last_name', 'day_of_week', 'start_time')
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="schedule_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Teacher', 'Subject', 'Program', 'Day', 'Start Time', 'End Time', 'Room', 'Notes'])
        
        for slot in slots:
            writer.writerow([
                slot.teacher.full_name,
                slot.subject.name,
                slot.subject.program.name,
                slot.get_day_name(),
                slot.start_time,
                slot.end_time,
                slot.room or 'N/A',
                slot.notes or 'N/A'
            ])
        
        return response


class ExportScheduleByProgramView(View):
    """Export schedules grouped by program with conflict detection"""
    
    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        """Export schedules grouped by program with conflict detection"""
        program_id = request.GET.get('program')
        include_conflicts = request.GET.get('include_conflicts', 'yes')
        
        # Get all programs
        if program_id:
            programs = Program.objects.filter(id=program_id).prefetch_related(
                'subject_set__weekly_slots'
            )
        else:
            programs = Program.objects.all().prefetch_related(
                'subject_set__weekly_slots'
            )
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="schedule_by_program_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        
        # Write header
        writer.writerow(['=' * 80])
        writer.writerow(['FACULTY TRACKER - SCHEDULE REPORT BY PROGRAM'])
        writer.writerow(['Generated on:', timezone.now().strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow(['=' * 80])
        writer.writerow([])
        
        # Detect conflicts across all slots
        all_slots = WeeklyScheduleSlot.objects.filter(is_active=True).select_related(
            'teacher', 'subject', 'subject__program'
        )
        
        conflicts = []
        for i, slot1 in enumerate(all_slots):
            for slot2 in list(all_slots)[i+1:]:
                # Check if same day and overlapping times
                if slot1.day_of_week == slot2.day_of_week:
                    if (slot1.start_time < slot2.end_time and slot1.end_time > slot2.start_time):
                        # Check if same program (schedule conflict)
                        if slot1.subject.program_id == slot2.subject.program_id:
                            conflicts.append({
                                'slot1': slot1,
                                'slot2': slot2,
                                'description': f"Both {slot1.teacher.full_name} and {slot2.teacher.full_name} have {slot1.subject.name} on {slot1.get_day_name()} at overlapping times"
                            })
        
        # Write conflicts section if requested
        if include_conflicts == 'yes' and conflicts:
            writer.writerow(['=' * 80])
            writer.writerow(['SCHEDULE CONFLICTS DETECTED'])
            writer.writerow(['=' * 80])
            writer.writerow([f'Total Conflicts: {len(conflicts)}'])
            writer.writerow([])
            
            for idx, conflict in enumerate(conflicts, 1):
                writer.writerow([f'Conflict #{idx}'])
                writer.writerow(['Teacher 1', conflict['slot1'].teacher.full_name])
                writer.writerow(['Subject 1', conflict['slot1'].subject.name])
                writer.writerow(['Day', conflict['slot1'].get_day_name()])
                writer.writerow(['Time', f"{conflict['slot1'].start_time} - {conflict['slot1'].end_time}"])
                writer.writerow([])
                writer.writerow(['Teacher 2', conflict['slot2'].teacher.full_name])
                writer.writerow(['Subject 2', conflict['slot2'].subject.name])
                writer.writerow(['Day', conflict['slot2'].get_day_name()])
                writer.writerow(['Time', f"{conflict['slot2'].start_time} - {conflict['slot2'].end_time}"])
                writer.writerow(['-' * 40])
            writer.writerow([])
        
        # Write schedules grouped by program
        for program in programs:
            # Get all slots for subjects in this program
            program_slots = WeeklyScheduleSlot.objects.filter(
                is_active=True,
                subject__program=program
            ).select_related(
                'teacher', 'subject', 'subject__program'
            ).order_by('day_of_week', 'start_time')
            
            if not program_slots:
                continue
            
            writer.writerow(['=' * 80])
            writer.writerow([f'PROGRAM: {program.name} ({program.code})'])
            writer.writerow(['=' * 80])
            writer.writerow([])
            
            # Group by day
            days_of_week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            
            for day_num, day_name in enumerate(days_of_week):
                day_slots = [s for s in program_slots if s.day_of_week == day_num]
                if not day_slots:
                    continue
                
                writer.writerow([f'Day: {day_name}'])
                writer.writerow(['-' * 60])
                writer.writerow(['Teacher', 'Subject', 'Code', 'Start Time', 'End Time', 'Room', 'Notes'])
                writer.writerow(['-' * 60])
                
                for slot in day_slots:
                    # Check if this slot is involved in a conflict
                    is_conflict = any(
                        (c['slot1'].id == slot.id or c['slot2'].id == slot.id) 
                        for c in conflicts
                    )
                    conflict_marker = ' [CONFLICT]' if is_conflict else ''
                    
                    writer.writerow([
                        slot.teacher.full_name + conflict_marker,
                        slot.subject.name,
                        slot.subject.code,
                        str(slot.start_time),
                        str(slot.end_time),
                        slot.room or 'N/A',
                        slot.notes or 'N/A'
                    ])
                writer.writerow([])
            
            # Summary for program
            writer.writerow(['-' * 60])
            writer.writerow([f'Summary for {program.name}'])
            writer.writerow(['Total Slots:', program_slots.count()])
            writer.writerow(['Unique Teachers:', program_slots.values('teacher').distinct().count()])
            writer.writerow(['-' * 60])
            writer.writerow([])
        
        # Write summary of all programs
        writer.writerow(['=' * 80])
        writer.writerow(['OVERALL SUMMARY'])
        writer.writerow(['=' * 80])
        
        total_slots = WeeklyScheduleSlot.objects.filter(is_active=True).count()
        total_teachers = Teacher.objects.filter(status='active').count()
        total_programs = Program.objects.count()
        
        writer.writerow(['Total Programs:', total_programs])
        writer.writerow(['Total Active Teachers:', total_teachers])
        writer.writerow(['Total Schedule Slots:', total_slots])
        writer.writerow(['Total Conflicts:', len(conflicts)])
        
        return response


class ScheduleAnalysisView(View):
    """Comprehensive schedule analysis view with filters, conflicts, and exports"""
    
    @method_decorator(login_required)
    @method_decorator(user_passes_test(is_owner))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        """Show comprehensive schedule analysis"""
        # Get filter parameters
        teacher_id = request.GET.get('teacher')
        department_id = request.GET.get('department')
        day = request.GET.get('day')
        program_id = request.GET.get('program')
        show_conflicts = request.GET.get('show_conflicts') == 'yes'
        
        # Base queryset for teachers
        teachers = Teacher.objects.filter(status='active').prefetch_related('departments')
        
        # Apply filters
        if teacher_id:
            teachers = teachers.filter(id=teacher_id)
        
        if department_id:
            teachers = teachers.filter(departments__id=department_id).distinct()
        
        # Get all active teachers for dropdown
        all_active_teachers = Teacher.objects.filter(status='active').order_by('last_name', 'first_name')
        
        # Get schedule slots for filtered teachers
        teachers_list = []
        all_slots = []
        
        for teacher in teachers.order_by('last_name', 'first_name'):
            slots = teacher.weekly_slots.filter(is_active=True).select_related(
                'subject', 'subject__program'
            ).order_by('day_of_week', 'start_time')
            
            # Filter slots by day if specified
            if day:
                slots = slots.filter(day_of_week=day)
            
            # Filter slots by program if specified
            if program_id:
                slots = slots.filter(subject__program_id=program_id)
            
            # Organize by day
            schedule_by_day = {}
            for day_num in range(7):
                day_slots = [s for s in slots if s.day_of_week == day_num]
                if day_slots:
                    schedule_by_day[day_num] = day_slots
                    all_slots.extend(day_slots)
            
            if schedule_by_day or not (teacher_id or department_id or day or program_id):
                teachers_list.append({
                    'teacher': teacher,
                    'schedule_by_day': schedule_by_day,
                    'total_slots': slots.count()
                })
        
        # Detect conflicts across all slots
        conflicts = []
        for i, slot1 in enumerate(all_slots):
            for slot2 in list(all_slots)[i+1:]:
                # Check if same day and overlapping times
                if slot1.day_of_week == slot2.day_of_week:
                    if (slot1.start_time < slot2.end_time and slot1.end_time > slot2.start_time):
                        # Check if same program (schedule conflict)
                        if slot1.subject.program_id == slot2.subject.program_id:
                            # Avoid duplicate conflicts
                            conflict_key = frozenset([slot1.id, slot2.id])
                            if conflict_key not in [frozenset([c['slot1'].id, c['slot2'].id]) for c in conflicts]:
                                conflicts.append({
                                    'slot1': slot1,
                                    'slot2': slot2,
                                    'description': f"Both {slot1.teacher.full_name} and {slot2.teacher.full_name} have classes in {slot1.subject.program.name} on {slot1.get_day_name()} at overlapping times"
                                })
        
        # Get all departments and programs for filters
        departments = Department.objects.all().order_by('name')
        programs = Program.objects.all().order_by('name')
        
        context = {
            'teachers_list': teachers_list,
            'all_teachers': all_active_teachers,
            'departments': departments,
            'programs': programs,
            'days_of_week': WeeklyScheduleSlot.DAYS_OF_WEEK,
            'selected_teacher': teacher_id,
            'selected_department': department_id,
            'selected_day': day,
            'selected_program': program_id,
            'show_conflicts': show_conflicts,
            'conflicts': conflicts[:50],  # Limit to 50 for display
            'total_conflicts': len(conflicts),
            'total_slots_all': len(all_slots),
        }
        
        return render(request, 'faculty/schedule_analysis.html', context)
