from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Avg, F, Q, Count
from django.utils import timezone
from datetime import timedelta
import json

from accounts.models import Account, UserProfile, InvestmentAnalytics
from funds.models import Order, OrderProduct, Investment, Transaction, ReturnSchedule
from farm.models import Farm


@login_required(login_url='auth_login')
def my_investments(request):
    """View all user investments"""
    user = request.user
    investments = Investment.objects.filter(user=user)
    
    # Filtering
    status_filter = request.GET.get('status')
    if status_filter:
        investments = investments.filter(status=status_filter)
    
    # Sorting
    sort_by = request.GET.get('sort', '-date_invested')
    investments = investments.order_by(sort_by)
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(investments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
    }
    
    return render(request, 'dashboard/my_investments_modern.html', context)


@login_required(login_url='auth_login')
def portfolio_view(request):
    """Portfolio management and overview"""
    user = request.user
    investments = Investment.objects.filter(user=user)
    
    # Portfolio statistics (using Python since current_value is a property)
    total_invested = sum(float(inv.amount) for inv in investments) if investments.exists() else 0
    total_returns = sum(float(inv.returns_earned) for inv in investments) if investments.exists() else 0
    total_value = total_invested + total_returns
    total_gain = total_returns
    
    # Top performers
    top_performers = sorted(
        investments, 
        key=lambda x: x.actual_roi, 
        reverse=True
    )[:5]
    
    # Asset allocation by crop type
    allocation = investments.values('farm__crop_type').annotate(
        total=Sum('amount'), 
        count=Count('id')
    ).order_by('-total')
    
    context = {
        'investments': investments,
        'total_value': total_value,
        'total_invested': total_invested,
        'total_gain': total_gain,
        'top_performers': top_performers,
        'allocation': allocation,
    }
    
    return render(request, 'dashboard/portfolio_modern.html', context)


@login_required(login_url='auth_login')
def analytics_view(request):
    """Analytics and insights"""
    user = request.user
    investments = Investment.objects.filter(user=user)
    
    # Analytics data
    analytics, _ = InvestmentAnalytics.objects.get_or_create(user=user)
    
    # Performance over time (last 12 months)
    monthly_performance = []
    for i in range(12, 0, -1):
        date = timezone.now() - timedelta(days=30*i)
        month_start = date.replace(day=1)
        month_end = (date.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        month_investments = investments.filter(
            date_invested__range=[month_start, month_end]
        )
        
        # Calculate month value using Python
        month_value = sum(float(inv.current_value) for inv in month_investments) if month_investments.exists() else 0
        
        monthly_performance.append({
            'month': date.strftime('%B'),
            'value': month_value
        })
    
    # Risk metrics
    high_roi_investments = investments.filter(roi_percentage__gte=20).count()
    medium_roi_investments = investments.filter(roi_percentage__gte=10, roi_percentage__lt=20).count()
    low_roi_investments = investments.filter(roi_percentage__lt=10).count()
    
    # Update analytics
    analytics.total_invested = sum(float(inv.amount) for inv in investments) if investments.exists() else 0
    analytics.total_returns = sum(float(inv.returns_earned) for inv in investments) if investments.exists() else 0
    analytics.total_portfolio_value = analytics.total_invested + analytics.total_returns
    analytics.active_investments = investments.filter(status='active').count()
    analytics.total_investments = investments.count()
    analytics.completed_investments = investments.filter(status='completed').count()
    
    roi_values = [inv.roi_percentage for inv in investments if inv.amount > 0]
    if roi_values:
        analytics.average_roi = sum(roi_values) / len(roi_values)
        analytics.highest_roi = max(roi_values)
        analytics.lowest_roi = min(roi_values)
    
    analytics.save()
    
    context = {
        'analytics': analytics,
        'monthly_performance': monthly_performance,
        'high_roi': high_roi_investments,
        'medium_roi': medium_roi_investments,
        'low_roi': low_roi_investments,
    }
    
    return render(request, 'dashboard/analytics_modern.html', context)


@login_required(login_url='auth_login')
def transaction_history(request):
    """View transaction history"""
    user = request.user
    transactions = Transaction.objects.filter(user=user)
    
    # Filtering
    transaction_type = request.GET.get('type')
    if transaction_type:
        transactions = transactions.filter(transaction_type=transaction_type)
    
    # Date range filtering
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if start_date and end_date:
        transactions = transactions.filter(
            created_at__range=[start_date, end_date]
        )
    
    transactions = transactions.order_by('-created_at')
    
    # Pagination
    from django.core.paginator import Paginator
    paginator = Paginator(transactions, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'transaction_type': transaction_type,
    }
    
    return render(request, 'dashboard/transaction_history.html', context)


@login_required(login_url='auth_login')
def wallet_view(request):
    """Wallet and balance management"""
    user = request.user
    
    # Get investments
    investments = Investment.objects.filter(user=user)
    
    # Calculate wallet balance using Python (investments, returns_earned are properties)
    total_returns = sum(float(inv.returns_earned) for inv in investments) if investments.exists() else 0
    total_invested = sum(float(inv.amount) for inv in investments) if investments.exists() else 0
    available_balance = total_returns  # Simplified - returns are available
    
    # Pending returns
    pending_returns = ReturnSchedule.objects.filter(
        investment__user=user,
        status='pending'
    ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Recent transactions
    recent_transactions = Transaction.objects.filter(user=user)[:10]
    
    context = {
        'available_balance': available_balance,
        'pending_returns': pending_returns,
        'total_invested': total_invested,
        'total_returns': total_returns,
        'recent_transactions': recent_transactions,
    }
    
    return render(request, 'dashboard/wallet.html', context)
