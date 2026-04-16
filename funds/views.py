from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.urls import reverse
from django.contrib.auth.decorators import login_required
import requests
from carts.models import CartItem
from .forms import OrderForm
from .models import Order, Payment, OrderProduct 
from farm.models import Farm
import datetime
import json
from django.core.mail import EmailMessage
from django.template.loader import render_to_string

# Create your views here.


@login_required
def payments(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method.'}, status=405)

    body = json.loads(request.body)
    order = Order.objects.get(user=request.user, is_ordered=False, order_number=body['orderID'])

    payment = Payment(
        user=request.user,
        payment_id=body['transID'],
        payment_method=body['payment_method'],
        amount_paid=body.get('amount', ''),
        status=body['status'],
    )
    payment.save()

    order.payment = payment
    order.is_ordered = True
    order.save()

    cart_items = CartItem.objects.filter(user=request.user)

    for item in cart_items:
        orderproduct = OrderProduct()
        orderproduct.order = order
        orderproduct.payment = payment
        orderproduct.user = request.user
        orderproduct.product = item.product
        orderproduct.quantity = item.quantity
        orderproduct.product_price = item.product.price
        orderproduct.ordered = True
        orderproduct.save()

        product = Farm.objects.get(id=item.product_id)
        product.stock -= item.quantity
        product.save()

    CartItem.objects.filter(user=request.user).delete()

    mail_subject = 'Thank you for your funding'
    message = render_to_string('funds/fund_recived_email.html', {
        'user': request.user,
        'order': order,
    })

    to_email = request.user.email
    send_email = EmailMessage(mail_subject, message, to=[to_email])
    send_email.send()

    return JsonResponse({'status': 'success'})


@login_required
def create_stripe_session(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method.'}, status=405)

    if not settings.STRIPE_SECRET_KEY:
        return JsonResponse({'error': 'Stripe configuration is missing.'}, status=500)

    body = json.loads(request.body)
    order_number = body.get('orderNumber')
    order = Order.objects.get(user=request.user, is_ordered=False, order_number=order_number)
    cart_items = CartItem.objects.filter(user=request.user)

    if not cart_items.exists():
        return JsonResponse({'error': 'Your cart is empty.'}, status=400)

    payload = {
        'success_url': request.build_absolute_uri(reverse('stripe_success')) + '?session_id={CHECKOUT_SESSION_ID}',
        'cancel_url': request.build_absolute_uri(reverse('payments')),
        'mode': 'payment',
        'payment_method_types[]': 'card',
        'client_reference_id': order.order_number,
    }

    for index, item in enumerate(cart_items):
        payload[f'line_items[{index}][price_data][currency]'] = 'usd'
        payload[f'line_items[{index}][price_data][product_data][name]'] = item.product.farm_name
        payload[f'line_items[{index}][price_data][unit_amount]'] = str(int(item.product.price * 100))
        payload[f'line_items[{index}][quantity]'] = str(item.quantity)

    response = requests.post(
        'https://api.stripe.com/v1/checkout/sessions',
        auth=(settings.STRIPE_SECRET_KEY, ''),
        data=payload,
    )

    if response.status_code != 200:
        return JsonResponse({'error': 'Stripe session creation failed.', 'details': response.text}, status=500)

    session_data = response.json()
    return JsonResponse({'id': session_data.get('id'), 'url': session_data.get('url')})


@login_required
def stripe_success(request):
    session_id = request.GET.get('session_id')
    if not session_id:
        return redirect('checkout')

    if not settings.STRIPE_SECRET_KEY:
        return JsonResponse({'error': 'Stripe configuration is missing.'}, status=500)

    response = requests.get(
        f'https://api.stripe.com/v1/checkout/sessions/{session_id}',
        auth=(settings.STRIPE_SECRET_KEY, ''),
    )

    if response.status_code != 200:
        return JsonResponse({'error': 'Unable to verify Stripe payment.'}, status=500)

    session_data = response.json()
    if session_data.get('payment_status') != 'paid':
        return JsonResponse({'error': 'Stripe payment is not completed.'}, status=400)

    order = Order.objects.get(order_number=session_data.get('client_reference_id'), user=request.user)

    if not order.is_ordered:
        payment = Payment(
            user=request.user,
            payment_id=session_id,
            payment_method='Stripe',
            amount_paid=str(session_data.get('amount_total', 0) / 100),
            status='paid',
        )
        payment.save()

        order.payment = payment
        order.is_ordered = True
        order.save()

        cart_items = CartItem.objects.filter(user=request.user)
        for item in cart_items:
            orderproduct = OrderProduct()
            orderproduct.order = order
            orderproduct.payment = payment
            orderproduct.user = request.user
            orderproduct.product = item.product
            orderproduct.quantity = item.quantity
            orderproduct.product_price = item.product.price
            orderproduct.ordered = True
            orderproduct.save()

            product = Farm.objects.get(id=item.product_id)
            product.stock -= item.quantity
            product.save()

        CartItem.objects.filter(user=request.user).delete()

        mail_subject = 'Thank you for your funding'
        message = render_to_string('funds/fund_recived_email.html', {
            'user': request.user,
            'order': order,
        })
        to_email = request.user.email
        send_email = EmailMessage(mail_subject, message, to=[to_email])
        send_email.send()

    return render(request, 'funds/stripe_success.html', {'order': order})

def place_order(request, total=0, quantity=0, ):
    current_user = request.user

    #if the fund count is less than or equal to 0, then redirect back to project page

    cart_items = CartItem.objects.filter(user=current_user)
    cart_count = cart_items.count()
    if cart_count <=0:
        return redirect('farm')
    
    

    for cart_item in cart_items:
        total += (cart_item.product.price * cart_item.quantity)
        quantity += cart_item.quantity


    
    if request.method == 'POST':
        form =  OrderForm(request.POST)
        if form.is_valid():
            #store all the required information inside fund table 
            data = Order()
            data.user = current_user
            data.payment_method = form.cleaned_data['payment_method']
            data.bank_name = form.cleaned_data['bank_name']
            data.account_name = form.cleaned_data['account_name']
            data.account_number = form.cleaned_data['account_number']
            data.branch_name = form.cleaned_data['branch_name']
            data.paypal_account_name = form.cleaned_data['paypal_account_name']
            data.paypal_email = form.cleaned_data['paypal_email']
            data.ip = request.META.get('REMOTE_ADDR')
            data.save()

            #generate order number

            yr = int(datetime.date.today().strftime('%Y'))
            dt = int(datetime.date.today().strftime('%d'))
            mt = int(datetime.date.today().strftime('%m'))
            d = datetime.date(yr, mt, dt)
            current_date = d.strftime("%Y%m%d") #20240205
            order_number = current_date + str(data.id)
            data.order_number = order_number
            data.save()

            order = Order.objects.get(user=current_user, is_ordered = False, order_number=order_number)
            context = {
                'order': order,
                'cart_items': cart_items,
                'total': total,
                'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
            }
            return render(request, 'funds/payments.html', context)
        
        else:
            return redirect('checkout')










