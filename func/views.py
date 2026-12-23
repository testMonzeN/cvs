from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme
from cabinet.models import User
from cabinet.permissions import AdminRequiredMixin
from .models import CompetitionsModel, TrainingModel, SeminarModel, SinghtingInModel, CompetitionResult
from .froms import (
    CompetitionsCreateForm, CompetitionsEditForm, 
    TrainingCreateForm, TrainingEditForm, 
    SeminarCreateForm, SeminarEditForm, 
    SinghtingInCreateForm, SinghtingInEditForm, CompetitionResultForm
    )


# телепорт
class TeleportView(View):
    def get(self, request):
        return render(request, 'teleport/teleport.html')
# рейтинг
class TotalLadderCheck:
    @staticmethod
    def count_leader_ladder(competitions):
        ladder = User.objects.all().order_by('-mmr')[:20]

        count = 0
        for top_user in ladder:
            if competitions.participants.filter(id=top_user.id).exists():
                count += 1

        return count

class TopLadderView(View):
    def get(self, request):
        top_users = User.objects.all().order_by('-mmr')[:100]
        
        ranked_users = []
        for index, user in enumerate(top_users, start=1):
            ranked_users.append({
                'position': index,
                'user': user,
                'mmr': user.mmr,
                'hometown': user.hometown or 'Не указан',
            })
        
        return render(request, 'raiting/top_ladder.html', {
            'ranked_users': ranked_users,
            'total_users': User.objects.count()
        })

#1 соревнования
class CompetitionsView(View, TotalLadderCheck):
    @staticmethod
    def check_datetime():
        competitions = CompetitionsModel.objects.all()
        for com in competitions:
            com.save()

    def get(self, request):
        filter_type = request.GET.get('name') or request.GET.get('filter')
        
        if not filter_type or filter_type == 'all':
            competitions = CompetitionsModel.objects.all().order_by('-status', '-date')
        else:
            competitions = CompetitionsModel.objects.filter(type=filter_type).order_by('-status', '-date')

        self.check_datetime()
        for competition in competitions:
            if self.count_leader_ladder(competition) >= 5:
                competition.is_raiting = True
                competition.save()

        return render(request, 'func/competitions/competitions.html',
                      {
                          'competitions': competitions,
                          'user': request.user,
                          }
                      )

class CompetitionResultView(AdminRequiredMixin, View):
    def get(self, request, pk):
        competition = get_object_or_404(CompetitionsModel, pk=pk)
        
        participants = competition.participants.all()
        
        existing_results = CompetitionResult.objects.filter(competition=competition)

        form = CompetitionResultForm()
        
        return render(request, 'func/competitions/results-form.html', {
            'competition': competition,
            'participants': participants,
            'existing_results': existing_results,
            'form': form
        })

    def post(self, request, pk):
        competition = get_object_or_404(CompetitionsModel, pk=pk)
        form = CompetitionResultForm(request.POST)

        if form.is_valid():
            result = form.save(commit=False)
            result.competition = competition
            result.save()  
            
            return redirect('competitions-detail', pk=pk)
        else:
            participants = competition.participants.all()
            existing_results = CompetitionResult.objects.filter(competition=competition)
            
            return render(request, 'func/competitions/results-form.html', {
                'competition': competition,
                'participants': participants,
                'existing_results': existing_results,
                'form': form
            })

class CompetitionsDetailView(View, TotalLadderCheck):
    def get(self, request, pk):
        competition = get_object_or_404(CompetitionsModel, pk=pk)

        if self.count_leader_ladder(competition) >= 5:
            competition.is_raiting = True
            competition.save()
        return render(request, 'func/details/competitions-detail.html', 
                      {
                          'competition': competition,
                          })

class CompetitionsCreateView(AdminRequiredMixin, View):
    def get(self, request):
        create_form = CompetitionsCreateForm()
        return render(request, 'func/competitions/competitions-create.html', 
                      {
                          'create_form': create_form,
                          })
        
    def post(self, request):
        create_form = CompetitionsCreateForm(request.POST)
        if create_form.is_valid():
            create_form.save()
            return redirect('competitions')
        return render(request, 'func/competitions/competitions-create.html', 
                      {
                          'create_form': create_form,
                          })
        
        
class CompetitionsEditView(AdminRequiredMixin, View):
    def get(self, request, pk):
        edit_form = CompetitionsEditForm(instance=get_object_or_404(CompetitionsModel, pk=pk))
        return render(request, 'func/competitions/competitions-edit.html', 
                      {
                          'edit_form': edit_form,
                          })
        
    def post(self, request, pk):
        edit_form = CompetitionsEditForm(request.POST, request.FILES, instance=get_object_or_404(CompetitionsModel, pk=pk))
        if edit_form.is_valid():
            edit_form.save()
            return redirect('competitions')
        return render(request, 'func/competitions/competitions-edit.html', 
                      {
                          'edit_form': edit_form,
                          })

class CompetitionsSingUpView(LoginRequiredMixin, View):
    def get(self, request, pk):
        competition = get_object_or_404(CompetitionsModel, pk=pk)
        if competition.status:
            competition.participants.add(request.user)
        return redirect('competitions')

    def post(self, request, pk):
        return self.get(request, pk)
        
#2 тренировки
class TrainingView(View):
    def get(self, request):
        filter_type = request.GET.get('name') or request.GET.get('filter')
        
        if not filter_type or filter_type == 'all':
            training_list = TrainingModel.objects.all().order_by('-date')
        else:
            training_list = TrainingModel.objects.filter(type=filter_type).order_by('-date')
            
        return render(request, 'func/training/training.html', 
                      {
                          'training_list': training_list,
                          })

