from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),        # ادمین پیش‌فرض جنگو (می‌تونی بعداً محدودش کنی)
    path('dashboard/', include('cafe.dashboard_urls')),  # داشبورد صاحب کافه
    path('', include('cafe.urls')),         # بخش کاربران (انتخاب میز، منو، سبد خرید)
]