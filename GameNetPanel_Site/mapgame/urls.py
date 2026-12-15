from django.urls import path
from . import views

app_name = "mapgame"
urlpatterns = [
    path("", views.home, name="home"),
    path("api/gamenets/", views.api_gamenets, name="api_gamenets"),
    path("sw.js", views.service_worker, name="service_worker"),
]
