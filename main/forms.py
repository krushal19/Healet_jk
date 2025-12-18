from django import forms
from django.forms import ModelForm
from .models import Product, BlogPost, Order, Refund
from datetime import timedelta
from django.utils import timezone

class ProductForm(ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'price', 'image', 'description']

class BlogPostForm(ModelForm):
    class Meta:
        model = BlogPost
        fields = ['title', 'content', 'image']

class PaymentProofForm(ModelForm):
    class Meta:
        model = Order
        fields = ['proof_image']
        widgets = {
            'proof_image': forms.FileInput(attrs={'accept': 'image/*'}),
        }

    def clean_proof_image(self):
        image = self.cleaned_data.get('proof_image')
        if image:
            if not image.name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                raise forms.ValidationError('Only JPG, JPEG, PNG, and GIF files are allowed.')
            if image.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError('File size must be less than 5MB.')
        return image

class RefundForm(ModelForm):
    class Meta:
        model = Refund
        fields = ['product', 'quantity', 'reason']
        widgets = {
            'reason': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.order = kwargs.pop('order', None)
        super().__init__(*args, **kwargs)
        if self.order:
            self.fields['product'].queryset = Product.objects.filter(id__in=self.order.cart_data.keys())
            if self.instance.product_id:
                self.fields['quantity'].max_value = self.order.cart_data.get(str(self.instance.product_id), 0)
            else:
                self.fields['quantity'].max_value = 0

    def clean(self):
        cleaned_data = super().clean()
        if self.order and self.order.status != 'Completed':
            raise forms.ValidationError("Refunds can only be requested for completed orders.")
        if self.order:
            if timezone.now() - self.order.created_at > timedelta(days=5):
                raise forms.ValidationError("Refund requests must be made within 5 days of order creation.")
        # Optional: Ensure product is selected when creating refund
        if not self.instance.pk and not cleaned_data.get('product'):
            raise forms.ValidationError("A product must be selected for the refund request.")
        return cleaned_data

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        if quantity and self.instance.product_id:
            max_qty = self.order.cart_data.get(str(self.instance.product_id), 0)
            if quantity > max_qty:
                raise forms.ValidationError(f'Quantity cannot exceed {max_qty} for this product.')
        return quantity
