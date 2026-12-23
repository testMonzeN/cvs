from django.shortcuts import render, redirect
from .models import QuestionModel, CommentModel
from .forms import QuestionForm, CommentForm, CommentUpdateForm
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from cabinet.models import User
from cabinet.permissions import is_club_admin


# править и удалять может только автор или админ
def get_owned_or_403(model, request, pk):
    obj = get_object_or_404(model, pk=pk)
    if obj.author_id != request.user.pk and not is_club_admin(request.user):
        raise PermissionDenied
    return obj


# Create your views here.
class QuestionListView(View):
    def get(self, request):
        questions = QuestionModel.objects.all()
        
        questions_count = QuestionModel.objects.all().count()
        comments_count = CommentModel.objects.all().count()
        active_users = User.objects.all().count()
        return render(request, 'forum/question_list.html', 
                      {
                          'questions': questions, 
                          'questions_count': questions_count, 
                          'comments_count': comments_count, 
                          'active_users': active_users,
                          })

class QuestionDetailView(View):
    def get(self, request, pk):
        question = get_object_or_404(QuestionModel, pk=pk)
        
        comments = CommentModel.objects.filter(question=pk)
        return render(request, 'details/question-detail.html', {'question': question, 'comments': comments})

class QuestionCreateView(LoginRequiredMixin, View):
    def get(self, request):
        form = QuestionForm()
        return render(request, 'forum/question-create.html', {'form': form})
    
    def post(self, request):
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.author = request.user
            question.save()
            return redirect('question-detail', pk=question.pk)
        return render(request, 'forum/question-create.html', {'form': form})

class QuestionUpdateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        question = get_owned_or_403(QuestionModel, request, pk)
        form = QuestionForm(instance=question)
        return render(request, 'forum/question-update.html', {'form': form})
    
    def post(self, request, pk):
        question = get_owned_or_403(QuestionModel, request, pk)
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            return redirect('question-detail', pk=form.instance.pk)
        return render(request, 'forum/question-update.html', {'form': form})

class QuestionDeleteView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        question = get_owned_or_403(QuestionModel, request, pk)
        question.delete()
        return redirect('question-list')
        
        
class CommentCreateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        get_object_or_404(QuestionModel, pk=pk)
        form = CommentForm()
        return render(request, 'forum/comment-create.html', {'form': form, 'pk': pk})
    
    def post(self, request, pk):
        question = get_object_or_404(QuestionModel, pk=pk)
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.question = question
            comment.save()
            return redirect('question-detail', pk=pk)
        return render(request, 'forum/comment-create.html', {'form': form, 'pk': pk})

class CommentUpdateView(LoginRequiredMixin, View):
    def get(self, request, pk):
        comment = get_owned_or_403(CommentModel, request, pk)
        form = CommentUpdateForm(instance=comment)
        return render(request, 'forum/comment-update.html', {'form': form})
    
    def post(self, request, pk):
        comment = get_owned_or_403(CommentModel, request, pk)
        q = comment.get_question()
        form = CommentUpdateForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('question-detail', pk=q.pk)
        return render(request, 'forum/comment-update.html', {'form': form}) 

class CommentDeleteView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        comment = get_owned_or_403(CommentModel, request, pk)
        question_pk = comment.question_id
        comment.delete()
        if question_pk:
            return redirect('question-detail', pk=question_pk)
        return redirect('question-list')
