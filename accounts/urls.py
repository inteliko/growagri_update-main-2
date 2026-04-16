from django.urls import path
from . import views
from .dashboard_views import (
    my_investments, portfolio_view,
    analytics_view, transaction_history, wallet_view
)

urlpatterns = [
    
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Additional dashboard routes
    path('my-investments/', my_investments, name='my_investments'),
    path('portfolio/', portfolio_view, name='portfolio'),
    path('analytics/', analytics_view, name='analytics'),
    path('transactions/', transaction_history, name='transactions'),
    path('wallet/', wallet_view, name='wallet'),
    
    path('activate/<uidb64>/<token>', views.activate, name='activate'),
    
    path('edit_profile/', views.edit_profile, name='edit_profile'),

    path('forgotPassword/', views.forgotPassword, name='forgotPassword'),

    path('resetPassword_validate/<uidb64>/<token>', views.resetPassword_validate, name='resetPassword_validate'),

    path('my_funds/', views.my_funds, name='my_funds')

]
