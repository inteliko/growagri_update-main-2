from django.db import models
from accounts.models import Account
from farm.models import Farm

# Create your models here.

class Payment(models.Model):
    user = models.ForeignKey(Account, on_delete=models.CASCADE)
    payment_id = models.CharField(max_length=100)
    payment_method = models.CharField(max_length=100)
    amount_paid = models.CharField(max_length=100)
    status = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.payment_id
    
class Order(models.Model):
    STATUS = (
        ('New', 'New'),
        ('Accepted', 'Accepted'), 
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),

    )

    user = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True)
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, blank=True, null=True)
    order_number = models.CharField(max_length=20)
    payment_method = models.CharField(max_length=50, default='PayPal', blank=True)
    bank_name = models.CharField(max_length=50, blank=True)
    account_name = models.CharField(max_length=50, blank=True)
    account_number = models.CharField(max_length=50, blank=True)
    branch_name = models.CharField(max_length=50, blank=True)
    paypal_account_name = models.CharField(max_length=50, blank=True)
    paypal_email = models.CharField(max_length=50, blank=True)
    roi = models.FloatField(null=True)
    status = models.CharField(max_length=10, choices=STATUS, default='New')
    ip = models.CharField(blank=True, max_length=20)
    is_ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        if self.user:
            return self.user.first_name
        else:
            return f"Order {self.order_number} (No user)"


class OrderProduct(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, blank=True, null=True)

    user = models.ForeignKey(Account, on_delete=models.CASCADE)
    product = models.ForeignKey(Farm, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    product_price = models.FloatField()
    ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.product.farm_name


# Investment Tracking Models
class Investment(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='investments')
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='investments')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True, blank=True)
    order_product = models.ForeignKey(OrderProduct, on_delete=models.CASCADE, null=True, blank=True)
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    roi_percentage = models.FloatField(default=0)  # Expected ROI %
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    date_invested = models.DateTimeField(auto_now_add=True)
    expected_return_date = models.DateTimeField(null=True, blank=True)
    actual_return_date = models.DateTimeField(null=True, blank=True)
    
    # Returns tracking
    returns_earned = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_invested']
        indexes = [
            models.Index(fields=['user', '-date_invested']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.farm.farm_name}"
    
    @property
    def current_value(self):
        """Calculate current portfolio value"""
        return self.amount + self.returns_earned
    
    @property
    def actual_roi(self):
        """Calculate actual ROI percentage"""
        if self.amount == 0:
            return 0
        return (self.returns_earned / self.amount) * 100


class ReturnSchedule(models.Model):
    """Track scheduled returns for investments"""
    investment = models.ForeignKey(Investment, on_delete=models.CASCADE, related_name='return_schedule')
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    scheduled_date = models.DateField()
    paid_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('paid', 'Paid'),
            ('delayed', 'Delayed'),
            ('cancelled', 'Cancelled'),
        ],
        default='pending'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['scheduled_date']
    
    def __str__(self):
        return f"Return - {self.investment.farm.farm_name} - ৳{self.amount}"
    
    @property
    def is_overdue(self):
        from django.utils import timezone
        return self.status == 'pending' and self.scheduled_date < timezone.now().date()


class Transaction(models.Model):
    """Track all user transactions"""
    TRANSACTION_TYPES = [
        ('investment', 'Investment'),
        ('return', 'Return'),
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
    ]
    
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='transactions')
    investment = models.ForeignKey(Investment, on_delete=models.SET_NULL, null=True, blank=True)
    
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
        ],
        default='pending'
    )
    
    reference_id = models.CharField(max_length=100, unique=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.transaction_type.title()} - ৳{self.amount} - {self.user.email}"
