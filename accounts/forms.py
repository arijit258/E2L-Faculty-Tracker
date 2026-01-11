from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import TeacherProfile, SubjectAdditionRequest, ClassLog


class TeacherSignupForm(UserCreationForm):
    """Form for teacher registration"""
    
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Email Address'
    }))
    first_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'First Name'
    }))
    last_name = forms.CharField(max_length=50, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Last Name'
    }))
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Username'
    }))
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Password'
    }), label="Password")
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Confirm Password'
    }), label="Confirm Password")
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = ''
        self.fields['password1'].help_text = ''
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username


class TeacherProfileForm(forms.ModelForm):
    """Form for updating teacher profile"""
    
    class Meta:
        model = TeacherProfile
        fields = [
            'phone', 'department', 'qualification', 'specialization',
            'experience_years', 'photo', 'address',
            'date_of_birth', 'gender', 'emergency_contact_name',
            'emergency_contact_phone', 'employee_id', 'hire_date'
        ]
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'department': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Department'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Qualification'}),
            'specialization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Specialization'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'photo': forms.FileInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Address'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Emergency Contact Name'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Emergency Contact Phone'}),
            'employee_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employee ID'}),
            'hire_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class SubjectRequestForm(forms.ModelForm):
    """Form for requesting new subject addition or access to existing subjects"""

    class Meta:
        model = SubjectAdditionRequest
        fields = ['request_type', 'existing_subject', 'program', 'subject_name', 'subject_code', 'subject_type', 'semester', 'credits', 'description', 'reason']
        widgets = {
            'request_type': forms.RadioSelect(attrs={'class': 'form-check-input'}),
            'existing_subject': forms.Select(attrs={'class': 'form-control form-select', 'id': 'id_existing_subject'}),
            'program': forms.Select(attrs={'class': 'form-control form-select'}),
            'subject_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject Name'}),
            'subject_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Subject Code'}),
            'subject_type': forms.Select(attrs={'class': 'form-control form-select'}),
            'semester': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Semester (optional)'}),
            'credits': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '10'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Subject Description'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Reason for this request'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make semester field optional
        self.fields['semester'].required = False
        self.fields['description'].required = False

        # Set up choices for existing subjects
        from faculty.models import Subject
        active_subjects = Subject.objects.filter(is_active=True).select_related('program').order_by('program', 'name')
        subject_choices = [('', 'Select a subject...')]
        for subj in active_subjects:
            subject_choices.append((subj.id, f"{subj.code} - {subj.name} ({subj.program.name})"))
        self.fields['existing_subject'].choices = subject_choices
        self.fields['existing_subject'].widget.choices = subject_choices

    def clean(self):
        cleaned_data = super().clean()
        request_type = cleaned_data.get('request_type')
        existing_subject = cleaned_data.get('existing_subject')
        program = cleaned_data.get('program')
        subject_name = cleaned_data.get('subject_name')
        subject_code = cleaned_data.get('subject_code')

        if request_type == 'new':
            if not program:
                raise forms.ValidationError({'program': 'Program is required for new subject requests.'})
            if not subject_name:
                raise forms.ValidationError({'subject_name': 'Subject name is required.'})
            if not subject_code:
                raise forms.ValidationError({'subject_code': 'Subject code is required.'})
        elif request_type == 'existing':
            if not existing_subject:
                raise forms.ValidationError({'existing_subject': 'Please select a subject to access.'})

        return cleaned_data


class ClassLogForm(forms.ModelForm):
    """Form for logging classes"""
    
    class Meta:
        model = ClassLog
        fields = ['subject', 'date', 'start_time', 'end_time', 'duration', 'topics_covered', 'mode', 'location', 'notes', 'status']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-control form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'duration': forms.NumberInput(attrs={'class': 'form-control', 'min': '0.5', 'step': '0.5', 'placeholder': 'Auto-calculated', 'readonly': 'readonly'}),
            'topics_covered': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Topics covered in this class'}),
            'mode': forms.HiddenInput(),  # Hidden as we use radio buttons instead
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Room number or online platform'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Additional Notes'}),
            'status': forms.Select(attrs={'class': 'form-control form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)
        if teacher:
            # Get subjects from the Teacher model in faculty app
            from faculty.models import Teacher as FacultyTeacher
            try:
                # Try to get the faculty Teacher object
                faculty_teacher = FacultyTeacher.objects.filter(email=teacher.user.email).first()
                if faculty_teacher:
                    # Get subjects assigned to this teacher
                    self.fields['subject'].queryset = faculty_teacher.subjects.filter(is_active=True)
                else:
                    # If no faculty Teacher found, show all active subjects
                    from faculty.models import Subject
                    self.fields['subject'].queryset = Subject.objects.filter(is_active=True)
            except Exception:
                # Fallback to all active subjects
                from faculty.models import Subject
                self.fields['subject'].queryset = Subject.objects.filter(is_active=True)
