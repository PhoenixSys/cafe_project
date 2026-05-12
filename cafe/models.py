from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum
from django.core.validators import MinValueValidator


class SiteSettings(models.Model):
    """تک‌رکورد تنظیمات ظاهری و متنی سایت (ویرایش از داشبورد)."""
    site_name = models.CharField(max_length=120, default="کافه", verbose_name="نام سایت")
    tagline = models.CharField(max_length=200, blank=True, verbose_name="شعار")
    hero_subtitle = models.CharField(max_length=300, blank=True, verbose_name="زیرتیتر صفحه اصلی")
    logo = models.ImageField(upload_to="branding", blank=True, null=True, verbose_name="لوگو")
    favicon = models.ImageField(upload_to="branding", blank=True, null=True, verbose_name="فاوآیکن")
    primary_color = models.CharField(max_length=7, default="#5c4033", verbose_name="رنگ اصلی (هگز)")
    secondary_color = models.CharField(max_length=7, default="#8d6e63", verbose_name="رنگ ثانویه")
    accent_color = models.CharField(max_length=7, default="#c9a227", verbose_name="رنگ تأکید")
    surface_color = models.CharField(max_length=7, default="#faf7f2", verbose_name="رنگ پس‌زمینه")
    footer_text = models.CharField(max_length=300, blank=True, verbose_name="متن فوتر")
    welcome_banner = models.TextField(blank=True, verbose_name="متن خوش‌آمد (صفحه میزها)")
    settlement_notice = models.TextField(
        blank=True,
        default="پس از تحویل سفارش، تسویه را در صندوق انجام دهید.",
        verbose_name="اعلان تسویه در صندوق",
    )
    address_line = models.CharField(max_length=250, blank=True, verbose_name="آدرس")
    phone_display = models.CharField(max_length=50, blank=True, verbose_name="تلفن (نمایشی)")

    class Meta:
        verbose_name = "تنظیمات سایت"
        verbose_name_plural = "تنظیمات سایت"

    def __str__(self):
        return self.site_name

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Table(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name="نام میز")
    is_reserved = models.BooleanField(default=False, verbose_name="رزرو شده")

    class Meta:
        verbose_name = "میز"
        verbose_name_plural = "میزها"

    def __str__(self):
        return f"{self.name} {'(رزرو)' if self.is_reserved else ''}"


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام دسته‌بندی")
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="ترتیب نمایش")

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    name = models.CharField(max_length=200, verbose_name="نام آیتم")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    price = models.PositiveIntegerField(verbose_name="قیمت (تومان)")
    cost_price = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="بهای تمام‌شده تقریبی (تومان)",
    )
    sort_order = models.PositiveSmallIntegerField(default=0, verbose_name="ترتیب در منو")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="دسته‌بندی")
    image = models.ImageField(upload_to="menu_images", blank=True, null=True, verbose_name="تصویر")
    is_available = models.BooleanField(default=True, verbose_name="موجود")

    class Meta:
        verbose_name = "آیتم منو"
        verbose_name_plural = "آیتم‌های منو"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ("pending", "در انتظار"),
        ("preparing", "در حال آماده‌سازی"),
        ("ready", "آماده"),
        ("delivered", "تحویل داده شد"),
    ]
    PAYMENT_UNPAID = "unpaid"
    PAYMENT_PARTIAL = "partial"
    PAYMENT_PAID = "paid"
    PAYMENT_CHOICES = [
        (PAYMENT_UNPAID, "پرداخت نشده"),
        (PAYMENT_PARTIAL, "پرداخت جزئی"),
        (PAYMENT_PAID, "تسویه شده"),
    ]

    table = models.ForeignKey(Table, on_delete=models.SET_NULL, null=True, verbose_name="میز")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="کاربر ثبت‌نام شده")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", verbose_name="وضعیت")

    customer_notes = models.TextField(blank=True, verbose_name="یادداشت مشتری")
    internal_notes = models.TextField(blank=True, verbose_name="یادداشت داخلی")

    subtotal = models.PositiveIntegerField(default=0, verbose_name="جمع اقلام")
    discount_amount = models.PositiveIntegerField(default=0, verbose_name="تخفیف (تومان)")
    tax_amount = models.PositiveIntegerField(default=0, verbose_name="مالیات (تومان)")
    service_charge = models.PositiveIntegerField(default=0, verbose_name="کارمزد/خدمات (تومان)")
    total = models.PositiveIntegerField(default=0, verbose_name="مبلغ قابل پرداخت")

    payment_status = models.CharField(
        max_length=10, choices=PAYMENT_CHOICES, default=PAYMENT_UNPAID, verbose_name="وضعیت مالی"
    )
    settled_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان تسویه")
    settled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="settled_orders",
        verbose_name="تسویه توسط",
    )

    cancelled = models.BooleanField(default=False, verbose_name="لغو شده")
    cancellation_reason = models.CharField(max_length=200, blank=True, verbose_name="دلیل لغو")

    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارشات"

    def items_total(self):
        return sum(item.price_at_order * item.quantity for item in self.items.all())

    def total_price(self):
        if self.total:
            return self.total
        return self.items_total()

    def computed_total(self):
        base = self.subtotal
        if self.pk and base == 0:
            t = self.items_total()
            if t:
                base = t
        return max(0, base - self.discount_amount + self.tax_amount + self.service_charge)

    def amount_paid(self):
        return self.payments.aggregate(s=Sum("amount"))["s"] or 0

    def balance_due(self):
        return max(0, self.computed_total() - self.amount_paid())

    def refresh_payment_status(self, save=True):
        due = self.computed_total()
        paid = self.amount_paid()
        if due == 0:
            self.payment_status = self.PAYMENT_PAID if paid > 0 else self.PAYMENT_UNPAID
        elif paid >= due:
            self.payment_status = self.PAYMENT_PAID
        elif paid > 0:
            self.payment_status = self.PAYMENT_PARTIAL
        else:
            self.payment_status = self.PAYMENT_UNPAID
        if save:
            self.save(update_fields=["payment_status", "total"])

    def save(self, *args, **kwargs):
        self.total = self.computed_total()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"سفارش #{self.pk}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="سفارش")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True, verbose_name="آیتم منو")
    quantity = models.PositiveIntegerField(default=1, verbose_name="تعداد")
    price_at_order = models.PositiveIntegerField(verbose_name="قیمت در زمان سفارش")

    class Meta:
        verbose_name = "جزئیات سفارش"
        verbose_name_plural = "جزئیات سفارشات"


