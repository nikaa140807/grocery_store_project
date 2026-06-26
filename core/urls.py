from django.urls import path
from . import views

urlpatterns = [
    # Страница товара (с отзывами)
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    
    # Добавление отзыва (AJAX)
    path('product/<int:product_id>/add_review/', views.add_review, name='add_review'),
]