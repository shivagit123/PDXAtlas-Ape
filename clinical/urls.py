from django.urls import path
from . import views
#from .autocomplete import CategoryAutocomplete

urlpatterns = [
    path('add_patient/', views.addPatientSample, name='add_patient'),
    path('add_sample/', views.addTumorSample, name='add_sample'),
    path('add_pdx_sample/', views.addPdxSample, name='add_pdx_sample')
    ]

