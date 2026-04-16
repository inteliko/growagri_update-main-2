#!/usr/bin/env python3
"""
Script to add sample investment data for testing
Run with: python manage.py shell < add_sample_data.py
"""

from accounts.models import Account, UserProfile, InvestmentAnalytics
from funds.models import Investment, ReturnSchedule, Transaction
from farm.models import Farm
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

# Get or create test user
try:
    user = Account.objects.get(email='1001046@daffodil.ac')
except Account.DoesNotExist:
    print("User not found. Please login first.")
    exit()

# Get InvestmentAnalytics
analytics, created = InvestmentAnalytics.objects.get_or_create(user=user)

# Get some farms
farms = Farm.objects.filter(is_available=True)[:3]

if not farms:
    print("No farms available. Add farms first.")
    exit()

# Create sample investments
print(f"Creating sample investments for {user.email}...")

for i, farm in enumerate(farms):
    investment = Investment.objects.create(
        user=user,
        farm=farm,
        amount=Decimal('10000.00') + (i * 5000),
        roi_percentage=12.5 + (i * 2),
        status='active',
        returns_earned=Decimal('1250.00') + (i * 500),
        expected_return_date=timezone.now() + timedelta(days=180),
    )
    print(f"✓ Created investment: {farm.farm_name} - ৳{investment.amount}")
    
    # Create return schedule
    for month in range(1, 7):
        ReturnSchedule.objects.create(
            investment=investment,
            amount=Decimal('210.00') + (i * 85),
            scheduled_date=timezone.now().date() + timedelta(days=30*month),
            status='pending'
        )

# Create sample transactions
print(f"\nCreating sample transactions...")

for inv in Investment.objects.filter(user=user):
    Transaction.objects.create(
        user=user,
        investment=inv,
        transaction_type='investment',
        amount=inv.amount,
        description=f"Invested in {inv.farm.farm_name}",
        status='completed',
        reference_id=f"INV-{inv.id}-2026",
    )
    
    if inv.returns_earned > 0:
        Transaction.objects.create(
            user=user,
            investment=inv,
            transaction_type='return',
            amount=inv.returns_earned,
            description=f"Returns from {inv.farm.farm_name}",
            status='completed',
            reference_id=f"RET-{inv.id}-2026",
        )

print(f"\n✓ Sample data created successfully!")
print(f"✓ Total investments: {Investment.objects.filter(user=user).count()}")
print(f"✓ Total transactions: {Transaction.objects.filter(user=user).count()}")
