from django.contrib import admin
from .models import UserProfile, Course, Enrollment, Video, Quiz, Question, StudentAnswer

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'level', 'preferred_category']
    list_filter = ['role', 'level', 'preferred_category']
    search_fields = ['user__username', 'user__email']

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'teacher', 'created_at']
    list_filter = ['teacher', 'created_at']
    search_fields = ['title', 'description']

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'date_enrolled']
    list_filter = ['course', 'date_enrolled']

@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'level', 'uploaded_by', 'created_at']
    list_filter = ['category', 'level', 'uploaded_by', 'created_at']
    search_fields = ['title', 'description']

@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'quiz_type', 'category', 'level', 'teacher', 'created_at']
    list_filter = ['quiz_type', 'category', 'level', 'teacher', 'created_at']
    search_fields = ['title']

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['quiz', 'question_text', 'correct_answer']
    list_filter = ['quiz__category', 'quiz__level', 'quiz__quiz_type']
    search_fields = ['question_text']

@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ['student', 'question', 'answer', 'is_correct', 'answered_at']
    list_filter = ['is_correct', 'answered_at', 'question__quiz__category']
    search_fields = ['student__username', 'question__question_text']