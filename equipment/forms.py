from django import forms

from .models import Category, Equipment


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ["name", "location", "category"]  # 状態は貸出・返却ボタンで変えるので出さない


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
