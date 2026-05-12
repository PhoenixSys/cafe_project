from django.contrib import admin
from .models import (
    Table,
    Category,
    MenuItem,
    Order,
    OrderItem,
    Favorite,
    SiteSettings,
    CashRegisterSession,
    PaymentLine,
    ExpenseCategory,
    Expense,
)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()


admin.site.register(Table)
admin.site.register(Category)
admin.site.register(MenuItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Favorite)
admin.site.register(CashRegisterSession)
admin.site.register(PaymentLine)
admin.site.register(ExpenseCategory)
admin.site.register(Expense)
