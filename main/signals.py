from django.db.models.signals import post_save, post_init
from django.dispatch import receiver
from django.contrib.auth.signals import user_logged_in
from django.contrib.auth.models import User
from .models import Order, Product, LoginLog, Refund, StockAlert
from django.utils import timezone
from django.conf import settings
from django.contrib.sites.shortcuts import get_current_site
import os

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    ip = request.META.get('REMOTE_ADDR', None)
    user_agent = request.META.get('HTTP_USER_AGENT', None)
    LoginLog.objects.create(
        user=user,
        ip_address=ip,
        user_agent=user_agent
    )

@receiver(post_save, sender=Order)
def deduct_stock_on_order_complete(sender, instance, created, **kwargs):
    if created and instance.status == 'Completed':
        for product_id, quantity in instance.cart_data.items():
            try:
                product = Product.objects.get(id=product_id)
                product.quantity -= quantity
                product.save()
            except Product.DoesNotExist:
                pass

@receiver(post_save, sender=Refund)
def restore_stock_on_refund_approve(sender, instance, created, **kwargs):
    if not created and instance.status == 'Approved' and instance.approved_at is not None:
        try:
            product = instance.product
            product.quantity += instance.quantity
            product.save()
            # Update order status if all refunds approved
            if instance.order.refunds.filter(status='Approved').count() == instance.order.refunds.count():
                instance.order.status = 'Refunded'
                instance.order.save()
        except Product.DoesNotExist:
            pass

@receiver(post_save, sender=Product)
def create_stock_alert(sender, instance, created, **kwargs):
    if not created and instance.quantity == 0:
        StockAlert.objects.get_or_create(
            product=instance,
            defaults={'message': 'Out of stock - restock needed'}
        )
