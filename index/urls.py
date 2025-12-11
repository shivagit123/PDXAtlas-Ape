from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('source/', views.source, name='source'),
    path('land/', views.land, name='land'),
    path('statistics/', views.statistics, name='statistics'),
]