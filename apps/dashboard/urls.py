from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('query/', views.query, name='query'),
    path('item/<int:pk>/', views.item_detail, name='item_detail'),
    path('item/<int:pk>/lock/', views.item_toggle_lock, name='item_toggle_lock'),
    path('clusters/', views.clusters, name='clusters'),
]
