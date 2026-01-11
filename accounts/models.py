from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.validators import MinValueValidator, MaxValueValidator


class TeacherProfile(models.Model):
    """Extended profile for teachers with approval status"""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, blank=True)
    qualification = models.CharField(max_length=100, blank=True)
    specialization = models.CharField(max_length=100, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_approved = models.BooleanField(default=False)
    approval_date = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_teachers')
    photo = models.ImageField(upload_to='teachers/', null=True, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ], default='prefer_not_to_say')
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True)
    employee_id = models.CharField(max_length=20, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Teacher Profile'
        verbose_name_plural = 'Teacher Profiles'

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.user.email})"

    @property
    def full_name(self):
        return f"{self.user.first_name} {self.user.last_name}"

    @property
    def is_active_teacher(self):
        return self.user.is_active and self.is_approved


class SubjectAdditionRequest(models.Model):
    """Request from teachers to add new subjects or access existing ones"""

    REQUEST_TYPE_CHOICES = [
        ('new', 'Add New Subject'),
        ('existing', 'Access Existing Subject'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='subject_requests')
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPE_CHOICES, default='new')

    # For new subject requests
    program = models.ForeignKey('faculty.Program', on_delete=models.CASCADE, null=True, blank=True)
    subject_name = models.CharField(max_length=100, blank=True)
    subject_code = models.CharField(max_length=20, blank=True)
    subject_type = models.CharField(max_length=20, choices=[
        ('theory', 'Theory'),
        ('practical', 'Practical'),
        ('both', 'Both'),
    ], default='theory')
    semester = models.CharField(max_length=50, blank=True, default='', help_text="Semester (optional)")
    credits = models.PositiveIntegerField(default=1)

    # For existing subject access requests
    existing_subject = models.ForeignKey('faculty.Subject', on_delete=models.CASCADE, null=True, blank=True)

    description = models.TextField(blank=True)
    reason = models.TextField(help_text="Reason for this request")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Subject Addition Request'
        verbose_name_plural = 'Subject Addition Requests'
        ordering = ['-created_at']

    def __str__(self):
        if self.request_type == 'existing' and self.existing_subject:
            return f"Access to {self.existing_subject.name} - {self.get_status_display()}"
        return f"{self.subject_name} - {self.program.name if self.program else 'N/A'} ({self.get_status_display()})"


class ClassLog(models.Model):
    """Log of classes taught by teachers"""

    MODE_CHOICES = [
        ('offline', 'Offline'),
        ('online', 'Online'),
    ]

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, related_name='class_logs')
    subject = models.ForeignKey('faculty.Subject', on_delete=models.CASCADE, null=True, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    duration = models.DecimalField(max_digits=5, decimal_places=2, help_text="Duration in hours")
    topics_covered = models.TextField(help_text="Topics covered in this class")
    mode = models.CharField(max_length=20, choices=MODE_CHOICES, default='offline', help_text="Class mode: Offline or Online")
    location = models.CharField(max_length=100, blank=True, help_text="Room number for offline, or platform/URL for online")
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Class Log'
        verbose_name_plural = 'Class Logs'
        ordering = ['-date', '-start_time']

    def __str__(self):
        teacher_name = self.teacher.full_name if self.teacher else 'Unknown'
        subject_name = self.subject.name if self.subject else 'General'
        return f"{teacher_name} - {subject_name} ({self.date})"

    @property
    def formatted_time(self):
        return f"{self.start_time.strftime('%I:%M %p')} - {self.end_time.strftime('%I:%M %p')}"


@receiver(post_save, sender=User)
def create_teacher_profile(sender, instance, created, **kwargs):
    """Create TeacherProfile when a new User is created"""
    if created and not hasattr(instance, 'teacher_profile'):
        TeacherProfile.objects.create(user=instance)
