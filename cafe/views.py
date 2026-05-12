from datetime import datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Category, Expense, MenuItem, Order, OrderItem, PaymentLine, Favorite, Table
from .forms import CustomUserCreationForm, TableForm, MenuItemForm, OrderBillingAdjustForm, PaymentLineForm
from .views_accounting import get_open_session
import json

# ---------- بررسی معتبر بودن میز در سشن ----------
def check_table_session(request):
    """بررسی می‌کند که table_id در سشن وجود دارد و آن میز هنوز رزرو نشده باشد.
    در غیر این صورت سشن را پاک کرده و None برمی‌گرداند."""
    table_id = request.session.get('table_id')
    if not table_id:
        return None
    try:
        table = Table.objects.get(pk=table_id)
    except Table.DoesNotExist:
        request.session.pop('table_id', None)
        request.session.pop('table_name', None)
        return None
    if table.is_reserved:
        # میز توسط سفارش دیگری رزرو شده است
        request.session.pop('table_id', None)
        request.session.pop('table_name', None)
        messages.warning(request, f'میز {table.name} اکنون در حال استفاده است. لطفاً میز دیگری انتخاب کنید.')
        return None
    return table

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
    table = check_table_session(request)
    if not table:
        return redirect('table_select')
    menu_sections = []
    for cat in Category.objects.all():
        qs = MenuItem.objects.filter(is_available=True, category=cat).order_by('sort_order', 'name')
        if qs.exists():
            menu_sections.append({'name': cat.name, 'items': list(qs)})
    misc = MenuItem.objects.filter(is_available=True, category__isnull=True).order_by('sort_order', 'name')
    if misc.exists():
        menu_sections.append({'name': 'متفرقه', 'items': list(misc)})
    return render(request, 'cafe/menu.html', {'menu_sections': menu_sections})


def add_to_cart(request, item_id):
    table = check_table_session(request)
    if not table:
        return JsonResponse({'error': 'میز شما دیگر در دسترس نیست. لطفاً میز جدید انتخاب کنید.'}, status=400)
    try:
        qty = int(request.GET.get('quantity', 1))
    except ValueError:
        qty = 1
    if qty < 1:
        qty = 1
    cart = request.session.get('cart', {})
    cart[str(item_id)] = cart.get(str(item_id), 0) + qty
    request.session['cart'] = cart
    return JsonResponse({'success': True, 'cart_count': sum(cart.values())})


def cart_view(request):
    table = check_table_session(request)
    if not table:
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


def update_cart(request, item_id):
    table = check_table_session(request)
    if not table:
        return JsonResponse({'error': 'میز شما دیگر در دسترس نیست.'}, status=400)
    if request.method == 'POST':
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


@require_POST
def place_order(request):
    table = check_table_session(request)
    if not table:
        return redirect('table_select')
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'سبد خرید خالی است')
        return redirect('cart')

    table.is_reserved = True
    table.save()

    subtotal = 0
    lines = []
    for item_id, qty in cart.items():
        item = get_object_or_404(MenuItem, pk=int(item_id))
        qty = int(qty)
        if qty < 1:
            continue
        subtotal += item.price * qty
        lines.append((item, qty))

    if not lines:
        messages.error(request, 'سبد خرید معتبر نیست')
        return redirect('cart')

    user = request.user if request.user.is_authenticated else None
    notes = (request.POST.get('customer_notes') or '')[:2000]
    order = Order.objects.create(table=table, user=user, subtotal=subtotal, customer_notes=notes)
    for item, qty in lines:
        OrderItem.objects.create(order=order, menu_item=item, quantity=qty, price_at_order=item.price)
    order.save()

    request.session['cart'] = {}
    request.session['last_placed_order_id'] = order.id
    messages.success(request, f'سفارش شما ثبت شد. شماره سفارش: {order.id}')
    return redirect('order_thanks', pk=order.pk)


def order_thanks(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related('items', 'items__menu_item'), pk=pk)
    allowed = (
        request.session.get('last_placed_order_id') == pk
        or (request.user.is_authenticated and order.user_id == request.user.id)
        or request.user.is_staff
    )
    if not allowed:
        messages.warning(request, 'امکان نمایش این صفحه وجود ندارد.')
        return redirect('table_select')
    return render(request, 'cafe/order_thanks.html', {'order': order})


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
    tables_count = Table.objects.count()
    menu_count = MenuItem.objects.count()
    pending_orders_count = Order.objects.filter(status='pending', cancelled=False).count()
    popular_items = MenuItem.objects.annotate(total_ordered=Sum('orderitem__quantity')).order_by('-total_ordered')[:5]

    today = timezone.localdate()
    start = timezone.make_aware(datetime.combine(today, datetime.min.time()))
    end = timezone.make_aware(datetime.combine(today, datetime.max.time()))
    today_payments = PaymentLine.objects.filter(created_at__range=(start, end)).aggregate(s=Sum('amount'))['s'] or 0
    open_bills = sum(
        o.balance_due()
        for o in Order.objects.filter(cancelled=False, payment_status__in=[Order.PAYMENT_UNPAID, Order.PAYMENT_PARTIAL])
    )
    today_expenses = Expense.objects.filter(expense_date=today).aggregate(s=Sum('amount'))['s'] or 0
    context = {
        'tables_count': tables_count,
        'menu_count': menu_count,
        'pending_orders': pending_orders_count,
        'popular_items': popular_items,
        'today_payments': today_payments,
        'open_bills': open_bills,
        'today_expenses': today_expenses,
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
    orders = Order.objects.select_related('table', 'user').all().order_by('-created_at')
    return render(request, 'dashboard/manage_orders.html', {'orders': orders})


@user_passes_test(is_owner, login_url='/dashboard/login/')
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related('items', 'items__menu_item', 'payments'), pk=pk)
    billing_form = OrderBillingAdjustForm(instance=order)
    payment_form = PaymentLineForm()
    open_session = get_open_session()
    return render(
        request,
        'dashboard/order_detail.html',
        {
            'order': order,
            'billing_form': billing_form,
            'payment_form': payment_form,
            'open_session': open_session,
        },
    )


@user_passes_test(is_owner, login_url='/dashboard/login/')
@require_POST
def update_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status')
    if new_status in dict(Order.STATUS_CHOICES):
        order.status = new_status
        order.save()

        if new_status == 'delivered' and order.table:
            active_statuses = ['pending', 'preparing', 'ready']
            other_active = Order.objects.filter(
                table=order.table
            ).exclude(pk=order.pk).filter(status__in=active_statuses).exists()
            if not other_active:
                order.table.is_reserved = False
                order.table.save()
    nxt = request.POST.get('next')
    if nxt and nxt.startswith('/') and not nxt.startswith('//'):
        return redirect(nxt)
    return redirect('manage_orders')


@user_passes_test(is_owner, login_url='/dashboard/login/')
def analytics_view(request):
    popular = MenuItem.objects.annotate(total=Sum('orderitem__quantity')).order_by('-total')[:10]
    return render(request, 'dashboard/analytics.html', {'popular': popular})