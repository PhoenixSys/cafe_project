"""ویوهای حسابداری، صندوق، هزینه، گزارش و تنظیمات سایت (داشبورد)."""
from datetime import datetime, timedelta
import csv
import json
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Sum, F
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as pdf_canvas

from .forms import (
    CashSessionCloseForm,
    ExpenseCategoryForm,
    ExpenseForm,
    OrderBillingAdjustForm,
    PaymentLineForm,
    ReportFilterForm,
    SiteSettingsForm,
)
from .models import CashRegisterSession, Expense, ExpenseCategory, Order, OrderItem, PaymentLine, SiteSettings


def is_owner(user):
    return user.is_authenticated and user.is_staff


def get_open_session():
    return CashRegisterSession.objects.filter(is_open=True).order_by("-pk").first()


def _parse_report_dates(request):
    today = timezone.localdate()
    default_from = today - timedelta(days=30)
    form = ReportFilterForm(request.GET or None)
    date_from = default_from
    date_to = today
    if form.is_valid():
        if form.cleaned_data.get("date_from"):
            date_from = form.cleaned_data["date_from"]
        if form.cleaned_data.get("date_to"):
            date_to = form.cleaned_data["date_to"]
    if date_from > date_to:
        date_from, date_to = date_to, date_from
    return date_from, date_to, form


@user_passes_test(is_owner, login_url="/dashboard/login/")
def dashboard_site_settings(request):
    obj = SiteSettings.get()
    if request.method == "POST":
        form = SiteSettingsForm(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "تنظیمات سایت ذخیره شد.")
            return redirect("dashboard_site_settings")
    else:
        form = SiteSettingsForm(instance=obj)
    return render(request, "dashboard/site_settings.html", {"form": form})


@user_passes_test(is_owner, login_url="/dashboard/login/")
def cash_register_dashboard(request):
    open_sess = get_open_session()
    close_form = CashSessionCloseForm()
    recent = CashRegisterSession.objects.all()[:15]
    return render(
        request,
        "dashboard/cash_register.html",
        {"open_session": open_sess, "close_form": close_form, "recent_sessions": recent},
    )


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def cash_session_open(request):
    if get_open_session():
        messages.error(request, "یک شیفت صندوق هم‌اکنون باز است. ابتدا آن را ببندید.")
        return redirect("cash_register_dashboard")
    try:
        opening = int(request.POST.get("opening_float", "0") or 0)
    except ValueError:
        opening = 0
    opening = max(0, opening)
    CashRegisterSession.objects.create(opened_by=request.user, opening_float=opening, is_open=True)
    messages.success(request, "شیفت صندوق باز شد.")
    return redirect("cash_register_dashboard")


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def cash_session_close(request):
    sess = get_open_session()
    if not sess:
        messages.error(request, "شیفت بازی برای بستن وجود ندارد.")
        return redirect("cash_register_dashboard")
    form = CashSessionCloseForm(request.POST)
    if not form.is_valid():
        messages.error(request, "اطلاعات بستن شیفت نامعتبر است.")
        return redirect("cash_register_dashboard")
    counted = form.cleaned_data["closing_counted_cash"]
    cash_in = (
        PaymentLine.objects.filter(session=sess, method=PaymentLine.METHOD_CASH).aggregate(s=Sum("amount"))["s"] or 0
    )
    expected = sess.opening_float + cash_in
    diff = counted - expected
    sess.is_open = False
    sess.closed_at = timezone.now()
    sess.closing_counted_cash = counted
    sess.expected_cash_in_session = expected
    sess.cash_difference = diff
    sess.closing_notes = form.cleaned_data.get("closing_notes") or ""
    sess.save()
    messages.success(request, f"شیفت بسته شد. اختلاف نقد: {diff:,} تومان")
    return redirect("cash_register_dashboard")


@user_passes_test(is_owner, login_url="/dashboard/login/")
def expense_list(request):
    expenses = Expense.objects.select_related("category", "created_by").all()[:200]
    categories = ExpenseCategory.objects.all()
    form = ExpenseForm()
    cat_form = ExpenseCategoryForm()
    return render(
        request,
        "dashboard/expense_list.html",
        {"expenses": expenses, "categories": categories, "form": form, "cat_form": cat_form},
    )


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def expense_add(request):
    form = ExpenseForm(request.POST, request.FILES)
    if form.is_valid():
        exp = form.save(commit=False)
        exp.created_by = request.user
        exp.save()
        messages.success(request, "هزینه ثبت شد.")
    else:
        messages.error(request, "ثبت هزینه ناموفق بود.")
    return redirect("expense_list")


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def expense_category_add(request):
    form = ExpenseCategoryForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "دسته هزینه اضافه شد.")
    return redirect("expense_list")


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def expense_delete(request, pk):
    Expense.objects.filter(pk=pk).delete()
    messages.success(request, "هزینه حذف شد.")
    return redirect("expense_list")