# тренировка
class TrainingDetailView(View):
    def get(self, request, pk):
        training = get_object_or_404(TrainingModel, pk=pk)
        return render(request, 'func/details/training-detail.html', 
                      {
                          'training': training,
                          })
    
    def post(self, request, pk):
        if not request.user.is_authenticated:
            return redirect('login')
        training = get_object_or_404(TrainingModel, pk=pk)
        if training.status:
            training.participants.add(request.user)
        return redirect('training_detail', pk=pk)
        
class TrainingCreateView(AdminRequiredMixin, View):
    def get(self, request):
        create_form = TrainingCreateForm()
        return render(request, 'func/training/training-create.html', 
                      {
                          'create_form': create_form,
                          })
        
    def post(self, request):
        create_form = TrainingCreateForm(request.POST)
        if create_form.is_valid():
            create_form.save()
            return redirect('training')
        return render(request, 'func/training/training-create.html', 
                      {
                          'create_form': create_form,
                          })
        
class TrainingEditView(AdminRequiredMixin, View):
    def get(self, request, pk):
        edit_form = TrainingEditForm(instance=get_object_or_404(TrainingModel, pk=pk))
        return render(request, 'func/training/training-edit.html', 
                      {
                          'edit_form': edit_form,
                          })
    def post(self, request, pk):
        edit_form = TrainingEditForm(request.POST, instance=get_object_or_404(TrainingModel, pk=pk))
        if edit_form.is_valid():
            edit_form.save()
            return redirect('training')
        return render(request, 'func/training/training-edit.html', 
                      {
                          'edit_form': edit_form,
                          })


#3 пристрелка оружия
class SinghtingInView(View):
    def get(self, request):
        sighting_in_list = SinghtingInModel.objects.all().order_by('-date')
        return render(request, 'func/sighting-in/sighting-in.html', 
                      {
                          'sighting_in_list': sighting_in_list,
                          })

class SinghtingInDetailView(View):
    def get(self, request, pk):
        singhting_in = get_object_or_404(SinghtingInModel, pk=pk)
        return render(request, 'func/details/singhting-in-detail.html', 
                      {
                          'singhting_in': singhting_in,
                          })

class SinghtingInCreateView(AdminRequiredMixin, View):
    def get(self, request):
        create_form = SinghtingInCreateForm()
        return render(request, 'func/sighting-in/sighting-in-create.html', 
                      {
                          'create_form': create_form,
                          })
    def post(self, request):
        create_form = SinghtingInCreateForm(request.POST)
        if create_form.is_valid():
            singhting_in = create_form.save(commit=False)
            singhting_in.user = request.user
            singhting_in.save()
            return redirect('singhting-in')
        return render(request, 'func/sighting-in/sighting-in-create.html', 
                      {
                          'create_form': create_form,
                          })
class SinghtingInEditView(AdminRequiredMixin, View):
    def get(self, request, pk):
        edit_form = SinghtingInEditForm(instance=get_object_or_404(SinghtingInModel, pk=pk))
        return render(request, 'func/sighting-in/sighting-in-edit.html', 
                      {
                          'edit_form': edit_form,
                          })
    def post(self, request, pk):
        edit_form = SinghtingInEditForm(request.POST, instance=get_object_or_404(SinghtingInModel, pk=pk))
        if edit_form.is_valid():
            edit_form.save()
            return redirect('singhting-in')
        return render(request, 'func/sighting-in/sighting-in-edit.html', 
                      {
                          'edit_form': edit_form,
                          })

#4 семинар
class SeminarView(View):
    def get(self, request):
        seminar_list = SeminarModel.objects.all().order_by('-date')
        return render(request, 'func/seminar/seminar.html', 
                      {
                          'seminar_list': seminar_list,
                          })
    
class SeminarDetailView(View):
    def get(self, request, pk):
        seminar = get_object_or_404(SeminarModel, pk=pk)
        return render(request, 'func/details/seminar-detail.html', 
                      {
                          'seminar': seminar,
                          })


# запись на семинар
class SeminarSingUpView(LoginRequiredMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        seminar = get_object_or_404(SeminarModel, pk=pk)
        if not seminar.status:
            messages.error(request, 'Регистрация на этот семинар закрыта')
        elif seminar.participants.filter(pk=request.user.pk).exists():
            messages.info(request, 'Вы уже записаны на этот семинар')
        else:
            seminar.participants.add(request.user)
            messages.success(request, 'Вы записаны на семинар')

        next_url = request.POST.get('next')
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('seminar_detail', pk=pk)


class SeminarCreateView(AdminRequiredMixin, View):
    def get(self, request):
        create_form = SeminarCreateForm()
        return render(request, 'func/seminar/seminar-create.html', 
                      {
            'create_form': create_form,
                          })
    def post(self, request):
        create_form = SeminarCreateForm(request.POST)
        if create_form.is_valid():
            create_form.save()
            return redirect('seminar')
        return render(request, 'func/seminar/seminar-create.html', 
                      {
                          'create_form': create_form,
                          })


class SeminarEditView(AdminRequiredMixin, View):
    def get(self, request, pk):
        edit_form = SeminarEditForm(instance=get_object_or_404(SeminarModel, pk=pk))
        return render(request, 'func/seminar/seminar-edit.html', 
                      {
                          'edit_form': edit_form,
                          })
    def post(self, request, pk):
        edit_form = SeminarEditForm(request.POST, instance=get_object_or_404(SeminarModel, pk=pk))
        if edit_form.is_valid():
            edit_form.save()
            return redirect('seminar')
        return render(request, 'func/seminar/seminar-edit.html', 
                      {
                          'edit_form': edit_form,
                          })
