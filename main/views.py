from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
import os
from .models import Product, BlogPost, Order, Refund
from .forms import ProductForm, BlogPostForm, PaymentProofForm, RefundForm

def home(request):
    if request.GET.get('payment') == 'success':
        cart = request.session.get('cart', {})
        if cart:
            products = Product.objects.filter(id__in=cart.keys())
            total = sum(product.price * cart[str(product.id)] for product in products)
            Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                cart_data=cart,
                total=total,
                status='Completed'  # Assume completed on success
            )
            del request.session['cart']
            messages.success(request, 'Payment successful! Order placed.')
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')

class ProductListView(ListView):
    model = Product
    template_name = 'shop.html'
    context_object_name = 'products'
    paginate_by = 8

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['show_quantity'] = True
        return context

class ProductCreateView(CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'product_form.html'
    success_url = reverse_lazy('product_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

class ProductUpdateView(UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'product_form.html'
    success_url = reverse_lazy('product_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

class ProductDeleteView(DeleteView):
    model = Product
    template_name = 'product_confirm_delete.html'
    success_url = reverse_lazy('product_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

class BlogPostListView(ListView):
    model = BlogPost
    template_name = 'blog.html'
    context_object_name = 'posts'
    paginate_by = 6

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.GET.get('q')
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query) | Q(content__icontains=query)
            )
        return queryset

class BlogPostCreateView(CreateView):
    model = BlogPost
    form_class = BlogPostForm
    template_name = 'blog_form.html'
    success_url = reverse_lazy('blog_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class BlogPostUpdateView(UpdateView):
    model = BlogPost
    form_class = BlogPostForm
    template_name = 'blog_form.html'
    success_url = reverse_lazy('blog_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(author=self.request.user)

class BlogPostDeleteView(DeleteView):
    model = BlogPost
    template_name = 'blog_confirm_delete.html'
    success_url = reverse_lazy('blog_list')

    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(author=self.request.user)

def view_cart(request):
    cart = request.session.get('cart', {})
    if cart:
        products = Product.objects.filter(id__in=cart.keys())
        cart_items = []
        total = 0
        for product in products:
            quantity = cart[str(product.id)]
            subtotal = product.price * quantity
            total += subtotal
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })
    else:
        cart_items = []
        total = 0
    return render(request, 'cart.html', {'cart_items': cart_items, 'total': total})

def update_cart_quantity(request, product_id):
    if request.method == 'POST':
        new_quantity = int(request.POST.get('quantity', 0))
        if new_quantity < 0:
            new_quantity = 0
        product = get_object_or_404(Product, id=product_id)
        if new_quantity > product.quantity:
            messages.error(request, f'Only {product.quantity} items of {product.name} available.')
            return redirect('cart')
        if not request.session.get('cart'):
            request.session['cart'] = {}
        product_id_str = str(product_id)
        if new_quantity == 0:
            if product_id_str in request.session['cart']:
                del request.session['cart'][product_id_str]
            messages.info(request, f'{product.name} removed from cart.')
        else:
            request.session['cart'][product_id_str] = new_quantity
            messages.success(request, f'Quantity updated for {product.name}.')
        request.session.modified = True
    return redirect('cart')

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product.is_out_of_stock:
        messages.error(request, f'{product.name} is out of stock.')
        return redirect('product_list')
    if not request.session.get('cart'):
        request.session['cart'] = {}
    product_id_str = str(product_id)
    current_quantity = request.session['cart'].get(product_id_str, 0)
    if current_quantity + 1 > product.quantity:
        messages.error(request, f'Only {product.quantity} items of {product.name} available.')
        return redirect('product_list')
    request.session['cart'][product_id_str] = current_quantity + 1
    request.session.modified = True
    messages.success(request, f'{product.name} added to cart.')
    return redirect('product_list')

def remove_from_cart(request, product_id):
    product_id_str = str(product_id)
    if request.session.get('cart') and product_id_str in request.session['cart']:
        del request.session['cart'][product_id_str]
        request.session.modified = True
    return redirect('cart')

def clear_cart(request):
    if request.session.get('cart'):
        del request.session['cart']
    return redirect('cart')

def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')
    products = Product.objects.filter(id__in=cart.keys())
    cart_items = []
    total = 0
    for product in products:
        quantity = cart[str(product.id)]
        subtotal = product.price * quantity
        total += subtotal
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal
        })
    if request.method == 'POST':
        # Create Order
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            cart_data=cart,
            total=total
        )
        return redirect('payment_detail', pk=order.id)
    return render(request, 'checkout.html', {'cart_items': cart_items, 'total': total})

