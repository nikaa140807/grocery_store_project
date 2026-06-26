from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.http import JsonResponse
from django.db.models import Q, Sum, Count
from django.contrib.auth import get_user_model
from datetime import datetime, timedelta
from .models import Product, Category, Order, OrderItem
from .cart import CartManager
from django.views.decorators.csrf import csrf_exempt
import json
from django.db import models

@csrf_exempt
def create_new_order(request):
    """Создание нового заказа"""
    if request.method == 'POST':
        try:
            # Создаем новый заказ со статусом "new"
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                first_name='Новый покупатель',
                last_name='',
                email='',
                phone='',
                address='',
                city='',
                postal_code='',
                total_price=0,
                status='new'
            )
            
            return JsonResponse({
                'success': True,
                'order_id': order.id,
                'message': f'Заказ #{order.id} создан'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            })
    return JsonResponse({'success': False, 'message': 'Метод не поддерживается'})

# ========== ГЛАВНАЯ СТРАНИЦА ==========
def home(request):
    """Главная страница с разделением по ролям"""
    
    User = get_user_model()
    
    if request.user.is_authenticated:
        # 👑 АДМИН - суперпользователь
        if request.user.is_superuser:
            today = datetime.now().date()
            today_orders = Order.objects.filter(created_at__date=today).count()
            today_revenue = Order.objects.filter(created_at__date=today).aggregate(Sum('total_price'))['total_price__sum'] or 0
            
            total_orders = Order.objects.count()
            total_products = Product.objects.count()
            total_users = User.objects.count()
            total_revenue = Order.objects.aggregate(Sum('total_price'))['total_price__sum'] or 0
            
            recent_orders = Order.objects.order_by('-created_at')[:10]
            low_stock_products = Product.objects.filter(stock__lt=10)[:10]
            
            orders_by_status = {
                'new': Order.objects.filter(status='new').count(),
                'processing': Order.objects.filter(status='processing').count(),
                'delivered': Order.objects.filter(status='delivered').count(),
                'cancelled': Order.objects.filter(status='cancelled').count(),
            }
            
            last_7_days = []
            for i in range(6, -1, -1):
                date = today - timedelta(days=i)
                count = Order.objects.filter(created_at__date=date).count()
                last_7_days.append({
                    'date': date.strftime('%d.%m'),
                    'count': count
                })
            
            categories_stats = []
            for category in Category.objects.all():
                count = Product.objects.filter(category=category).count()
                categories_stats.append({
                    'name': category.name,
                    'count': count
                })
            
            return render(request, 'dashboard_admin.html', {
                'today_orders': today_orders,
                'today_revenue': today_revenue,
                'total_orders': total_orders,
                'total_products': total_products,
                'total_users': total_users,
                'total_revenue': total_revenue,
                'recent_orders': recent_orders,
                'low_stock_products': low_stock_products,
                'orders_by_status': orders_by_status,
                'last_7_days': last_7_days,
                'categories_stats': categories_stats,
                'role': 'admin',
            })
        
        # 🧑‍💼 МЕНЕДЖЕР - состоит в группе "Managers"
        elif request.user.groups.filter(name='Managers').exists():
            today = datetime.now().date()
            today_orders = Order.objects.filter(created_at__date=today).count()
            today_revenue = Order.objects.filter(created_at__date=today).aggregate(Sum('total_price'))['total_price__sum'] or 0
            total_products = Product.objects.count()
            recent_orders = Order.objects.order_by('-created_at')[:15]
            low_stock_products = Product.objects.filter(stock__lt=10)[:15]
            
            # ===== РЕКОМЕНДАЦИИ ПО ЗАКУПКЕ =====
            purchase_recommendations = []
            all_products = Product.objects.filter(stock__gt=0)
            
            for product in all_products:
                daily_avg = product.get_daily_avg_sales(days=30)
                days_left = product.days_until_out()
                
                recommend = False
                priority = 'medium'
                
                # Критерии для рекомендации
                if daily_avg > 0 and days_left < 14:
                    recommend = True
                    priority = 'high' if days_left < 5 else 'medium'
                elif product.stock < 10:
                    recommend = True
                    priority = 'high' if product.stock < 5 else 'medium'
                    # Для демо подставляем значения
                    daily_avg = daily_avg or 1
                    days_left = product.stock
                
                if recommend:
                    if daily_avg > 0:
                        recommended_qty = int(daily_avg * 14)
                    else:
                        recommended_qty = product.stock * 2
                    
                    purchase_recommendations.append({
                        'product': product,
                        'daily_avg': round(daily_avg, 1),
                        'days_left': days_left if days_left < 999 else '—',
                        'current_stock': product.stock,
                        'recommended': recommended_qty,
                        'priority': priority,
                        'needs_reorder': product.needs_reorder() if hasattr(product, 'needs_reorder') else (product.stock < 10)
                    })
            
            # Сортировка: сначала срочные
            purchase_recommendations.sort(key=lambda x: (x['priority'] != 'high', x['days_left'] if isinstance(x['days_left'], int) else 999))
            
            categories_stats = []
            for category in Category.objects.all():
                count = Product.objects.filter(category=category).count()
                categories_stats.append({
                    'name': category.name,
                    'count': count
                })
            
            return render(request, 'dashboard_manager.html', {
                'today_orders': today_orders,
                'today_revenue': today_revenue,
                'total_products': total_products,
                'recent_orders': recent_orders,
                'low_stock_products': low_stock_products,
                'purchase_recommendations': purchase_recommendations[:8],
                'categories_stats': categories_stats,
                'role': 'manager',
            })
        
        # 💰 КАССИР - состоит в группе "Cashiers" (ИСПРАВЛЕНО!)
        elif request.user.groups.filter(name='Cashiers').exists():
            today = datetime.now().date()
            
            # Все заказы, ожидающие оплаты (статус 'new')
            waiting_orders = Order.objects.filter(status='new').order_by('-created_at')
            
            # Заказы за сегодня (для истории)
            today_orders = Order.objects.filter(created_at__date=today).order_by('-created_at')
            
            return render(request, 'dashboard_cashier.html', {
                'waiting_orders': waiting_orders,
                'today_orders': today_orders,
                'role': 'cashier',
            })
        
        # 👤 ОБЫЧНЫЙ ПОЛЬЗОВАТЕЛЬ
        else:
            products = Product.objects.all()
            categories = Category.objects.all()
            sort = request.GET.get('sort', 'name')
            if sort == 'price_asc':
                products = products.order_by('price')
            elif sort == 'price_desc':
                products = products.order_by('-price')
            elif sort == 'name':
                products = products.order_by('name')
            
            paginator = Paginator(products, 12)
            page_number = request.GET.get('page')
            page_products = paginator.get_page(page_number)
            
            return render(request, 'home.html', {
                'products': page_products,
                'categories': categories,
                'sort': sort,
            })
    
    # 👤 НЕАВТОРИЗОВАННЫЙ
    products = Product.objects.all()
    categories = Category.objects.all()
    sort = request.GET.get('sort', 'name')
    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_products = paginator.get_page(page_number)
    
    return render(request, 'home.html', {
        'products': page_products,
        'categories': categories,
        'sort': sort,
    })


