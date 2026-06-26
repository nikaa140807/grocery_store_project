from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Count
from django.conf import settings
from django.urls import reverse

# ========== КАТЕГОРИЯ ==========
class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL')
    
    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('category_products', args=[self.id])

# ========== ТОВАР ==========
class Product(models.Model):
    name = models.CharField(
        max_length=200, 
        verbose_name='Название'
    )
    slug = models.SlugField(
        unique=True, 
        verbose_name='URL'
    )
    category = models.ForeignKey(
        'Category',
        on_delete=models.CASCADE,
        verbose_name='Категория'
    )
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name='Цена'
    )
    barcode = models.CharField(max_length=50, blank=True, null=True, verbose_name='Штрих-код')
    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )
    image = models.ImageField(
        upload_to='products/', 
        blank=True, 
        null=True,
        verbose_name='Изображение'
    )
    stock = models.PositiveIntegerField(
        default=0,
        verbose_name='В наличии'
    )
    created = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    updated = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )
    
    # Поля для закупок (добавлены)
    min_stock = models.PositiveIntegerField(
        default=5,
        verbose_name='Минимальный остаток'
    )
    supplier = models.CharField(
        max_length=100, 
        blank=True,
        verbose_name='Поставщик'
    )
    delivery_days = models.PositiveIntegerField(
        default=2,
        verbose_name='Дней доставки'
    )
    
    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('product_detail', args=[self.id])
    
    # ===== МЕТОДЫ ДЛЯ АНАЛИТИКИ И ЗАКУПОК =====
    
    def get_daily_avg_sales(self, days=7):
        """Средние продажи в день за последние N дней"""
        from django.db.models import Sum
        
        date_from = timezone.now() - timedelta(days=days)
        
        # Учитываем разные варианты статуса "доставлен"
        sold = OrderItem.objects.filter(
            product=self,
            order__created_at__gte=date_from,
            order__status__in=['delivered', 'Доставлен', 'ДОСТАВЛЕН']
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        return round(sold / days, 1) if days > 0 else 0
    
    def get_daily_avg_sales_all(self):
        """Средние продажи за все время"""
        total_days = (timezone.now() - self.created).days or 1
        
        total_sold = OrderItem.objects.filter(
            product=self,
            order__status__in=['delivered', 'Доставлен', 'ДОСТАВЛЕН']
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        return round(total_sold / total_days, 1)
    
    def days_until_out(self):
        """Через сколько дней закончится товар при текущем темпе продаж"""
        daily = self.get_daily_avg_sales()
        if daily <= 0:
            return 999  # Не продается или нет данных
        return int(self.stock / daily)
    
    def needs_reorder(self):
        """Нужно ли заказывать товар"""
        return self.stock <= self.min_stock
    
    def recommended_order_quantity(self):
        """Рекомендуемое количество для заказа"""
        daily = self.get_daily_avg_sales()
        
        if daily <= 0:
            # Если товар не продается, заказываем минимальный запас
            return self.min_stock * 2
        
        # Заказываем с запасом на доставку + 7 дней продаж
        return int(daily * (self.delivery_days + 7))
    
    def get_sales_last_week(self):
        """Продажи за последнюю неделю"""
        week_ago = timezone.now() - timedelta(days=7)
        return OrderItem.objects.filter(
            product=self,
            order__created_at__gte=week_ago,
            order__status__in=['delivered', 'Доставлен', 'ДОСТАВЛЕН']
        ).aggregate(total=Sum('quantity'))['total'] or 0
    
    def get_sales_last_month(self):
        """Продажи за последний месяц"""
        month_ago = timezone.now() - timedelta(days=30)
        return OrderItem.objects.filter(
            product=self,
            order__created_at__gte=month_ago,
            order__status__in=['delivered', 'Доставлен', 'ДОСТАВЛЕН']
        ).aggregate(total=Sum('quantity'))['total'] or 0
    
    def get_revenue(self, days=30):
        """Выручка от товара за период"""
        date_from = timezone.now() - timedelta(days=days)
        items = OrderItem.objects.filter(
            product=self,
            order__created_at__gte=date_from,
            order__status__in=['delivered', 'Доставлен', 'ДОСТАВЛЕН']
        )
        return sum(item.price * item.quantity for item in items)

# ========== КОРЗИНА ==========
class Cart(models.Model):
    """Корзина пользователя"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name="Пользователь"
    )
    session_key = models.CharField(
        max_length=40, 
        blank=True, 
        null=True,
        verbose_name="Ключ сессии"
    )
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="Дата создания"
    )
    updated_at = models.DateTimeField(
        auto_now=True, 
        verbose_name="Дата обновления"
    )
    
    class Meta:
        verbose_name = "Корзина"
        verbose_name_plural = "Корзины"
    
    def __str__(self):
        if self.user:
            return f"Корзина {self.user.username}"
        return f"Корзина (сессия: {self.session_key})"
    
    def get_total_price(self):
        return sum(item.get_cost() for item in self.items.all())
    
    def get_total_quantity(self):
        return sum(item.quantity for item in self.items.all())

# ========== ТОВАР В КОРЗИНЕ ==========
class CartItem(models.Model):
    """Товар в корзине"""
    cart = models.ForeignKey(
        'Cart',
        on_delete=models.CASCADE, 
        related_name='items',
        verbose_name="Корзина"
    )
    product = models.ForeignKey(
        'Product',
        on_delete=models.CASCADE,
        verbose_name="Товар"
    )
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name="Количество"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления"
    )
    
    class Meta:
        verbose_name = "Товар в корзине"
        verbose_name_plural = "Товары в корзине"
        unique_together = ('cart', 'product')
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    def get_cost(self):
        return self.product.price * self.quantity

# ========== ЗАКАЗ ==========
class Order(models.Model):
    """Заказ"""
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В обработке'),
        ('shipped', 'Отправлен'),
        ('delivered', 'Доставлен'),
        ('cancelled', 'Отменён'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Покупатель'
    )
    first_name = models.CharField(max_length=50, verbose_name='Имя')
    last_name = models.CharField(max_length=50, verbose_name='Фамилия')
    email = models.EmailField(verbose_name='Email')
    phone = models.CharField(max_length=20, verbose_name='Телефон')
    address = models.TextField(verbose_name='Адрес доставки')
    city = models.CharField(max_length=100, verbose_name='Город')
    postal_code = models.CharField(max_length=20, verbose_name='Почтовый индекс')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата заказа')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name='Статус')
    
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Общая сумма')
    
    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']
    
    def __str__(self):
        return f'Заказ #{self.id} - {self.first_name} {self.last_name}'

# ========== ТОВАР В ЗАКАЗЕ ==========
class OrderItem(models.Model):
    """Товар в заказе"""
    order = models.ForeignKey(
        'Order', 
        related_name='items', 
        on_delete=models.CASCADE, 
        verbose_name='Заказ'
    )
    product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL, 
        null=True, 
        verbose_name='Товар'
    )
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        verbose_name='Цена'
    )
    quantity = models.PositiveIntegerField(
        default=1, 
        verbose_name='Количество'
    )
    
    class Meta:
        verbose_name = 'Товар в заказе'
        verbose_name_plural = 'Товары в заказе'
    
    def get_cost(self):
        return self.price * self.quantity
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
class Review(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='reviews', verbose_name='Товар')
    user_name = models.CharField(max_length=100, verbose_name='Имя пользователя')
    rating = models.IntegerField(choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5')], verbose_name='Оценка')
    text = models.TextField(verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    def __str__(self):
        return f'{self.user_name} - {self.product.name} - {self.rating}★'
    
    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']