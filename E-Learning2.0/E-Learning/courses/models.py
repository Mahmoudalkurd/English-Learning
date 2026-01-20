from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_delete
from django.dispatch import receiver
import os

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    ]
    
    LEVEL_CHOICES = [
        ('basic', 'Basic'),
        ('advanced', 'Advanced'),
    ]
    
    CATEGORY_CHOICES = [
        ('grammar', 'Grammar'),
        ('vocabulary', 'Vocabulary'),
        ('listening', 'Listening'),
        ('speaking', 'Speaking'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, blank=True, null=True)
    preferred_category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='grammar')
    
    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Video(models.Model):
    LEVEL_CHOICES = [
        ('basic', 'Basic'),
        ('advanced', 'Advanced'),
    ]
    
    CATEGORY_CHOICES = [
        ('grammar', 'Grammar'),
        ('vocabulary', 'Vocabulary'),
        ('listening', 'Listening'),
        ('speaking', 'Speaking'),
    ]
    
    VIDEO_TYPE_CHOICES = [
        ('file', 'Upload Video File'),
        ('youtube', 'YouTube Link'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    video_type = models.CharField(max_length=10, choices=VIDEO_TYPE_CHOICES, default='file')
    file = models.FileField(upload_to='videos/', blank=True, null=True)
    youtube_url = models.URLField(blank=True, null=True, help_text="YouTube video URL")
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES)
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'teacher'})
    created_at = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return self.title
    
    def get_youtube_embed_id(self):
        """Extract YouTube video ID from URL for embedding"""
        if self.youtube_url:
            import re
            # Handle various YouTube URL formats
            patterns = [
                r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
                r'youtube\.com\/watch\?.*v=([^&\n?#]+)'
            ]
            for pattern in patterns:
                match = re.search(pattern, self.youtube_url)
                if match:
                    return match.group(1)
        return None
    
    def get_youtube_embed_url(self):
        """Get YouTube embed URL"""
        video_id = self.get_youtube_embed_id()
        if video_id:
            return f"https://www.youtube.com/embed/{video_id}"
        return None
    
    def get_file_size(self):
        """Get human readable file size"""
        if self.video_type == 'file' and self.file:
            try:
                size = self.file.size
                for unit in ['B', 'KB', 'MB', 'GB']:
                    if size < 1024.0:
                        return f"{size:.1f} {unit}"
                    size /= 1024.0
                return f"{size:.1f} TB"
            except (OSError, ValueError):
                return "Unknown size"
        return None
    
    class Meta:
        ordering = ['-created_at']


# Signal to delete video file when Video object is deleted
@receiver(post_delete, sender=Video)
def delete_video_file(sender, instance, **kwargs):
    """
    Deletes the physical video file from the filesystem when a Video object is deleted.
    Only deletes files for file-type videos, not YouTube videos.
    """
    if instance.video_type == 'file' and instance.file:
        if os.path.isfile(instance.file.path):
            try:
                os.remove(instance.file.path)
                print(f"Deleted video file: {instance.file.path}")
            except OSError as e:
                print(f"Error deleting video file {instance.file.path}: {e}")



class Quiz(models.Model):
    QUIZ_TYPES = [
        ('mcq', 'Multiple Choice'),
        ('fillblank', 'Fill in the Blank'),
    ]
    
    LEVEL_CHOICES = [
        ('basic', 'Basic'),
        ('advanced', 'Advanced'),
    ]
    
    CATEGORY_CHOICES = [
        ('grammar', 'Grammar'),
        ('vocabulary', 'Vocabulary'),
        ('listening', 'Listening'),
        ('speaking', 'Speaking'),
    ]
    
    title = models.CharField(max_length=200)
    quiz_type = models.CharField(max_length=10, choices=QUIZ_TYPES)
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'teacher'})
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES)
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    created_at = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']

class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    # For MCQ questions - stored as JSON or separate fields
    option_a = models.CharField(max_length=200, blank=True, null=True)
    option_b = models.CharField(max_length=200, blank=True, null=True)
    option_c = models.CharField(max_length=200, blank=True, null=True)
    option_d = models.CharField(max_length=200, blank=True, null=True)
    correct_answer = models.CharField(max_length=200)
    
    def __str__(self):
        return f"{self.quiz.title} - {self.question_text[:50]}"

class StudentAnswer(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'student'})
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.CharField(max_length=200)
    is_correct = models.BooleanField()
    answered_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ('student', 'question')
    
    def __str__(self):
        return f"{self.student.username} - {self.question.quiz.title}"

class StudentProgress(models.Model):
    student = models.OneToOneField(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'student'})
    total_quizzes_completed = models.IntegerField(default=0)
    total_videos_watched = models.IntegerField(default=0)
    total_correct_answers = models.IntegerField(default=0)
    total_questions_answered = models.IntegerField(default=0)
    average_score = models.FloatField(default=0.0)
    learning_streak = models.IntegerField(default=0)
    last_activity = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.student.username} - Progress"
    
    def get_accuracy_percentage(self):
        if self.total_questions_answered > 0:
            return (self.total_correct_answers / self.total_questions_answered) * 100
        return 0
    
    def get_category_progress(self):
        """Get progress breakdown by category"""
        categories = ['grammar', 'vocabulary', 'listening', 'speaking']
        progress = {}
        
        for category in categories:
            # Get quizzes completed in this category
            completed_quizzes = Quiz.objects.filter(
                questions__studentanswer__student=self.student,
                category=category
            ).distinct().count()
            
            # Get total correct answers in this category
            correct_answers = StudentAnswer.objects.filter(
                student=self.student,
                question__quiz__category=category,
                is_correct=True
            ).count()
            
            # Get total questions answered in this category
            total_questions = StudentAnswer.objects.filter(
                student=self.student,
                question__quiz__category=category
            ).count()
            
            accuracy = (correct_answers / total_questions * 100) if total_questions > 0 else 0
            
            progress[category] = {
                'completed_quizzes': completed_quizzes,
                'accuracy': accuracy,
                'total_questions': total_questions
            }
        
        return progress

class VideoWatchHistory(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'student'})
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    watched_at = models.DateTimeField(default=timezone.now)
    completed = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ('student', 'video')
    
    def __str__(self):
        return f"{self.student.username} watched {self.video.title}"

# Keep existing models for backward compatibility
class Course(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'teacher'})
    created_at = models.DateTimeField(default=timezone.now)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-created_at']

class Enrollment(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'userprofile__role': 'student'})
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    date_enrolled = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ('student', 'course')
    
    def __str__(self):
        return f"{self.student.username} enrolled in {self.course.title}"
# Signal to update student progress when quiz is completed
@receiver(models.signals.post_save, sender=StudentAnswer)
def update_student_progress(sender, instance, created, **kwargs):
    """Update student progress when they answer questions"""
    if created:
        progress, created = StudentProgress.objects.get_or_create(student=instance.student)
        
        # Update totals
        progress.total_questions_answered = StudentAnswer.objects.filter(student=instance.student).count()
        progress.total_correct_answers = StudentAnswer.objects.filter(student=instance.student, is_correct=True).count()
        progress.total_quizzes_completed = Quiz.objects.filter(questions__studentanswer__student=instance.student).distinct().count()
        
        # Calculate average score
        if progress.total_questions_answered > 0:
            progress.average_score = (progress.total_correct_answers / progress.total_questions_answered) * 100
        
        progress.last_activity = timezone.now()
        progress.save()