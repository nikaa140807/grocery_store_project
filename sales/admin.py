from django.contrib import admin
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import path
from django.template.response import TemplateResponse
from .models import Category, Product, Cart, CartItem, Order, OrderItem
from .models import Review
from django import forms
from django.core.exceptions import ValidationError

# ========== ФОРМА ДЛЯ ТОВАРА ==========
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
    
    def clean_barcode(self):
        barcode = self.cleaned_data.get('barcode')
        if barcode:
            if Product.objects.filter(barcode=barcode).exists():
                raise ValidationError('❌ Такой штрих-код уже есть!')
        return barcode


# ========== КАТЕГОРИИ ==========
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)


# ========== ТОВАРЫ ==========
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm
    list_display = ['name', 'category', 'price', 'stock']
    list_filter = ['category']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    change_list_template = "admin/sales/product/change_list.html"
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)
    
    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('add-stock/', self.admin_site.admin_view(self.add_stock_view), name='sales_product_add_stock'),
        ]
        return my_urls + urls
    
    def add_stock_view(self, request):
        """Страница с формой для добавления товара"""
        context = {
            **self.admin_site.each_context(request),
            'title': 'Пополнить склад',
            'products': Product.objects.all().order_by('name'),
            'opts': self.model._meta,
        }
        
        if request.method == 'POST':
            product_ids = request.POST.getlist('products')
            quantity = int(request.POST.get('quantity', 0))
            
            if quantity <= 0:
                self.message_user(request, "❌ Количество должно быть больше 0", level='ERROR')
                return redirect('..')
            
            if not product_ids:
                self.message_user(request, "❌ Выберите хотя бы один товар", level='ERROR')
                return redirect('..')
            
            count = 0
            for product_id in product_ids:
                try:
                    product = Product.objects.get(id=product_id)
                    product.stock += quantity
                    product.save()
                    count += 1
                except Product.DoesNotExist:
                    pass
            
            self.message_user(
                request, 
                f"✅ Склад пополнен для {count} товаров (+{quantity} к каждому)",
                level='SUCCESS'
            )
            return redirect('..')

        return TemplateResponse(request, "admin/sales/product/add_stock.html", context)


# ========== КОРЗИНЫ ==========
@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session_key', 'created_at', 'get_total_price']
    list_filter = ['created_at']
    search_fields = ['user__username', 'session_key']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)


# ========== ПОЗИЦИИ КОРЗИНЫ ==========
@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'get_cost']
    list_filter = ['cart']
    search_fields = ['product__name']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)


# ========== ЗАКАЗЫ ==========
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'first_name', 'last_name', 'total_price', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['first_name', 'last_name', 'email']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['mark_as_processed', 'mark_as_delivered', 'mark_as_cancelled']
    
    def mark_as_processed(self, request, queryset):
        queryset.update(status='processing')
        self.message_user(request, f"✅ {queryset.count()} заказов переведены в статус 'В обработке'")
    mark_as_processed.short_description = "📦 Отметить как 'В обработке'"
    
    def mark_as_delivered(self, request, queryset):
        queryset.update(status='delivered')
        self.message_user(request, f"✅ {queryset.count()} заказов отмечены как доставленные")
    mark_as_delivered.short_description = "✅ Отметить как 'Доставлен'"
    
    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='cancelled')
        self.message_user(request, f"✅ {queryset.count()} заказов отменены")
    mark_as_cancelled.short_description = "❌ Отметить как 'Отменён'"
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Кассир видит только заказы со статусом 'new'
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.filter(status='new')
        return qs


# ========== ПОЗИЦИИ ЗАКАЗА ==========
@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'price', 'quantity']
    search_fields = ['product__name']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)


# ========== ОТЗЫВЫ ==========
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user_name', 'product', 'rating', 'created_at']
    list_filter = ['product', 'rating']
    search_fields = ['user_name', 'text']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.groups.filter(name='Cashiers').exists():
            return qs.none()
        return qs
    
    def has_view_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_view_permission(request, obj)
    
    def has_change_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        if request.user.groups.filter(name='Cashiers').exists():
            return False
        return super().has_add_permission(request)


# ========== ОТДЕЛЬНАЯ АДМИН-ПАНЕЛЬ ДЛЯ КАССИРА ==========

class CashierAdminSite(admin.AdminSite):
    """Отдельная админ-панель для кассира с ограниченным доступом"""
    site_header = 'Панель кассира'
    site_title = 'Касса'
    index_title = 'Добро пожаловать в панель кассира'


# Создаём экземпляр отдельной админ-панели для кассира
cashier_admin_site = CashierAdminSite(name='cashier')


# Регистрируем для кассира только заказы
@admin.register(Order, site=cashier_admin_site)
class CashierOrderAdmin(admin.ModelAdmin):
    """Только заказы со статусом 'new' и только для просмотра"""
    list_display = ('id', 'first_name', 'last_name', 'total_price', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('first_name', 'last_name', 'email', 'phone')
    
    def get_queryset(self, request):
        """Кассир видит только заказы со статусом 'new' (ожидают оплаты)"""
        qs = super().get_queryset(request)
        return qs.filter(status='new')
    
    def has_change_permission(self, request, obj=None):
        """Кассир не может редактировать заказы"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Кассир не может удалять заказы"""
        return False
    
    def has_add_permission(self, request):
        """Кассир не может добавлять заказы"""
        return False
    