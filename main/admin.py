from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.utils import timezone
from .models import Product, BlogPost, Order, UserProfile, Refund, LoginLog, StockAlert

class RefundsInline(admin.StackedInline):
    model = Refund
    extra = 0
    fields = ['product', 'quantity', 'reason', 'status', 'created_at', 'approved_at']

class OrdersInline(admin.TabularInline):
    model = Order
    extra = 0
    fields = ['total', 'status', 'created_at']
    readonly_fields = ['total', 'status', 'created_at']

class LoginLogsInline(admin.TabularInline):
    model = LoginLog
    extra = 0
    fields = ['login_time', 'ip_address']
    readonly_fields = ['login_time', 'ip_address']

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'

class CustomUserAdmin(UserAdmin):
    inlines = (UserProfileInline, OrdersInline, LoginLogsInline)
    list_display = ['username', 'email', 'date_joined', 'last_login', 'is_active', 'order_count']
    search_fields = ['username', 'email', 'first_name', 'last_name']

    def order_count(self, obj):
        return Order.objects.filter(user=obj).count()
    order_count.short_description = 'Total Orders'

# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'contact_number']
    search_fields = ['user__username', 'contact_number']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'quantity', 'stock_status', 'created_at']
    search_fields = ['name', 'description']
    list_filter = ['created_at']
    list_editable = ['quantity']
    readonly_fields = ['stock_status']
    actions = ['restock_low_stock']

    def stock_status(self, obj):
        if obj.is_out_of_stock:
            return format_html('<span style="color: red; font-weight: bold;">Out of Stock</span>')
        elif obj.is_low_stock:
            return format_html('<span style="color: orange; font-weight: bold;">Low Stock (Alert)</span>')
        else:
            return format_html('<span style="color: green;">In Stock</span>')
    stock_status.short_description = 'Stock Alert'

    def restock_low_stock(self, request, queryset):
        updated = 0
        for obj in queryset:
            if obj.is_low_stock:
                obj.quantity += 10  # Add 10 units
                obj.save()
                updated += 1
        self.message_user(request, f'{updated} low-stock products restocked with 10 units each.')
    restock_low_stock.short_description = 'Restock low-stock products (add 10 units)'

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_at', 'author']
    search_fields = ['title', 'content']
    list_filter = ['created_at', 'author']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user_info', 'cart_items_display', 'total', 'status', 'created_at', 'proof_image']
    list_filter = ['status', 'created_at', 'user']
    search_fields = ['id', 'user__username', 'user__email']
    readonly_fields = ['id', 'user', 'cart_data', 'total', 'created_at', 'cart_items_readonly', 'user_details']
    list_editable = ['status']
    actions = ['mark_completed', 'mark_refunded']
    inlines = [RefundsInline]

    def mark_completed(self, request, queryset):
        updated = queryset.update(status='Completed')
        self.message_user(request, f'{updated} orders marked as completed.')
    mark_completed.short_description = 'Mark selected orders as completed'

    def mark_refunded(self, request, queryset):
        updated = queryset.update(status='Refunded')
        self.message_user(request, f'{updated} orders marked as refunded.')
    mark_refunded.short_description = 'Mark selected orders as refunded'

    def user_info(self, obj):
        if obj.user:
            return f"{obj.user.get_full_name()} ({obj.user.username}) - {obj.user.email}"
        return "Anonymous"
    user_info.short_description = "User"

    def user_details(self, obj):
        if obj.user:
            profile = getattr(obj.user, 'userprofile', None)
            contact = profile.contact_number if profile else "N/A"
            return f"Name: {obj.user.get_full_name()}\nEmail: {obj.user.email}\nContact: {contact}\nRegistered: {obj.user.date_joined}"
        return "Anonymous"
    user_details.short_description = "User Details"

    def cart_items_display(self, obj):
        items = []
        for product_id, quantity in obj.cart_data.items():
            product = obj.get_product(product_id)
            if product:
                items.append(f"{product.name} x{quantity} @ ₹{product.price}")
        return "; ".join(items) if items else "No items"
    cart_items_display.short_description = "Cart Items"

    def cart_items_readonly(self, obj):
        items = []
        total = 0
        for product_id, quantity in obj.cart_data.items():
            product = obj.get_product(product_id)
            if product:
                subtotal = product.price * quantity
                total += subtotal
                items.append(f"{product.name} - Qty: {quantity}, Price: ₹{product.price}, Subtotal: ₹{subtotal}")
        items.append(f"Total: ₹{total}")
        return "\n".join(items)
    cart_items_readonly.short_description = "Cart Items Details"


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ['order', 'product_name', 'quantity', 'status', 'reason', 'created_at', 'approved_at']
    list_filter = ['status', 'created_at']
    search_fields = ['order__id', 'reason']
    actions = ['approve_refunds', 'reject_refunds']

    def product_name(self, obj):
        product = obj.get_product()
        return product.name if product else "Product not found"
    product_name.short_description = 'Product'

    def approve_refunds(self, request, queryset):
        updated = queryset.update(status='Approved', approved_at=timezone.now())
        self.message_user(request, f'{updated} refunds approved.')
    approve_refunds.short_description = 'Approve selected refunds'

    def reject_refunds(self, request, queryset):
        updated = queryset.update(status='Rejected', rejected_at=timezone.now())
        self.message_user(request, f'{updated} refunds rejected.')
    reject_refunds.short_description = 'Reject selected refunds'


@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ['product', 'message', 'created_at']
    search_fields = ['product__name', 'message']
    list_filter = ['created_at']
    date_hierarchy = 'created_at'


@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'login_time', 'ip_address']
    list_filter = ['login_time']
    search_fields = ['user__username', 'ip_address']
    date_hierarchy = 'login_time'
