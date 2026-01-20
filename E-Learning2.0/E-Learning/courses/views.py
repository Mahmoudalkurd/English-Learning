from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import IntegrityError
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta
from .models import Course, Enrollment, UserProfile, Video, Quiz, Question, StudentAnswer, StudentProgress, VideoWatchHistory
from .forms import CustomUserCreationForm, CourseForm, VideoForm, QuizForm, QuestionForm, StudentPreferenceForm

def home(request):
    videos = Video.objects.all()[:6]  # Show latest 6 videos
    return render(request, 'courses/home.html', {'videos': videos})

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

@login_required
def dashboard(request):
    try:
        user_profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        # Create profile if it doesn't exist
        user_profile = UserProfile.objects.create(user=request.user, role='student')
    
    if user_profile.role == 'admin':
        teachers = User.objects.filter(userprofile__role='teacher')
        students = User.objects.filter(userprofile__role='student')
        return render(request, 'courses/admin_dashboard.html', {
            'teachers': teachers,
            'students': students
        })
    elif user_profile.role == 'teacher':
        videos = Video.objects.filter(uploaded_by=request.user)
        quizzes = Quiz.objects.filter(teacher=request.user)
        courses = Course.objects.filter(teacher=request.user)
        
        # Count total students (enrolled + quiz takers)
        enrolled_students = Enrollment.objects.filter(course__teacher=request.user).values('student').distinct().count()
        quiz_students = StudentAnswer.objects.filter(question__quiz__teacher=request.user).values('student').distinct().count()
        total_students = max(enrolled_students, quiz_students)  # Use the higher count to avoid duplicates
        
        # Add enrollment count to each course
        courses_with_enrollments = []
        for course in courses:
            enrollment_count = Enrollment.objects.filter(course=course).count()
            course.enrollment_count = enrollment_count
            courses_with_enrollments.append(course)
        
        # Get recent enrolled students for preview
        recent_students = Enrollment.objects.filter(
            course__teacher=request.user
        ).select_related('student').order_by('-date_enrolled')[:5]
        
        return render(request, 'courses/teacher_dashboard.html', {
            'videos': videos,
            'quizzes': quizzes,
            'courses': courses_with_enrollments,
            'total_students': total_students,
            'recent_students': recent_students
        })
    else:  # student
        # Get student's preferences
        level = user_profile.level
        category = user_profile.preferred_category
        
        # Filter videos based on preferences
        videos = Video.objects.all()
        if level:
            videos = videos.filter(level=level)
        if category:
            videos = videos.filter(category=category)
        
        # Get available quizzes
        quizzes = Quiz.objects.all()
        if level:
            quizzes = quizzes.filter(level=level)
        if category:
            quizzes = quizzes.filter(category=category)
        
        # Get completed quizzes
        completed_quizzes = Quiz.objects.filter(
            questions__studentanswer__student=request.user
        ).distinct()
        
        return render(request, 'courses/student_dashboard.html', {
            'videos': videos[:6],
            'quizzes': quizzes[:6],
            'completed_quizzes': completed_quizzes,
            'user_profile': user_profile
        })

