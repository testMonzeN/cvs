from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import CustomUserRegisterForm, CustomLoginForm, CustomUserChangeForm, OtpCodeUserChangeForm
from .models import User
from django.contrib import messages

import pyotp
import qrcode
import io
import base64

# личный кабинет
class CabinetView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, 'account/index.html')

# личный кабинет другого пользователя
class CabinetUtherUserView(View):
    def get(self, request, username):
        user = get_object_or_404(User, username=username)
        return render(request, 'account/index.html', {'user': user})
    
# Регистрация пользователя
class RegisterView(View):
    def get(self, request):
        form = CustomUserRegisterForm()
        return render(request, 'registration/registration.html', {'form': form})
    
    def post(self, request):
        form = CustomUserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('main')
        return render(request, 'registration/registration.html', {'form': form})


# Вход пользователя
class LoginView(View):
    def get(self, request):
        form = CustomLoginForm()
        return render(request, 'login/login.html', {'form': form})
    
    def post(self, request):
        if 'code' in request.POST:
            form2 = OtpCodeUserChangeForm(request.POST)
            user_id = request.session.get('pending_2fa_user_id')
            if not user_id:
                return redirect('login')
            user = User.objects.filter(pk=user_id, is_active=True).first()
            if user is None:
                request.session.pop('pending_2fa_user_id', None)
                return redirect('login')
            if form2.is_valid():
                code = form2.cleaned_data.get('code')
                totp = pyotp.TOTP(user.otp_secret)
                if totp.verify(code):
                    request.session.pop('pending_2fa_user_id', None)
                    login(request, user, backend='allauth.account.auth_backends.AuthenticationBackend')
                    return redirect('main')
                else:
                    form2.add_error('code', 'Неверный код')
            return render(request, '2-fa/accept.html', {'form': form2})

        # Обычный вход 
        form = CustomLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.mfa_enabled and user.otp_secret:
                    request.session['pending_2fa_user_id'] = user.pk
                    form2 = OtpCodeUserChangeForm()
                    return render(request, '2-fa/accept.html', {'form': form2})
                login(request, user)
                return redirect('main')
            form.add_error(None, "Неверное имя пользователя или пароль")
        
        return render(request, 'login/login.html', {'form': form})



class LogoutAccountView(View):
    def get(self, request):
        logout(request)
        return redirect('main')
    
    def post(self, request):
        return self.get(request)
    
# Изменение пароля пользователя (если не зарегистрирован, то нельзя)
class UserChangeView(LoginRequiredMixin, View):
    def get(self, request):
        form = CustomUserChangeForm(user=request.user)
        return render(request, 'account/change.html', {'form': form})
    
    def post(self, request):
        form = CustomUserChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Пароль успешно изменен')
        return render(request, 'account/change.html', {'form': form})

class Authentication(LoginRequiredMixin, View):
    def get(self, request):
        user = request.user

        if not user.otp_secret:
            user.otp_secret = pyotp.random_base32()
            user.save()

        opt_url = pyotp.totp.TOTP(user.otp_secret).provisioning_uri(
            name = user.username,
            issuer_name='ЦВС'
        )

        qr = qrcode.make(opt_url)
        buffer = io.BytesIO()
        qr.save(buffer, format='PNG')

        buffer.seek(0)
        qr_code = base64.b64encode(buffer.getvalue()).decode('utf-8')

        qr_code_data_url = f'data:image/png;base64,{qr_code}'

        return render(request, '2-fa/auth.html', {
            'qr_code': qr_code_data_url,
            'user': user
        })

    def post(self, request):
        user = request.user
        otp_code = request.POST.get('otp_code')
        
        if not otp_code:
            messages.error(request, 'Пожалуйста, введите код')
            return redirect('authentication')

        if not user.otp_secret:
            return redirect('authentication')
            
        totp = pyotp.TOTP(user.otp_secret)
        
        if totp.verify(otp_code):
            user.mfa_enabled = True
            user.save()
            messages.success(request, 'Двухфакторная аутентификация успешно настроена!')
            return redirect('cabinet')
        else:
            messages.error(request, 'Неверный код. Пожалуйста, попробуйте снова.')
            return redirect('authentication')
