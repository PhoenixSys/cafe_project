from django.urls import path
from . import views

urlpatterns = [
    path('', views.table_select, name='table_select'),
    path('table/<int:table_id>/', views.set_table, name='set_table'),
    path('menu/', views.menu, name='menu'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('order/place/', views.place_order, name='place_order'),
    path('order/thanks/<int:pk>/', views.order_thanks, name='order_thanks'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('favorites/', views.favorites_view, name='favorites'),
    path('favorites/add/<int:item_id>/', views.add_favorite, name='add_favorite'),
    path('favorites/remove/<int:item_id>/', views.remove_favorite, name='remove_favorite'),
    path('history/', views.order_history, name='order_history'),
    path('cart/update/<int:item_id>/', views.update_cart, name='update_cart'),
]