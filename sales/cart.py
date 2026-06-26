from decimal import Decimal
from django.conf import settings
from django.shortcuts import get_object_or_404
from .models import Product, Cart, CartItem

class CartManager:
    """
    Класс для управления корзиной
    Поддерживает как сессии (для неавторизованных), так и БД (для авторизованных)
    """
    
    def __init__(self, request):
        """
        Инициализация корзины
        """
        self.request = request
        self.session = request.session
        
        # Если пользователь авторизован - работаем с БД
        if request.user.is_authenticated:
            self.user = request.user
            self._get_or_create_db_cart()
        else:
            # Если не авторизован - работаем с сессией
            self.user = None
            self._get_or_create_session_cart()
    
    def _get_or_create_db_cart(self):
        """Получить или создать корзину в БД для авторизованного пользователя"""
        self.cart, created = Cart.objects.get_or_create(user=self.user)
        
        # Если в сессии были товары - переносим их в БД
        if 'cart' in self.session:
            self._merge_session_to_db()
    
    def _get_or_create_session_cart(self):
        """Получить или создать корзину в сессии"""
        if 'cart' not in self.session:
            self.session['cart'] = {}
        self.cart_dict = self.session['cart']
    
    def _merge_session_to_db(self):
        """Перенос товаров из сессии в БД при входе пользователя"""
        session_cart = self.session.get('cart', {})
        
        for product_id, item_data in session_cart.items():
            product = get_object_or_404(Product, id=product_id)
            
            # Проверяем, есть ли уже такой товар в корзине БД
            cart_item, created = CartItem.objects.get_or_create(
                cart=self.cart,
                product=product,
                defaults={'quantity': item_data['quantity']}
            )
            
            # Если товар уже был - добавляем количество
            if not created:
                cart_item.quantity += item_data['quantity']
                cart_item.save()
        
        # Очищаем корзину в сессии
        del self.session['cart']
        self.session.modified = True
    
    def add(self, product, quantity=1, update_quantity=False):
        """
        Добавить товар в корзину
        update_quantity=True - заменить количество, False - добавить к существующему
        """
        if self.user:
            # Для авторизованных - работа с БД
            cart_item, created = CartItem.objects.get_or_create(
                cart=self.cart,
                product=product
            )
            
            if update_quantity:
                cart_item.quantity = quantity
            else:
                cart_item.quantity += quantity
            
            cart_item.save()
        else:
            # Для неавторизованных - работа с сессией
            product_id = str(product.id)
            
            if product_id not in self.cart_dict:
                self.cart_dict[product_id] = {
                    'quantity': 0,
                    'price': str(product.price)
                }
            
            if update_quantity:
                self.cart_dict[product_id]['quantity'] = quantity
            else:
                self.cart_dict[product_id]['quantity'] += quantity
            
            self.save()
    
    def update_quantity(self, product, quantity):
        """
        ОБНОВЛЕНИЕ КОЛИЧЕСТВА КОНКРЕТНОГО ТОВАРА (НОВЫЙ МЕТОД)
        Если quantity = 0 или меньше - товар удаляется
        """
        if quantity <= 0:
            self.remove(product)
            return
        
        if self.user:
            # Для авторизованных - работа с БД
            cart_item = CartItem.objects.get(cart=self.cart, product=product)
            cart_item.quantity = quantity
            cart_item.save()
        else:
            # Для неавторизованных - работа с сессией
            product_id = str(product.id)
            if product_id in self.cart_dict:
                self.cart_dict[product_id]['quantity'] = quantity
                self.save()
    
    def remove(self, product):
        """Удалить товар из корзины"""
        if self.user:
            CartItem.objects.filter(cart=self.cart, product=product).delete()
        else:
            product_id = str(product.id)
            if product_id in self.cart_dict:
                del self.cart_dict[product_id]
                self.save()
    
    def clear(self):
        """Очистить корзину"""
        if self.user:
            self.cart.items.all().delete()
        else:
            self.session['cart'] = {}
            self.session.modified = True
    
    def save(self):
        """Сохранить изменения в сессии"""
        self.session.modified = True
    
    def get_items(self):
        """Получить все товары в корзине"""
        items = []
        
        if self.user:
            # Из БД
            db_items = self.cart.items.select_related('product').all()
            for item in db_items:
                items.append({
                    'product': item.product,
                    'quantity': item.quantity,
                    'total_price': item.get_cost()
                })
        else:
            # Из сессии
            for product_id, item_data in self.cart_dict.items():
                try:
                    product = Product.objects.get(id=product_id)
                    items.append({
                        'product': product,
                        'quantity': item_data['quantity'],
                        'total_price': Decimal(item_data['price']) * item_data['quantity']
                    })
                except Product.DoesNotExist:
                    # Если товар удалили - убираем из корзины
                    continue
        
        return items
    
    def get_total_price(self):
        """Общая стоимость корзины"""
        total = 0
        for item in self.get_items():
            total += item['total_price']
        return total
    
    def get_total_quantity(self):
        """Общее количество товаров"""
        total = 0
        for item in self.get_items():
            total += item['quantity']
        return total
    
    def __len__(self):
        """Количество уникальных товаров"""
        if self.user:
            return self.cart.items.count()
        else:
            return len(self.cart_dict)