def payment_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    # Allow access if user is authenticated and owns order, or if anonymous and order has no user
    if order.user and order.user != request.user:
        messages.error(request, 'You do not have permission to view this order.')
        return redirect('home')
    # Build cart_items from order.cart_data
    cart_items = []
    for product_id, quantity in order.cart_data.items():
        product = order.get_product(product_id)
        if product:
            subtotal = product.price * quantity
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'subtotal': subtotal
            })
    # Generate QR Code for UPI payment
    # upi_string = f"upi://pay?pa=healet@paytm&pn=Healet&am={order.total}&cu=INR&tn=Payment for Order {order.id}"
    # qr = qrcode.QRCode(version=1, box_size=10, border=5)
    # qr.add_data(upi_string)
    # qr.make(fit=True)
    # img = qr.make_image(fill='black', back_color='white')
    # qr_dir = os.path.join(settings.MEDIA_ROOT, 'qr_codes')
    # os.makedirs(qr_dir, exist_ok=True)
    # qr_path = os.path.join(qr_dir, f'order_{pk}.png')
    # img.save(qr_path)
    # qr_code_url = f'/media/qr_codes/order_{pk}.png'
    qr_code_url = None  # Placeholder
    form = PaymentProofForm(instance=order)
    if request.method == 'POST':
        return upload_proof(request, pk)
    return render(request, 'payment.html', {'order': order, 'form': form, 'cart_items': cart_items, 'qr_code_url': qr_code_url})

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    order_details = []
    for order in orders:
        cart_items = []
        eligible_for_refund = order.status == 'Completed' and (timezone.now() - order.created_at) < timedelta(days=5)
        refund_form = None
        if eligible_for_refund:
            refund_form = RefundForm(order=order)
        for product_id, quantity in order.cart_data.items():
            product = order.get_product(product_id)
            if product:
                subtotal = product.price * quantity
                cart_items.append({
                    'product': product,
                    'quantity': quantity,
                    'subtotal': subtotal
                })
        order_details.append({
            'order': order,
            'cart_items': cart_items,
            'eligible_for_refund': eligible_for_refund,
            'refund_form': refund_form
        })
    return render(request, 'history.html', {'order_details': order_details})

@login_required
def request_refund(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    if order.status != 'Completed' or (timezone.now() - order.created_at) >= timedelta(days=5):
        messages.error(request, 'This order is not eligible for refund.')
        return redirect('order_history')
    if request.method == 'POST':
        form = RefundForm(request.POST, order=order)
        if form.is_valid():
            refund = form.save(commit=False)
            refund.order = order
            refund.user = request.user
            refund.status = 'Requested'
            refund.save()
            messages.success(request, 'Refund request submitted successfully.')
            return redirect('order_history')
    else:
        form = RefundForm(order=order)
    return render(request, 'refund_form.html', {'form': form, 'order': order})

@login_required
def refund_page(request):
    refunds = Refund.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'refund.html', {'refunds': refunds})

def upload_proof(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.user and order.user != request.user:
        messages.error(request, 'You do not have permission to update this order.')
        return redirect('home')
    form = PaymentProofForm(request.POST, request.FILES, instance=order)
    if form.is_valid():
        form.save()
        order.status = 'Completed'
        order.save()
        messages.success(request, 'Payment proof uploaded successfully! Your order is now completed.')
        return redirect('home')
    return render(request, 'payment.html', {'order': order, 'form': form, 'error': form.errors})

def generate_qr(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.user and order.user != request.user:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    try:
        import qrcode
        upi_string = f"upi://pay?pa=healet@paytm&pn=Healet&am={order.total}&cu=INR&tn=Payment for Order {order.id}"
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(upi_string)
        qr.make(fit=True)
        img = qr.make_image(fill='black', back_color='white')
        qr_dir = os.path.join(settings.MEDIA_ROOT, 'qr_codes')
        os.makedirs(qr_dir, exist_ok=True)
        qr_path = os.path.join(qr_dir, f'order_{pk}.png')
        img.save(qr_path)
        qr_code_url = f'/media/qr_codes/order_{pk}.png'
        return JsonResponse({'qr_url': qr_code_url})
    except ImportError:
        return JsonResponse({'error': 'QR code library not installed'}, status=500)