# Admin Views
@login_required
def manage_users(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    teachers = User.objects.filter(userprofile__role='teacher')
    students = User.objects.filter(userprofile__role='student')
    return render(request, 'courses/manage_users.html', {
        'teachers': teachers,
        'students': students
    })

@login_required
def delete_user(request, user_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'admin':
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, 'You cannot delete yourself.')
        return redirect('manage_users')
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        messages.success(request, f'User {username} deleted successfully.')
        return redirect('manage_users')
    
    return render(request, 'courses/delete_user.html', {'user_to_delete': user})

# Teacher Views
@login_required
def upload_video(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can add videos.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = VideoForm(request.POST, request.FILES)
        if form.is_valid():
            video = form.save(commit=False)
            video.uploaded_by = request.user
            
            # Clear the unused field based on video type
            if video.video_type == 'youtube':
                video.file = None
            else:
                video.youtube_url = None
            
            video.save()
            
            if video.video_type == 'youtube':
                messages.success(request, 'YouTube video added successfully!')
            else:
                messages.success(request, 'Video uploaded successfully!')
            return redirect('dashboard')
    else:
        form = VideoForm()
    return render(request, 'courses/upload_video.html', {'form': form})

@login_required
def create_quiz(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can create quizzes.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = QuizForm(request.POST)
        if form.is_valid():
            quiz = form.save(commit=False)
            quiz.teacher = request.user
            quiz.save()
            messages.success(request, 'Quiz created successfully! Now add questions.')
            return redirect('add_questions', quiz_id=quiz.id)
    else:
        form = QuizForm()
    return render(request, 'courses/create_quiz.html', {'form': form})

@login_required
def add_questions(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id, teacher=request.user)
    
    if request.method == 'POST':
        form = QuestionForm(request.POST, quiz_type=quiz.quiz_type)
        if form.is_valid():
            question = form.save(commit=False)
            question.quiz = quiz
            question.save()
            messages.success(request, 'Question added successfully!')
            return redirect('add_questions', quiz_id=quiz.id)
    else:
        form = QuestionForm(quiz_type=quiz.quiz_type)
    
    questions = quiz.questions.all()
    return render(request, 'courses/add_questions.html', {
        'form': form,
        'quiz': quiz,
        'questions': questions
    })

# Student Views
@login_required
def update_preferences(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'student':
        messages.error(request, 'Only students can update preferences.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = StudentPreferenceForm(request.POST, instance=request.user.userprofile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Preferences updated successfully!')
            return redirect('dashboard')
    else:
        form = StudentPreferenceForm(instance=request.user.userprofile)
    
    return render(request, 'courses/update_preferences.html', {'form': form})

@login_required
def student_progress(request):
    user_profile = getattr(request.user, 'userprofile', None)
    # Get or create student progress
    progress, created = StudentProgress.objects.get_or_create(student=request.user)

    # Get category progress
    category_progress = {}
    try:
        if hasattr(progress, 'get_category_progress'):
            category_progress = progress.get_category_progress() or {}
        else:
            category_progress = {}
    except Exception as e:
        category_progress = {}
        print(f"Error getting category progress: {e}")

    # Get recent quiz results (last 10)
    recent_quiz_results = []
    try:
        recent_quiz_results = StudentAnswer.objects.filter(
            student=request.user
        ).select_related('question__quiz').order_by('-answered_at')[:10]
    except Exception as e:
        recent_quiz_results = []
        print(f"Error getting recent quiz results: {e}")

    # Group by quiz for recent results
    recent_quizzes = {}
    for answer in recent_quiz_results:
        quiz = getattr(answer.question, 'quiz', None)
        if not quiz:
            continue
        quiz_id = quiz.id
        if quiz_id not in recent_quizzes:
            quiz_answers = StudentAnswer.objects.filter(
                student=request.user,
                question__quiz=quiz
            )
            total_questions = quiz_answers.count()
            correct_answers = quiz_answers.filter(is_correct=True).count()
            score_percentage = (correct_answers / total_questions * 100) if total_questions > 0 else 0

            recent_quizzes[quiz_id] = {
                'quiz': quiz,
                'score': f"{correct_answers}/{total_questions}",
                'percentage': score_percentage,
                'date': answer.answered_at,
                'total_questions': total_questions,
                'correct_answers': correct_answers
            }

    # Convert to list and sort by date
    recent_quizzes_list = list(recent_quizzes.values())
    recent_quizzes_list.sort(key=lambda x: x['date'], reverse=True)
    recent_quizzes_list = recent_quizzes_list[:5]  # Show last 5 quizzes

    # Get learning streaks and activity
    current_streak = 0
    days_with_activity = []
    try:
        today = timezone.now().date()
        days_with_activity = StudentAnswer.objects.filter(
            student=request.user
        ).dates('answered_at', 'day', order='DESC')[:30]  # Last 30 days

        # Calculate current streak
        check_date = today
        for activity_date in days_with_activity:
            if activity_date == check_date:
                current_streak += 1
                check_date -= timedelta(days=1)
            else:
                break

        # Update streak in progress
        progress.learning_streak = current_streak
        progress.save()
    except Exception as e:
        current_streak = 0
        days_with_activity = []
        print(f"Error calculating learning streak: {e}")

    # Find the weakest category for recommendations
    weak_category = None
    for category, data in category_progress.items():
        if data.get('accuracy', 100) < 60 and data.get('total_questions', 0) > 0:
            weak_category = category
            break

    context = {
        'progress': progress,
        'category_progress': category_progress,
        'recent_quizzes': recent_quizzes_list,
        'current_streak': current_streak,
        'days_with_activity': len(days_with_activity),
        'user_profile': user_profile,
        'weak_category': weak_category
    }

    return render(request, 'courses/student_progress.html', context)

@login_required
def video_list(request):
    videos = Video.objects.all()
    
    # Filter by category and level if provided
    category = request.GET.get('category')
    level = request.GET.get('level')
    
    if category:
        videos = videos.filter(category=category)
    if level:
        videos = videos.filter(level=level)
    
    paginator = Paginator(videos, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'courses/video_list.html', {
        'page_obj': page_obj,
        'categories': Video.CATEGORY_CHOICES,
        'levels': Video.LEVEL_CHOICES,
        'selected_category': category,
        'selected_level': level
    })

@login_required
def video_detail(request, video_id):
    video = get_object_or_404(Video, id=video_id)
    
    # Ensure user has a profile
    try:
        user_profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        user_profile = UserProfile.objects.create(user=request.user, role='student')
    
    return render(request, 'courses/video_detail.html', {
        'video': video,
        'user_profile': user_profile
    })

@login_required
def quiz_list(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'student':
        messages.error(request, 'Only students can take quizzes.')
        return redirect('dashboard')
    
    quizzes = Quiz.objects.all()
    
    # Filter by category and level if provided
    category = request.GET.get('category')
    level = request.GET.get('level')
    
    if category:
        quizzes = quizzes.filter(category=category)
    if level:
        quizzes = quizzes.filter(level=level)
    
    # Get completed quizzes for this student
    completed_quiz_ids = Quiz.objects.filter(
        questions__studentanswer__student=request.user
    ).distinct().values_list('id', flat=True)
    
    return render(request, 'courses/quiz_list.html', {
        'quizzes': quizzes,
        'completed_quiz_ids': completed_quiz_ids,
        'categories': Quiz.CATEGORY_CHOICES,
        'levels': Quiz.LEVEL_CHOICES,
        'selected_category': category,
        'selected_level': level
    })

@login_required
def take_quiz(request, quiz_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'student':
        messages.error(request, 'Only students can take quizzes.')
        return redirect('dashboard')
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    questions = quiz.questions.all()
    
    # Check if student has already completed this quiz
    if StudentAnswer.objects.filter(student=request.user, question__quiz=quiz).exists():
        messages.info(request, 'You have already completed this quiz.')
        return redirect('quiz_results', quiz_id=quiz.id)
    
    if request.method == 'POST':
        score = 0
        total_questions = questions.count()
        
        for question in questions:
            answer = request.POST.get(f'question_{question.id}')
            if answer:
                is_correct = answer.lower().strip() == question.correct_answer.lower().strip()
                if is_correct:
                    score += 1
                
                StudentAnswer.objects.create(
                    student=request.user,
                    question=question,
                    answer=answer,
                    is_correct=is_correct
                )
        
        messages.success(request, f'Quiz completed! Your score: {score}/{total_questions}')
        return redirect('quiz_results', quiz_id=quiz.id)
    
    return render(request, 'courses/take_quiz.html', {
        'quiz': quiz,
        'questions': questions
    })

@login_required
def quiz_results(request, quiz_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'student':
        messages.error(request, 'Only students can view quiz results.')
        return redirect('dashboard')
    
    quiz = get_object_or_404(Quiz, id=quiz_id)
    student_answers = StudentAnswer.objects.filter(
        student=request.user,
        question__quiz=quiz
    ).select_related('question')
    
    if not student_answers.exists():
        messages.error(request, 'You have not taken this quiz yet.')
        return redirect('take_quiz', quiz_id=quiz.id)
    
    score = student_answers.filter(is_correct=True).count()
    total_questions = student_answers.count()
    percentage = (score / total_questions) * 100 if total_questions > 0 else 0
    
    return render(request, 'courses/quiz_results.html', {
        'quiz': quiz,
        'student_answers': student_answers,
        'score': score,
        'total_questions': total_questions,
        'percentage': percentage
    })

# Legacy views for backward compatibility
@login_required
def add_course(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can add courses.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.teacher = request.user
            course.save()
            messages.success(request, 'Course added successfully!')
            return redirect('dashboard')
    else:
        form = CourseForm()
    return render(request, 'courses/add_course.html', {'form': form})

@login_required
def edit_course(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated successfully!')
            return redirect('dashboard')
    else:
        form = CourseForm(instance=course)
    return render(request, 'courses/edit_course.html', {'form': form, 'course': course})

@login_required
def delete_course(request, course_id):
    course = get_object_or_404(Course, id=course_id, teacher=request.user)
    
    if request.method == 'POST':
        course.delete()
        messages.success(request, 'Course deleted successfully!')
        return redirect('dashboard')
    return render(request, 'courses/delete_course.html', {'course': course})

@login_required
def enroll_course(request, course_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'student':
        messages.error(request, 'Only students can enroll in courses.')
        return redirect('dashboard')
    
    course = get_object_or_404(Course, id=course_id)
    
    try:
        Enrollment.objects.create(student=request.user, course=course)
        messages.success(request, f'Successfully enrolled in {course.title}!')
    except IntegrityError:
        messages.warning(request, 'You are already enrolled in this course.')
    
    return redirect('dashboard')

def course_list(request):
    courses = Course.objects.all()
    enrolled_courses = []
    if request.user.is_authenticated:
        enrolled_courses = Enrollment.objects.filter(student=request.user).values_list('course_id', flat=True)
    return render(request, 'courses/course_list.html', {
        'courses': courses,
        'enrolled_courses': enrolled_courses
    })

# Teacher Management Views
@login_required
def teacher_courses(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can access this page.')
        return redirect('dashboard')
    
    courses = Course.objects.filter(teacher=request.user)
    return render(request, 'courses/teacher_courses.html', {'courses': courses})

@login_required
def teacher_videos(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can access this page.')
        return redirect('dashboard')
    
    videos = Video.objects.filter(uploaded_by=request.user)
    return render(request, 'courses/teacher_videos.html', {'videos': videos})

@login_required
def teacher_quizzes(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can access this page.')
        return redirect('dashboard')
    
    quizzes = Quiz.objects.filter(teacher=request.user)
    return render(request, 'courses/teacher_quizzes.html', {'quizzes': quizzes})

@login_required
def delete_video(request, video_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can delete videos.')
        return redirect('dashboard')
    
    video = get_object_or_404(Video, id=video_id, uploaded_by=request.user)
    
    if request.method == 'POST':
        video.delete()
        messages.success(request, 'Video deleted successfully!')
        return redirect('teacher_videos')
    
    return render(request, 'courses/delete_video.html', {'video': video})

@login_required
def delete_quiz(request, quiz_id):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can delete quizzes.')
        return redirect('dashboard')
    
    quiz = get_object_or_404(Quiz, id=quiz_id, teacher=request.user)
    
    if request.method == 'POST':
        quiz.delete()
        messages.success(request, 'Quiz deleted successfully!')
        return redirect('teacher_quizzes')
    
    return render(request, 'courses/delete_quiz.html', {'quiz': quiz})

@login_required
def teacher_students(request):
    if not hasattr(request.user, 'userprofile') or request.user.userprofile.role != 'teacher':
        messages.error(request, 'Only teachers can view student lists.')
        return redirect('dashboard')
    
    # Get all courses taught by this teacher
    teacher_courses = Course.objects.filter(teacher=request.user)
    
    # Get all students enrolled in teacher's courses
    enrolled_students = Enrollment.objects.filter(
        course__teacher=request.user
    ).select_related('student', 'course', 'student__userprofile')
    
    # Get students who have taken quizzes created by this teacher
    quiz_students = StudentAnswer.objects.filter(
        question__quiz__teacher=request.user
    ).select_related('student', 'student__userprofile').values(
        'student__id',
        'student__username', 
        'student__first_name',
        'student__last_name',
        'student__email',
        'student__userprofile__level',
        'student__userprofile__preferred_category'
    ).distinct()
    
    # Get student progress for students who took teacher's quizzes
    student_progress = {}
    for student_data in quiz_students:
        student_id = student_data['student__id']
        
        # Get quiz performance for this student on teacher's quizzes
        total_questions = StudentAnswer.objects.filter(
            student_id=student_id,
            question__quiz__teacher=request.user
        ).count()
        
        correct_answers = StudentAnswer.objects.filter(
            student_id=student_id,
            question__quiz__teacher=request.user,
            is_correct=True
        ).count()
        
        accuracy = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        completed_quizzes = Quiz.objects.filter(
            teacher=request.user,
            questions__studentanswer__student_id=student_id
        ).distinct().count()
        
        student_progress[student_id] = {
            'total_questions': total_questions,
            'correct_answers': correct_answers,
            'accuracy': accuracy,
            'completed_quizzes': completed_quizzes
        }
    context = {
        'teacher_courses': teacher_courses,
        'enrolled_students': enrolled_students,
        'quiz_students': quiz_students,
        'student_progress': student_progress
    }
    
    return render(request, 'courses/teacher_students.html', context)