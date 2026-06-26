from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('category/<int:category_id>/', views.category_products, name='category_products'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('checkout/', views.checkout, name='checkout'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('update-order-status/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('search-order/', views.search_order, name='search_order'),
    path('manager/orders/', views.manager_orders, name='manager_orders'),
    path('catalog/', views.catalog_view, name='catalog'),
    path('mark-order-paid/<int:order_id>/', views.mark_order_paid, name='mark_order_paid'),
    path('api/product-by-barcode/<str:barcode>/', views.get_product_by_barcode, name='product_by_barcode'),
    path('api/create-order/', views.create_new_order, name='create_order'),
    # AJAX для корзины (без перезагрузки)
    path('cart/add/ajax/<int:product_id>/', views.cart_add_ajax, name='cart_add_ajax'),
    path('cart/update/ajax/<int:product_id>/', views.cart_update_ajax, name='cart_update_ajax'),
    path('cart/get-count/', views.cart_get_count, name='cart_get_count'),
]