"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.views.generic import RedirectView

from tasks import views as task_views

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='task-list', permanent=False)),
    path('admin/', admin.site.urls),
    path('tasks/', task_views.task_list, name='task-list'),
    path('api/tasks/', task_views.task_api, name='task-api-list'),
    path('api/tasks/<int:task_id>/', task_views.task_api, name='task-api-detail'),
    path('register/', task_views.register, name='register'),
    path('activate/<str:activation_key>/', task_views.activate, name='activate'),
    path('login/', auth_views.LoginView.as_view(template_name='tasks/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]
