from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from .models import Farm
from projects.models import CropType
from carts.views import _cart_id, CartItem

# Create your views here.

def farm(request, crop_slug=None):
    croptype = None
    farms = None
    crop_types = CropType.objects.all()

    if crop_slug:
        croptype = get_object_or_404(CropType, slug=crop_slug)
        farms = Farm.objects.filter(category=croptype, is_available=True)  # Filter by category field
    else:
        farms = Farm.objects.filter(is_available=True)
    
    farms_count = farms.count()

    # Pagination
    paginator = Paginator(farms, 9)  # 9 farms per page (3 columns x 3 rows)
    page_number = request.GET.get('page')
    farms = paginator.get_page(page_number)

    context = {
        'croptype': croptype,
        'farms': farms,
        'farms_count': farms_count,
        'links': crop_types,
    }
    return render(request, 'farm/farm.html', context)



def farm_detail(request, crop_slug, farm_slug):
    try:
        single_product = Farm.objects.get(category__slug=crop_slug, slug= farm_slug)
        in_cart = CartItem.objects.filter(cart__cart_id=_cart_id(request), product=single_product).exists()
        
    except Exception as e:
        raise e 
    
    farm = get_object_or_404(Farm, slug=farm_slug)
    total_sum_value = farm.calculate_roi() + farm.price
    context = {
        'farm': farm,
        'total_sum_value': total_sum_value,
        'single_product': single_product,
        'in_cart': in_cart,
    }
    return render(request, 'farm/farm_detail.html', context)