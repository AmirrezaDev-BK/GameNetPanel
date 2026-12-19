from django.urls import path
from . import views

app_name = "mapgame"
urlpatterns = [
    path("", views.home, name="home"),
    path("api/gamenets/", views.api_gamenets, name="api_gamenets"),
    path("sw.js", views.service_worker, name="service_worker"),
    # پنل اختصاصی مالکین
    path("dashboard/", views.dashboard, name="dashboard"),
    path("gamenets/add/", views.gamenet_create, name="gamenet_create"),
    path("gamenets/<int:pk>/edit/", views.gamenet_update, name="gamenet_update"),
    path("gamenets/<int:pk>/delete/", views.gamenet_delete, name="gamenet_delete"),
    path("gamenets/<int:pk>/media/", views.media_list, name="media"),
    path("gamenets/<int:pk>/media/<int:media_pk>/delete/", views.media_delete, name="media_delete"),
]