@login_required
def manager_orders(request):
    if not request.user.groups.filter(name='Managers').exists() and not request.user.is_superuser:
        messages.error(request, 'У вас нет доступа')
        return redirect('home')
    orders = Order.objects.all().order_by('-created_at')
    return render(request, 'manager_orders.html', {'orders': orders})


# ========== КАТАЛОГ ПО КАТЕГОРИЯМ ==========
def category_products(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    products = Product.objects.filter(category=category)
    return render(request, 'category_products.html', {
        'category': category,
        'products': products
    })


# ========== ДЕТАЛЬНАЯ СТРАНИЦА ТОВАРА ==========
def product_detail(request, product_id):
    from .models import Product, Review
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
    from .models import Product, Review
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product = Product.objects.get(id=product_id)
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

# ========== РАБОТА С КОРЗИНОЙ ==========
def cart_add(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        cart = CartManager(request)
        quantity = int(request.POST.get('quantity', 1))
        cart.add(product, quantity)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Товар "{product.name}" добавлен в корзину',
                'cart_total': cart.get_total_quantity()
            })
        
        messages.success(request, f'Товар "{product.name}" добавлен в корзину')
        return redirect(request.META.get('HTTP_REFERER', 'home'))
    return redirect('home')


def cart_remove(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = CartManager(request)
    cart.remove(product)
    messages.info(request, f'Товар "{product.name}" удален из корзины')
    return redirect('cart_detail')


def cart_update(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = CartManager(request)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(product, quantity, update_quantity=True)
    messages.success(request, 'Количество обновлено')
    return redirect('cart_detail')


def cart_detail(request):
    cart = CartManager(request)
    items = cart.get_items()
    total_price = cart.get_total_price()
    total_quantity = cart.get_total_quantity()
    return render(request, 'cart.html', {
        'items': items,
        'total_price': total_price,
        'total_quantity': total_quantity
    })


def cart_clear(request):
    cart = CartManager(request)
    cart.clear()
    messages.info(request, 'Корзина очищена')
    return redirect('cart_detail')


# ========== АУТЕНТИФИКАЦИЯ ==========
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешна!')
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, {username}!')
                return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


def user_logout(request):
    logout(request)
    messages.info(request, 'Вы вышли из системы')
    return redirect('home')


# ========== ОФОРМЛЕНИЕ ЗАКАЗА ==========
@login_required
def checkout(request):
    cart = CartManager(request)
    
    if len(cart) == 0:
        messages.warning(request, 'Корзина пуста')
        return redirect('home')
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        city = request.POST.get('city')
        postal_code = request.POST.get('postal_code')
        
        for item in cart.get_items():
            if item['product'].stock < item['quantity']:
                messages.error(request, f'Товара "{item["product"].name}" осталось только {item["product"].stock} шт. Уберите лишнее.')
                return redirect('cart_detail')
        
        order = Order.objects.create(
            user=request.user,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
            city=city,
            postal_code=postal_code,
            total_price=cart.get_total_price(),
            status='new'
        )
        
        for item in cart.get_items():
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                price=item['product'].price,
                quantity=item['quantity']
            )
            product = item['product']
            product.stock -= item['quantity']
            product.save()
        
        cart.clear()
        messages.success(request, f'Заказ #{order.id} успешно оформлен!')
        return redirect('order_detail', order_id=order.id)
    
    return render(request, 'checkout.html', {
        'items': cart.get_items(),
        'total_price': cart.get_total_price(),
        'total_quantity': cart.get_total_quantity()
    })


# ========== ДЕТАЛИ ЗАКАЗА ==========
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if order.user != request.user and not request.user.is_staff:
        messages.error(request, 'У вас нет прав для просмотра этого заказа')
        return redirect('home')
    return render(request, 'order_detail.html', {'order': order})


# ========== ПОИСК ==========
def search(request):
    query = request.GET.get('q', '')
    products = Product.objects.all()
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        ).distinct()
    
    sort = request.GET.get('sort', 'name')
    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    
    return render(request, 'search_results.html', {
        'products': products,
        'query': query,
        'count': products.count(),
        'sort': sort
    })


