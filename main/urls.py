from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('shop/', views.ProductListView.as_view(), name='product_list'),
    path('products/create/', views.ProductCreateView.as_view(), name='product_create'),
    path('products/<int:pk>/update/', views.ProductUpdateView.as_view(), name='product_update'),
    path('products/<int:pk>/delete/', views.ProductDeleteView.as_view(), name='product_delete'),
    path('blog/', views.BlogPostListView.as_view(), name='blog_list'),
    path('posts/create/', views.BlogPostCreateView.as_view(), name='blog_create'),
    path('posts/<int:pk>/update/', views.BlogPostUpdateView.as_view(), name='blog_update'),
    path('posts/<int:pk>/delete/', views.BlogPostDeleteView.as_view(), name='blog_delete'),
    path('cart/', views.view_cart, name='cart'),
    path('update-cart/<int:product_id>/', views.update_cart_quantity, name='update_cart_quantity'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:product_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('clear-cart/', views.clear_cart, name='clear_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/<int:pk>/payment/', views.payment_detail, name='payment_detail'),
    path('orders/<int:pk>/generate_qr/', views.generate_qr, name='generate_qr'),
    path('orders/<int:pk>/upload/', views.upload_proof, name='upload_proof'),
    path('orders/history/', views.order_history, name='order_history'),
    path('orders/<int:order_id>/refund/', views.request_refund, name='request_refund'),
]
