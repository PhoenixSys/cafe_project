from django.urls import path

from . import views
from . import views_accounting as va

urlpatterns = [
    path("login/", views.dashboard_login, name="dashboard_login"),
    path("", views.dashboard_home, name="dashboard_home"),
    path("settings/", va.dashboard_site_settings, name="dashboard_site_settings"),
    path("cash/", va.cash_register_dashboard, name="cash_register_dashboard"),
    path("cash/open/", va.cash_session_open, name="cash_session_open"),
    path("cash/close/", va.cash_session_close, name="cash_session_close"),
    path("expenses/", va.expense_list, name="expense_list"),
    path("expenses/add/", va.expense_add, name="expense_add"),
    path("expenses/category/add/", va.expense_category_add, name="expense_category_add"),
    path("expenses/<int:pk>/delete/", va.expense_delete, name="expense_delete"),
    path("reports/", va.reports_dashboard, name="reports_dashboard"),
    path("reports/export/payments.csv", va.export_payments_csv, name="export_payments_csv"),
    path("reports/export/orders.csv", va.export_orders_csv, name="export_orders_csv"),
    path("reports/export/summary.pdf", va.export_report_pdf, name="export_report_pdf"),
    path("tables/", views.manage_tables, name="manage_tables"),
    path("tables/add/", views.add_table, name="add_table"),
    path("tables/edit/<int:pk>/", views.edit_table, name="edit_table"),
    path("tables/delete/<int:pk>/", views.delete_table, name="delete_table"),
    path("menu/", views.manage_menu, name="manage_menu"),
    path("menu/add/", views.add_menu_item, name="add_menu_item"),
    path("menu/edit/<int:pk>/", views.edit_menu_item, name="edit_menu_item"),
    path("menu/delete/<int:pk>/", views.delete_menu_item, name="delete_menu_item"),
    path("orders/", views.manage_orders, name="manage_orders"),
    path("orders/<int:pk>/billing/", va.order_billing, name="order_billing"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("orders/<int:pk>/status/", views.update_order_status, name="update_order_status"),
    path("analytics/", views.analytics_view, name="analytics"),
]
