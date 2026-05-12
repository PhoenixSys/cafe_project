from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Table, MenuItem, Category, SiteSettings, Expense, ExpenseCategory, PaymentLine, Order


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'password1', 'password2']


class TableForm(forms.ModelForm):
    class Meta:
        model = Table
        fields = ['name', 'is_reserved']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
        }


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['name', 'description', 'price', 'cost_price', 'sort_order', 'category', 'image', 'is_available']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-input'}),
            'cost_price': forms.NumberInput(attrs={'class': 'form-input'}),
            'sort_order': forms.NumberInput(attrs={'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-input-file'}),
        }


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            'site_name',
            'tagline',
            'hero_subtitle',
            'logo',
            'favicon',
            'primary_color',
            'secondary_color',
            'accent_color',
            'surface_color',
            'footer_text',
            'welcome_banner',
            'settlement_notice',
            'address_line',
            'phone_display',
        ]
        widgets = {
            'site_name': forms.TextInput(attrs={'class': 'form-input'}),
            'tagline': forms.TextInput(attrs={'class': 'form-input'}),
            'hero_subtitle': forms.TextInput(attrs={'class': 'form-input'}),
            'primary_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'secondary_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'accent_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'surface_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'footer_text': forms.TextInput(attrs={'class': 'form-input'}),
            'welcome_banner': forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
            'settlement_notice': forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
            'address_line': forms.TextInput(attrs={'class': 'form-input'}),
            'phone_display': forms.TextInput(attrs={'class': 'form-input'}),
        }


class OrderBillingAdjustForm(forms.ModelForm):
    """تخفیف، مالیات و کارمزد روی سفارش (صندوق)."""

    class Meta:
        model = Order
        fields = ['discount_amount', 'tax_amount', 'service_charge', 'internal_notes']
        widgets = {
            'discount_amount': forms.NumberInput(attrs={'class': 'form-input'}),
            'tax_amount': forms.NumberInput(attrs={'class': 'form-input'}),
            'service_charge': forms.NumberInput(attrs={'class': 'form-input'}),
            'internal_notes': forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
        }


class PaymentLineForm(forms.ModelForm):
    class Meta:
        model = PaymentLine
        fields = ['amount', 'method']
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
            'method': forms.Select(attrs={'class': 'form-input'}),
        }


class CashSessionCloseForm(forms.Form):
    closing_counted_cash = forms.IntegerField(min_value=0, label='اسکناس شمارش‌شده پایان شیفت (تومان)')
    closing_notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-input', 'rows': 2}))


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'title', 'amount', 'expense_date', 'description', 'receipt']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-input'}),
            'title': forms.TextInput(attrs={'class': 'form-input'}),
            'amount': forms.NumberInput(attrs={'class': 'form-input'}),
            'expense_date': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 2}),
            'receipt': forms.ClearableFileInput(attrs={'class': 'form-input-file'}),
        }


class ExpenseCategoryForm(forms.ModelForm):
    class Meta:
        model = ExpenseCategory
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'class': 'form-input'})}


class ReportFilterForm(forms.Form):
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}))
