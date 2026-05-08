from django.db import models
from django.contrib.auth.models import User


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

    class Meta:
        verbose_name = "دسته‌بندی"
        verbose_name_plural = "دسته‌بندی‌ها"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    name = models.CharField(max_length=200, verbose_name="نام آیتم")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    price = models.PositiveIntegerField(verbose_name="قیمت (تومان)")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="دسته‌بندی")
    image = models.ImageField(upload_to='menu_images', blank=True, null=True, verbose_name="تصویر")
    is_available = models.BooleanField(default=True, verbose_name="موجود")

    class Meta:
        verbose_name = "آیتم منو"
        verbose_name_plural = "آیتم‌های منو"

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'در انتظار'),
        ('preparing', 'در حال آماده‌سازی'),
        ('ready', 'آماده'),
        ('delivered', 'تحویل داده شد'),
    ]
    table = models.ForeignKey(Table, on_delete=models.SET_NULL, null=True, verbose_name="میز")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="کاربر ثبت‌نام شده")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="وضعیت")

    class Meta:
        verbose_name = "سفارش"
        verbose_name_plural = "سفارشات"

    def total_price(self):
        return sum(item.price_at_order * item.quantity for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name="سفارش")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True, verbose_name="آیتم منو")
    quantity = models.PositiveIntegerField(default=1, verbose_name="تعداد")
    price_at_order = models.PositiveIntegerField(verbose_name="قیمت در زمان سفارش")

    class Meta:
        verbose_name = "جزئیات سفارش"
        verbose_name_plural = "جزئیات سفارشات"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="کاربر")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, verbose_name="آیتم منو")

    class Meta:
        unique_together = ('user', 'menu_item')
        verbose_name = "علاقه‌مندی"
        verbose_name_plural = "علاقه‌مندی‌ها"

    def __str__(self):
        return f"{self.user.username} -> {self.menu_item.name}"