# ========== ОБНОВЛЕНИЕ СТАТУСА ЗАКАЗА ==========
def update_order_status(request, order_id):
    if request.method == 'POST' and request.user.is_authenticated:
        order = get_object_or_404(Order, id=order_id)
        new_status = request.POST.get('status')
        if new_status in ['new', 'processing', 'delivered', 'cancelled']:
            order.status = new_status
            order.save()
            messages.success(request, f'Статус заказа #{order_id} обновлен')
    return redirect(request.META.get('HTTP_REFERER', 'home'))


# ========== API ДЛЯ КАССИРА ==========
def api_order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    items = OrderItem.objects.filter(order=order).values('product__name', 'quantity', 'price')
    return JsonResponse({
        'id': order.id,
        'total_price': str(order.total_price),
        'items': list(items),
        'status': order.status
    })


def mark_order_paid(request, order_id):
    """Отметить заказ как оплаченный"""
    if request.method == 'POST':
        try:
            order = get_object_or_404(Order, id=order_id)
            # Меняем статус на "в обработке" (после оплаты)
            order.status = 'processing'
            order.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    return JsonResponse({'success': False, 'error': 'Метод не поддерживается'}, status=400)


def search_order(request):
    order_id = request.GET.get('order_id')
    phone = request.GET.get('phone')
    orders = Order.objects.all()
    if order_id:
        orders = orders.filter(id=order_id)
    if phone:
        orders = orders.filter(phone__icontains=phone)
    return render(request, 'search_order_results.html', {
        'orders': orders,
        'query': order_id or phone
    })


def catalog_view(request):
    """Каталог товаров для всех пользователей (без ролей)"""
    products = Product.objects.all()
    categories = Category.objects.all()
    
    # Сортировка
    sort = request.GET.get('sort', 'name')
    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    
    # Пагинация
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_products = paginator.get_page(page_number)
    
    return render(request, 'catalog.html', {
        'products': page_products,
        'categories': categories,
        'sort': sort,
    })


def get_product_by_barcode(request, barcode):
    """Поиск товара по штрих-коду"""
    try:
        product = Product.objects.get(barcode=barcode)
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'price': str(product.price),
                'category': product.category.name
            }
        })
    except Product.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Товар с таким штрих-кодом не найден'
        })