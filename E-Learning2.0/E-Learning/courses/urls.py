from django.urls import path
from . import views

urlpatterns = [
    # Home and Auth
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Admin URLs
    path('manage-users/', views.manage_users, name='manage_users'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    
    # Teacher URLs
    path('upload-video/', views.upload_video, name='upload_video'),
    path('create-quiz/', views.create_quiz, name='create_quiz'),
    path('add-questions/<int:quiz_id>/', views.add_questions, name='add_questions'),
    
    # Teacher Management URLs
    path('teacher/courses/', views.teacher_courses, name='teacher_courses'),
    path('teacher/videos/', views.teacher_videos, name='teacher_videos'),
    path('teacher/quizzes/', views.teacher_quizzes, name='teacher_quizzes'),
    path('teacher/students/', views.teacher_students, name='teacher_students'),
    path('delete-video/<int:video_id>/', views.delete_video, name='delete_video'),
    path('delete-quiz/<int:quiz_id>/', views.delete_quiz, name='delete_quiz'),
    
    # Student URLs
    path('update-preferences/', views.update_preferences, name='update_preferences'),
    path('progress/', views.student_progress, name='student_progress'),
    path('videos/', views.video_list, name='video_list'),
    path('video/<int:video_id>/', views.video_detail, name='video_detail'),
    path('quizzes/', views.quiz_list, name='quiz_list'),
    path('quiz/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('quiz/<int:quiz_id>/results/', views.quiz_results, name='quiz_results'),
    
    # Legacy course URLs (for backward compatibility)
    path('courses/', views.course_list, name='course_list'),
    path('add-course/', views.add_course, name='add_course'),
    path('edit-course/<int:course_id>/', views.edit_course, name='edit_course'),
    path('delete-course/<int:course_id>/', views.delete_course, name='delete_course'),
    path('enroll/<int:course_id>/', views.enroll_course, name='enroll_course'),
]