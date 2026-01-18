from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.start_simulation, name='start'),
    path('pause/', views.pause_simulation, name='pause'),
    path('reset/', views.reset_simulation, name='reset'),
    path('status/', views.simulation_status, name='status'),
]
