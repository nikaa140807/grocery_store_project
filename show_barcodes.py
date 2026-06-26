import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'grocery_store_project.settings')
django.setup()
from sales.models import Product
for p in Product.objects.all():
    print(f"{p.id}: {p.name} - {p.barcode}")