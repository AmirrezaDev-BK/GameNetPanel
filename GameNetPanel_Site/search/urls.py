# urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('',          views.Search,     name='search'),
    path('panel/',    views.panelSearch, name='panel'),
    path('panel/save/', views.panelSave, name='panel_save'),
]