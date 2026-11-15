"""
URL configuration for HospitalSystem project.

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

from patient import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('index/', views.index, name='index'), #this allows the patient app to have its own home page at the URL /index/
    path('login/', views.login, name='login'), #this allows the patient app to have its own login page at the URL /login/
    path('dashboard/', views.dashboard, name='dashboard'), #this allows the patient app to have its own dashboard page at the URL /dashboard/
    path('bookappointment/', views.bookappointment, name='bookappointment'), #this allows the patient app to have its own book appointment page at the URL /bookappointment/
    path('profile/', views.profile, name='profile'), #this allows the patient app to have its own profile page at the URL /profile/

]