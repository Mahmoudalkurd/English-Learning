from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Course, UserProfile, Video, Quiz, Question

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES, required=True, widget=forms.Select(attrs={'class': 'form-control'}))
    level = forms.ChoiceField(choices=[('', 'Select Level')] + UserProfile.LEVEL_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    preferred_category = forms.ChoiceField(choices=[('', 'Select Category')] + UserProfile.CATEGORY_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2", "role", "level", "preferred_category")
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data["role"],
                level=self.cleaned_data.get("level"),
                preferred_category=self.cleaned_data.get("preferred_category")
            )
        return user

class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

class VideoForm(forms.ModelForm):
    class Meta:
        model = Video
        fields = ['title', 'description', 'video_type', 'file', 'youtube_url', 'category', 'level']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'video_type': forms.Select(attrs={'class': 'form-control', 'id': 'id_video_type'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': 'video/*', 'id': 'id_file'}),
            'youtube_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://www.youtube.com/watch?v=...', 'id': 'id_youtube_url'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'level': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        video_type = cleaned_data.get('video_type')
        file = cleaned_data.get('file')
        youtube_url = cleaned_data.get('youtube_url')
        
        if video_type == 'file' and not file:
            raise forms.ValidationError("Please upload a video file when selecting 'Upload Video File' option.")
        
        if video_type == 'youtube' and not youtube_url:
            raise forms.ValidationError("Please provide a YouTube URL when selecting 'YouTube Link' option.")
        
        if video_type == 'youtube' and youtube_url:
            # Basic YouTube URL validation
            import re
            youtube_patterns = [
                r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
            ]
            valid_url = False
            for pattern in youtube_patterns:
                if re.search(pattern, youtube_url):
                    valid_url = True
                    break
            
            if not valid_url:
                raise forms.ValidationError("Please provide a valid YouTube URL.")
        
        return cleaned_data

class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'quiz_type', 'category', 'level']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'quiz_type': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'level': forms.Select(attrs={'class': 'form-control'}),
        }

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_text', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer']
        widgets = {
            'question_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'option_a': forms.TextInput(attrs={'class': 'form-control'}),
            'option_b': forms.TextInput(attrs={'class': 'form-control'}),
            'option_c': forms.TextInput(attrs={'class': 'form-control'}),
            'option_d': forms.TextInput(attrs={'class': 'form-control'}),
            'correct_answer': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        quiz_type = kwargs.pop('quiz_type', None)
        super().__init__(*args, **kwargs)
        
        if quiz_type == 'fillblank':
            # Hide MCQ options for fill-in-the-blank questions
            self.fields['option_a'].widget = forms.HiddenInput()
            self.fields['option_b'].widget = forms.HiddenInput()
            self.fields['option_c'].widget = forms.HiddenInput()
            self.fields['option_d'].widget = forms.HiddenInput()

class StudentPreferenceForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['level', 'preferred_category']
        widgets = {
            'level': forms.Select(attrs={'class': 'form-control'}),
            'preferred_category': forms.Select(attrs={'class': 'form-control'}),
        }