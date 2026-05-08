from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db.models import Count, Sum
from django.http import JsonResponse
from .models import Table, MenuItem, Order, OrderItem, Favorite
from .forms import CustomUserCreationForm, TableForm, MenuItemForm

# ---------- بخش کاربران (بدون لاگین) ----------

def table_select(request):
    tables = Table.objects.filter(is_reserved=False)
    return render(request, 'cafe/table_select.html', {'tables': tables})


def set_table(request, table_id):
    table = get_object_or_404(Table, pk=table_id, is_reserved=False)
    request.session['table_id'] = table.id
    request.session['table_name'] = table.name
    return redirect('menu')


def menu(request):
    if 'table_id' not in request.session:
        return redirect('table_select')
    items = MenuItem.objects.filter(is_available=True)
    categories = {}
    for item in items:
        cat = item.category.name if item.category else 'متفرقه'
        categories.setdefault(cat, []).append(item)
    return render(request, 'cafe/menu.html', {'categories': categories})


def add_to_cart(request, item_id):
    if 'table_id' not in request.session:
        return JsonResponse({'error': 'ابتدا میز انتخاب کنید'}, status=400)
    cart = request.session.get('cart', {})
    cart[str(item_id)] = cart.get(str(item_id), 0) + 1
    request.session['cart'] = cart
    return JsonResponse({'success': True, 'cart_count': sum(cart.values())})


def cart_view(request):
    if 'table_id' not in request.session:
        return redirect('table_select')
    cart = request.session.get('cart', {})
    items = []
    total = 0
    for item_id, qty in cart.items():
        item = get_object_or_404(MenuItem, pk=int(item_id))
        subtotal = item.price * qty
        total += subtotal
        items.append({'item': item, 'quantity': qty, 'subtotal': subtotal})
    return render(request, 'cafe/cart.html', {'items': items, 'total': total})


def remove_from_cart(request, item_id):
    cart = request.session.get('cart', {})
    if str(item_id) in cart:
        del cart[str(item_id)]
        request.session['cart'] = cart
    return redirect('cart')


def place_order(request):
    if 'table_id' not in request.session:
        return redirect('table_select')
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'سبد خرید خالی است')
        return redirect('cart')
    table_id = request.session['table_id']
    table = get_object_or_404(Table, pk=table_id)
    user = request.user if request.user.is_authenticated else None
    order = Order.objects.create(table=table, user=user)
    for item_id, qty in cart.items():
        item = get_object_or_404(MenuItem, pk=int(item_id))
        OrderItem.objects.create(order=order, menu_item=item, quantity=qty, price_at_order=item.price)
    # پاک کردن سبد
    request.session['cart'] = {}
    messages.success(request, f'سفارش شما با موفقیت ثبت شد. شماره سفارش: {order.id}')
    return redirect('menu')


# --- ورود و ثبت‌نام اختیاری ---
def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('menu')
    else:
        form = CustomUserCreationForm()
    return render(request, 'cafe/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            next_url = request.GET.get('next', 'menu')
            return redirect(next_url)
        else:
            messages.error(request, 'نام کاربری یا رمز عبور اشتباه است')
    return render(request, 'cafe/login.html')


def logout_view(request):
    logout(request)
    return redirect('table_select')


# --- امکانات کاربران لاگین کرده ---
@login_required
def favorites_view(request):
    favs = Favorite.objects.filter(user=request.user).select_related('menu_item')
    return render(request, 'cafe/favorites.html', {'favorites': favs})


@login_required
def add_favorite(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id)
    Favorite.objects.get_or_create(user=request.user, menu_item=item)
    return JsonResponse({'success': True})


@login_required
def remove_favorite(request, item_id):
    Favorite.objects.filter(user=request.user, menu_item_id=item_id).delete()
    return redirect('favorites')


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'cafe/order_history.html', {'orders': orders})


# ---------- داشبورد صاحب کافه ----------

def is_owner(user):
    return user.is_authenticated and user.is_staff


@user_passes_test(is_owner, login_url='/dashboard/login/')
def dashboard_home(request):
    # آمارهای کلی
    tables_count = Table.objects.count()
    menu_count = MenuItem.objects.count()
    pending_orders_count = Order.objects.filter(status='pending').count()
    # آیتم‌های محبوب (بر اساس تعداد دفعات سفارش)
    popular_items = MenuItem.objects.annotate(total_ordered=Sum('orderitem__quantity')).order_by('-total_ordered')[:5]
    context = {
        'tables_count': tables_count,
        'menu_count': menu_count,
        'pending_orders': pending_orders_count,
        'popular_items': popular_items,
    }
    return render(request, 'dashboard/home.html', context)


def dashboard_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user and user.is_staff:
            login(request, user)
            return redirect('dashboard_home')
        else:
            messages.error(request, 'فقط صاحب کافه (ادمین) می‌تواند وارد شود')
    return render(request, 'dashboard/login.html')


@user_passes_test(is_owner, login_url='/dashboard/login/')
def manage_tables(request):
    tables = Table.objects.all()
    return render(request, 'dashboard/manage_tables.html', {'tables': tables})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def add_table(request):
    if request.method == 'POST':
        form = TableForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('manage_tables')
    else:
        form = TableForm()
    return render(request, 'dashboard/table_form.html', {'form': form})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def edit_table(request, pk):
    table = get_object_or_404(Table, pk=pk)
    if request.method == 'POST':
        form = TableForm(request.POST, instance=table)
        if form.is_valid():
            form.save()
            return redirect('manage_tables')
    else:
        form = TableForm(instance=table)
    return render(request, 'dashboard/table_form.html', {'form': form})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def delete_table(request, pk):
    table = get_object_or_404(Table, pk=pk)
    table.delete()
    return redirect('manage_tables')


@user_passes_test(is_owner, login_url='/dashboard/login/')
def manage_menu(request):
    items = MenuItem.objects.all()
    return render(request, 'dashboard/manage_menu.html', {'items': items})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def add_menu_item(request):
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('manage_menu')
    else:
        form = MenuItemForm()
    return render(request, 'dashboard/menu_form.html', {'form': form})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def edit_menu_item(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    if request.method == 'POST':
        form = MenuItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            return redirect('manage_menu')
    else:
        form = MenuItemForm(instance=item)
    return render(request, 'dashboard/menu_form.html', {'form': form})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def delete_menu_item(request, pk):
    item = get_object_or_404(MenuItem, pk=pk)
    item.delete()
    return redirect('manage_menu')


@user_passes_test(is_owner, login_url='/dashboard/login/')
def manage_orders(request):
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'dashboard/manage_orders.html', {'orders': orders})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    return render(request, 'dashboard/order_detail.html', {'order': order})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
    return redirect('manage_orders')


@user_passes_test(is_owner, login_url='/dashboard/login/')
def analytics_view(request):
    popular = MenuItem.objects.annotate(total=Sum('orderitem__quantity')).order_by('-total')[:10]
    return render(request, 'dashboard/analytics.html', {'popular': popular})


def update_cart(request, item_id):
    if 'table_id' not in request.session:
        return JsonResponse({'error': 'ابتدا میز انتخاب کنید'}, status=400)
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        qty = int(data.get('quantity', 0))
        cart = request.session.get('cart', {})
        if qty > 0:
            cart[str(item_id)] = qty
        else:
            cart.pop(str(item_id), None)
        request.session['cart'] = cart
        return JsonResponse({'success': True, 'cart': cart})
    return JsonResponse({'error': 'متد نامعتبر'}, status=405)