from django.urls import path
from . import views

urlpatterns = [
    path('place_order/', views.place_order, name='place_order'),
    path('payments/', views.payments, name='payments'),
    path('create-stripe-session/', views.create_stripe_session, name='create_stripe_session'),
    path('stripe-success/', views.stripe_success, name='stripe_success'),
]
