from django.shortcuts import render
from django.views import View
from cabinet.models import User
from func.models import CompetitionsModel, SeminarModel, TrainingModel


# Create your views here.
# о клубе
class AboutView(View):
    def get(self, request):
        return render(request, 'about/about.html', {
            'users': User.objects.count(),
            'competition_count': CompetitionsModel.objects.count(),
            'seminar_count': SeminarModel.objects.count(),
            'training_count': TrainingModel.objects.count(),
            'disciplines': [
                choice for choice, _ in CompetitionsModel.TYPE_CHOICES if choice != '---'
            ],
        })
