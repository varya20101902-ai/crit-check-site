from django.urls import path

from . import views

app_name = 'trainer'

urlpatterns = [
    path('', views.code_login, name='code_login'),
    path('home/', views.home, name='home'),
    path('instructions/', views.instructions, name='instructions'),
    path('logout/', views.logout_code, name='logout'),
    path('activity/<str:stage>/', views.activity, name='activity'),
]