@user_passes_test(is_owner, login_url="/dashboard/login/")
@require_POST
def order_billing(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items", "payments"), pk=pk)
    open_sess = get_open_session()
    if "save_billing" in request.POST:
        billing_form = OrderBillingAdjustForm(request.POST, instance=order)
        if billing_form.is_valid():
            billing_form.save()
            order.refresh_payment_status(save=True)
            messages.success(request, "جزئیات مالی سفارش به‌روز شد.")
        else:
            messages.error(request, "ذخیرهٔ مالی ناموفق بود.")
    elif "add_payment" in request.POST:
        payment_form = PaymentLineForm(request.POST)
        if not payment_form.is_valid():
            messages.error(request, "اطلاعات پرداخت نامعتبر است.")
        elif order.cancelled:
            messages.error(request, "سفارش لغوشده قابل پرداخت نیست.")
        elif order.balance_due() <= 0:
            messages.warning(request, "این سفارش قبلاً تسویه شده است.")
        else:
            pl = payment_form.save(commit=False)
            pl.order = order
            pl.session = open_sess
            pl.created_by = request.user
            if pl.amount > order.balance_due():
                pl.amount = order.balance_due()
            pl.save()
            order.refresh_payment_status(save=False)
            if order.payment_status == Order.PAYMENT_PAID and order.settled_at is None:
                order.settled_at = timezone.now()
                order.settled_by = request.user
            order.save()
            messages.success(request, "پرداخت ثبت شد.")
    else:
        messages.error(request, "درخواست نامعتبر است.")
    return redirect("order_detail", pk=pk)


@user_passes_test(is_owner, login_url="/dashboard/login/")
def reports_dashboard(request):
    date_from, date_to, filter_form = _parse_report_dates(request)
    start_dt = timezone.make_aware(datetime.combine(date_from, timezone.datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(date_to, timezone.datetime.max.time()))

    payments_qs = PaymentLine.objects.filter(created_at__range=(start_dt, end_dt))
    total_payments = payments_qs.aggregate(s=Sum("amount"))["s"] or 0

    orders_qs = Order.objects.filter(created_at__range=(start_dt, end_dt), cancelled=False)
    orders_count = orders_qs.count()
    gross_order_value = orders_qs.aggregate(s=Sum("total"))["s"] or 0

    unpaid_delivered = (
        Order.objects.filter(
            cancelled=False,
            status="delivered",
            payment_status__in=[Order.PAYMENT_UNPAID, Order.PAYMENT_PARTIAL],
        )
        .aggregate(s=Sum("total"))["s"]
        or 0
    )
    # مانده واقعی‌تر: جمع بدهی باز هر سفارش
    open_balances = sum(o.balance_due() for o in Order.objects.filter(cancelled=False, payment_status__in=[Order.PAYMENT_UNPAID, Order.PAYMENT_PARTIAL]))

    expenses_sum = (
        Expense.objects.filter(expense_date__range=(date_from, date_to)).aggregate(s=Sum("amount"))["s"] or 0
    )

    by_day = list(
        payments_qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(total=Sum("amount"))
        .order_by("day")
    )
    chart_labels = [str(x["day"]) for x in by_day]
    chart_values = [int(x["total"] or 0) for x in by_day]

    method_split = list(
        payments_qs.values("method").annotate(total=Sum("amount")).order_by("-total")
    )
    for row in method_split:
        row["label"] = dict(PaymentLine.METHOD_CHOICES).get(row["method"], row["method"])

    top_items = list(
        OrderItem.objects.filter(order__created_at__range=(start_dt, end_dt), order__cancelled=False)
        .values("menu_item__name")
        .annotate(qty=Sum("quantity"), revenue=Sum(F("quantity") * F("price_at_order")))
        .order_by("-revenue")[:12]
    )

    cogs_rows = (
        OrderItem.objects.filter(order__created_at__range=(start_dt, end_dt), order__cancelled=False)
        .values("menu_item_id", "menu_item__name", "menu_item__cost_price")
        .annotate(qty=Sum("quantity"))
    )
    estimated_cogs = 0
    for row in cogs_rows:
        cp = row["menu_item__cost_price"] or 0
        estimated_cogs += cp * (row["qty"] or 0)

    max_method_total = max((row["total"] or 0) for row in method_split) if method_split else 0

    context = {
        "filter_form": filter_form,
        "date_from": date_from,
        "date_to": date_to,
        "total_payments": total_payments,
        "gross_order_value": gross_order_value,
        "orders_count": orders_count,
        "expenses_sum": expenses_sum,
        "estimated_cogs": estimated_cogs,
        "approx_gross_profit": max(0, gross_order_value - estimated_cogs),
        "unpaid_delivered_total": unpaid_delivered,
        "open_balances": open_balances,
        "chart_labels_json": json.dumps(chart_labels, ensure_ascii=False),
        "chart_values_json": json.dumps(chart_values),
        "method_split": method_split,
        "max_method_total": max_method_total,
        "top_items": top_items,
    }
    return render(request, "dashboard/reports.html", context)


@user_passes_test(is_owner, login_url="/dashboard/login/")
def export_payments_csv(request):
    date_from, date_to, _ = _parse_report_dates(request)
    start_dt = timezone.make_aware(datetime.combine(date_from, timezone.datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(date_to, timezone.datetime.max.time()))
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = f'attachment; filename="payments_{date_from}_{date_to}.csv"'
    w = csv.writer(response)
    w.writerow(["زمان", "سفارش", "مبلغ", "روش", "شیفت"])
    for p in PaymentLine.objects.filter(created_at__range=(start_dt, end_dt)).select_related("order", "session"):
        w.writerow(
            [
                timezone.localtime(p.created_at).strftime("%Y-%m-%d %H:%M"),
                p.order_id,
                p.amount,
                p.get_method_display(),
                p.session_id or "",
            ]
        )
    return response


@user_passes_test(is_owner, login_url="/dashboard/login/")
def export_orders_csv(request):
    date_from, date_to, _ = _parse_report_dates(request)
    start_dt = timezone.make_aware(datetime.combine(date_from, timezone.datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(date_to, timezone.datetime.max.time()))
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = f'attachment; filename="orders_{date_from}_{date_to}.csv"'
    w = csv.writer(response)
    w.writerow(
        [
            "id",
            "created_at",
            "table",
            "status",
            "payment_status",
            "subtotal",
            "discount",
            "tax",
            "service",
            "total",
            "paid_sum",
            "balance",
            "cancelled",
        ]
    )
    for o in Order.objects.filter(created_at__range=(start_dt, end_dt)).select_related("table"):
        paid = o.amount_paid()
        w.writerow(
            [
                o.pk,
                timezone.localtime(o.created_at).strftime("%Y-%m-%d %H:%M"),
                o.table.name if o.table else "",
                o.get_status_display(),
                o.get_payment_status_display(),
                o.subtotal,
                o.discount_amount,
                o.tax_amount,
                o.service_charge,
                o.total,
                paid,
                o.balance_due(),
                o.cancelled,
            ]
        )
    return response


@user_passes_test(is_owner, login_url="/dashboard/login/")
def export_report_pdf(request):
    """خلاصه گزارش به صورت PDF ساده (اعداد و برچسب‌های لاتین برای سازگاری با فونت پیش‌فرض)."""
    date_from, date_to, _ = _parse_report_dates(request)
    start_dt = timezone.make_aware(datetime.combine(date_from, timezone.datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(date_to, timezone.datetime.max.time()))
    payments_qs = PaymentLine.objects.filter(created_at__range=(start_dt, end_dt))
    total_payments = payments_qs.aggregate(s=Sum("amount"))["s"] or 0
    orders_qs = Order.objects.filter(created_at__range=(start_dt, end_dt), cancelled=False)
    gross_order_value = orders_qs.aggregate(s=Sum("total"))["s"] or 0
    expenses_sum = (
        Expense.objects.filter(expense_date__range=(date_from, date_to)).aggregate(s=Sum("amount"))["s"] or 0
    )

    buffer = BytesIO()
    p = pdf_canvas.Canvas(buffer, pagesize=A4)
    y = 800
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Cafe summary report (local export)")
    y -= 28
    p.setFont("Helvetica", 11)
    p.drawString(50, y, f"Period: {date_from} to {date_to}")
    y -= 20
    p.drawString(50, y, f"Total payments recorded: {total_payments:,} Toman")
    y -= 18
    p.drawString(50, y, f"Gross order totals (sum order.total): {gross_order_value:,} Toman")
    y -= 18
    p.drawString(50, y, f"Expenses in period: {expenses_sum:,} Toman")
    y -= 18
    p.drawString(50, y, f"Orders count: {orders_qs.count()}")
    p.showPage()
    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="report_{date_from}_{date_to}.pdf"'
    return response
