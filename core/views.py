from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
import json

from .models import Category, Product, Review


def home(request):
    """Главная страница"""
    products = Product.objects.all()[:8]  # Последние 8 товаров
    categories = Category.objects.all()
    return render(request, 'home.html', {
        'products': products,
        'categories': categories
    })


def catalog(request):
    """Каталог всех товаров"""
    products = Product.objects.all()
    categories = Category.objects.all()
    return render(request, 'catalog.html', {
        'products': products,
        'categories': categories
    })


def category_products(request, category_id):
    """Товары по категории"""
    category = get_object_or_404(Category, id=category_id)
    products = Product.objects.filter(category=category)
    return render(request, 'category_products.html', {
        'category': category,
        'products': products
    })


def product_detail(request, product_id):
    """Страница товара с отзывами"""
    product = get_object_or_404(Product, id=product_id)
    reviews = Review.objects.filter(product=product)
    
    # Расчёт среднего рейтинга
    avg_rating = reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0
    
    return render(request, 'product_detail.html', {
        'product': product,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'reviews_count': reviews.count(),
    })


def add_review(request, product_id):
    """Добавление отзыва (AJAX)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product = get_object_or_404(Product, id=product_id)
            
            Review.objects.create(
                product=product,
                user_name=data['user_name'],
                rating=data['rating'],
                text=data['text']
            )
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Метод не разрешён'})


def cart_add(request, product_id):
    """Добавление товара в корзину"""
    # Здесь твоя логика корзины (если есть)
    # Пока просто перенаправляем обратно
    return redirect('product_detail', product_id=product_id)


def search_results(request):
    """Поиск товаров"""
    query = request.GET.get('q', '')
    if query:
        products = Product.objects.filter(name__icontains=query)
    else:
        products = Product.objects.none()
    return render(request, 'search_results.html', {
        'products': products,
        'query': query
    })


def cart(request):
    """Страница корзины"""
    return render(request, 'cart.html')


def checkout(request):
    """Оформление заказа"""
    return render(request, 'checkout.html')


def dashboard(request):
    """Личный кабинет"""
    return render(request, 'dashboard.html')


def login_view(request):
    """Страница входа"""
    return render(request, 'login.html')


def register_view(request):
    """Страница регистрации"""
    return render(request, 'register.html')


# Добавляем импорт models в начале файла (если забыли)
from django.db import models