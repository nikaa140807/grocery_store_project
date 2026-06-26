from .cart import CartManager

def cart(request):
    """
    Контекстный процессор - добавляет корзину во все шаблоны
    """
    return {'cart': CartManager(request)}