from django import forms 
from .models import Order

class OrderForm(forms.ModelForm):
    PAYMENT_CHOICES = [
        ('PayPal', 'PayPal'),
        ('Stripe', 'Stripe'),
        ('Bank Transfer', 'Bank Transfer'),
    ]

    payment_method = forms.ChoiceField(
        choices=PAYMENT_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'payment-method-option'}),
        initial='PayPal'
    )
    bank_name = forms.CharField(required=False)
    account_name = forms.CharField(required=False)
    account_number = forms.CharField(required=False)
    branch_name = forms.CharField(required=False)
    paypal_account_name = forms.CharField(required=False)
    paypal_email = forms.EmailField(required=False)

    class Meta: 
        model = Order
        fields = ['payment_method', 'bank_name', 'account_name', 'account_number', 'branch_name', 'paypal_account_name', 'paypal_email']
