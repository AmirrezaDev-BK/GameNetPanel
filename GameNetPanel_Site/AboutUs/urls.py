from django.urls import path

from . import views

app_name = 'AboutUs'
urlpatterns = [path('AUpage', views.AboutUs_page, name='AboutUs_page'),]