class CashRegisterSession(models.Model):
    opened_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="cash_sessions_opened", verbose_name="بازکننده")
    opened_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان باز شدن")
    closed_at = models.DateTimeField(null=True, blank=True, verbose_name="زمان بسته شدن")
    is_open = models.BooleanField(default=True, verbose_name="باز است")
    opening_float = models.PositiveIntegerField(default=0, verbose_name="موجودی اولیه صندوق (تومان)")
    closing_counted_cash = models.PositiveIntegerField(null=True, blank=True, verbose_name="اسکناس شمارش‌شده هنگام بستن")
    expected_cash_in_session = models.PositiveIntegerField(null=True, blank=True, verbose_name="نقد مورد انتظار (محاسبه)")
    cash_difference = models.IntegerField(null=True, blank=True, verbose_name="اختلاف نقد (شمارش − انتظار)")
    closing_notes = models.TextField(blank=True, verbose_name="یادداشت بستن شیفت")

    class Meta:
        verbose_name = "شیفت صندوق"
        verbose_name_plural = "شیفت‌های صندوق"
        ordering = ["-opened_at"]

    def __str__(self):
        return f"صندوق #{self.pk} ({'باز' if self.is_open else 'بسته'})"


class PaymentLine(models.Model):
    METHOD_CASH = "cash"
    METHOD_CARD = "card"
    METHOD_OTHER = "other"
    METHOD_CHOICES = [
        (METHOD_CASH, "نقد"),
        (METHOD_CARD, "کارت"),
        (METHOD_OTHER, "سایر"),
    ]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments", verbose_name="سفارش")
    session = models.ForeignKey(
        CashRegisterSession,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name="شیفت صندوق",
    )
    amount = models.PositiveIntegerField(verbose_name="مبلغ (تومان)")
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default=METHOD_CASH, verbose_name="روش")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان")
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payment_lines", verbose_name="ثبت‌کننده"
    )

    class Meta:
        verbose_name = "خط پرداخت"
        verbose_name_plural = "خطوط پرداخت"
        ordering = ["-created_at"]


class ExpenseCategory(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="نام دسته هزینه")

    class Meta:
        verbose_name = "دسته هزینه"
        verbose_name_plural = "دسته‌های هزینه"

    def __str__(self):
        return self.name


class Expense(models.Model):
    category = models.ForeignKey(
        ExpenseCategory, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="دسته"
    )
    title = models.CharField(max_length=200, verbose_name="عنوان")
    amount = models.PositiveIntegerField(verbose_name="مبلغ (تومان)")
    expense_date = models.DateField(verbose_name="تاریخ هزینه")
    description = models.TextField(blank=True, verbose_name="توضیح")
    receipt = models.ImageField(upload_to="expense_receipts", blank=True, null=True, verbose_name="تصویر رسید")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="ثبت در سیستم")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="ثبت‌کننده")

    class Meta:
        verbose_name = "هزینه"
        verbose_name_plural = "هزینه‌ها"
        ordering = ["-expense_date", "-pk"]

    def __str__(self):
        return f"{self.title} ({self.amount})"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="کاربر")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, verbose_name="آیتم منو")

    class Meta:
        unique_together = ("user", "menu_item")
        verbose_name = "علاقه‌مندی"
        verbose_name_plural = "علاقه‌مندی‌ها"

    def __str__(self):
        return f"{self.user.username} -> {self.menu_item.name}"
