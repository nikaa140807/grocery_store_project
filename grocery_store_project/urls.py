from django.contrib import admin
from django.urls import path
from sales import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Админка
    path('admin/', admin.site.urls),

    # Поиск товара
    path('search/', views.search, name='search'),
    
    # Главная
    path('', views.home, name='home'),
    
    # Товары
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('product/<int:product_id>/add_review/', views.add_review, name='add_review'),
    path('category/<int:category_id>/', views.category_products, name='category_products'),
    
    # Корзина
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    
    # Аутентификация
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    # Оформление заказа
    path('checkout/', views.checkout, name='checkout'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),

    # Обновление статуса заказа
    path('update-order-status/<int:order_id>/', views.update_order_status, name='update_order_status'),

    # Поиск заказов
    path('search-order/', views.search_order, name='search_order'),
    
    # Заказы менеджера
    path('manager/orders/', views.manager_orders, name='manager_orders'),
    
    # Кассир 
    path('catalog/', views.catalog_view, name='catalog'),
    
    # Штрих-коды
    path('api/product-by-barcode/<str:barcode>/', views.get_product_by_barcode, name='product_by_barcode'),
    
    # Создание нового заказа
    path('api/create-order/', views.create_new_order, name='create_order'),
    
    # Оплата заказа
    path('mark-order-paid/<int:order_id>/', views.mark_order_paid, name='mark_order_paid'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)