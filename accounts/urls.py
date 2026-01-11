from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # 认证相关
    path('signup/', views.teacher_signup, name='teacher_signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    # 教师仪表板
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/profile/', views.teacher_profile, name='teacher_profile'),
    path('teacher/log-class/', views.log_class, name='log_class'),
    path('teacher/class-history/', views.class_history, name='class_history'),
    path('teacher/request-subject/', views.request_subject, name='request_subject'),
    path('teacher/sync-faculty/', views.teacher_sync_faculty, name='teacher_sync_faculty'),
    path('teacher/schedule/', views.teacher_schedule_view, name='teacher_schedule'),
    path('teacher/schedule/delete/<int:slot_id>/', views.delete_schedule_slot_view, name='delete_schedule_slot'),
    
    # 所有者仪表板
    path('owner/dashboard/', views.owner_dashboard_view, name='owner_dashboard'),
    path('owner/teachers/', views.manage_teachers, name='manage_teachers'),
    path('owner/teachers/<int:teacher_id>/approve/', views.approve_teacher, name='approve_teacher'),
    path('owner/teachers/<int:teacher_id>/reject/', views.reject_teacher, name='reject_teacher'),
    path('owner/teachers/<int:teacher_id>/sync/', views.sync_faculty_teacher, name='sync_faculty_teacher'),
    path('owner/subject-requests/', views.manage_subject_requests, name='manage_subject_requests'),
    path('owner/subject-requests/<int:request_id>/approve/', views.approve_subject_request, name='approve_subject_request'),
    path('owner/subject-requests/<int:request_id>/reject/', views.reject_subject_request, name='reject_subject_request'),
]
