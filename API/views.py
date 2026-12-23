from rest_framework import serializers
from cabinet.models import User
from cabinet.permissions import is_club_admin
from forum.models import QuestionModel, CommentModel
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
import pyotp


# Create your views here.
class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionModel
        fields = ['id', 'type', 'title', 'text', 'created_at', 'updated_at', 'author']

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'role_user', 'registration_date', 'last_login_date', 'mfa_enabled']

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommentModel
        fields = ['id', 'question', 'text', 'created_at', 'updated_at', 'author']


def authenticate_with_2fa(request):
    """Возвращает (user, error_response)."""
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return None, Response({'message': 'Username and password are required', 'status': False}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return None, Response({'message': 'Invalid username or password', 'status': False}, status=status.HTTP_401_UNAUTHORIZED)

    if user.mfa_enabled and user.otp_secret:
        code = request.data.get('code')
        if not code:
            return None, Response({'message': 'Code is required', 'status': False}, status=status.HTTP_400_BAD_REQUEST)
        if not pyotp.TOTP(user.otp_secret).verify(code):
            return None, Response({'message': 'Invalid code', 'status': False}, status=status.HTTP_400_BAD_REQUEST)

    return user, None


class UserViewSet(viewsets.ViewSet):
    def list(self, request):
        metod = request.data.get('method') or request.query_params.get('method')
        
        if metod:
            if metod == 'hello world':
                return Response({'message': 'Hello World'}, status=status.HTTP_200_OK)
            
            elif metod == 'help':
                return Response({'message': 'Available methods: hello world (*^▽^*)'}, status=status.HTTP_200_OK)
            
            elif metod == 'get-users':
                if not is_club_admin(request.user):
                    return Response({'message': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
                users = User.objects.all()
                return Response({'users': UserSerializer(users, many=True).data}, status=status.HTTP_200_OK)
            
            elif metod in ('get-user-info', 'login'):
                user, error = authenticate_with_2fa(request)
                if error:
                    return error
                return Response({'user': UserSerializer(user).data, 'message': 'Login successful', 'status': True}, status=status.HTTP_200_OK)
            
            else:
                return Response({'message': 'Method not found or wrong method, try metod: help'}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({'message': 'Method not found or wrong method'}, status=status.HTTP_404_NOT_FOUND)
        
    def create(self, request):
        metod = request.data.get('method')
        
        if metod in ('create-question', 'create-comment') and not request.user.is_authenticated:
            return Response({'message': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        if metod:
            if metod == 'create-question':
                title = request.data.get('title')
                text = request.data.get('text')
                type = request.data.get('type')
                
                if not title or not text or not type:
                    return Response({'message': 'Title, text and type are required'}, status=status.HTTP_400_BAD_REQUEST)
                
                question = QuestionModel.objects.create(title=title, text=text, type=type, author=request.user)
                return Response({'question': QuestionSerializer(question).data, 'message': 'Question created', 'status': True}, status=status.HTTP_200_OK)
            
            elif metod == 'create-comment':
                question_id = request.data.get('question')
                text = request.data.get('text')
                
                if not question_id or not text:
                    return Response({'message': 'Question and text are required'}, status=status.HTTP_400_BAD_REQUEST)
                
                question = QuestionModel.objects.filter(pk=question_id).first()
                if question is None:
                    return Response({'message': 'Question not found'}, status=status.HTTP_404_NOT_FOUND)
                
                comment = CommentModel.objects.create(question=question, text=text, author=request.user)
                return Response({'comment': CommentSerializer(comment).data, 'message': 'Comment created', 'status': True}, status=status.HTTP_200_OK)
            
            elif metod == 'register':
                username = request.data.get('username')
                password = request.data.get('password')
                password2 = request.data.get('password2')
                email = request.data.get('email')
                
                if not username or not password or not email:
                    return Response({'message': 'Username, password and email are required'}, status=status.HTTP_400_BAD_REQUEST)
                
                if password != password2:
                    return Response({'message': 'Passwords do not match'}, status=status.HTTP_400_BAD_REQUEST)
                
                if User.objects.filter(username=username).exists():
                    return Response({'message': 'Username already taken'}, status=status.HTTP_400_BAD_REQUEST)
                
                try:
                    validate_password(password, User(username=username, email=email))
                except ValidationError as e:
                    return Response({'message': e.messages}, status=status.HTTP_400_BAD_REQUEST)
                
                user = User.objects.create_user(username=username, password=password, email=email, role_user='user')
                return Response({'user': UserSerializer(user).data, 'message': 'Register successful', 'status': True}, status=status.HTTP_200_OK)
            else:
                return Response({'message': 'Method not found or wrong method, try metod: help'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'message': 'Method not found or wrong method'}, status=status.HTTP_404_NOT_FOUND)
