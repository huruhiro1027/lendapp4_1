from django.contrib import admin

from .models import Category, Equipment, Loan


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "location", "status")
    list_filter = ("category", "status")
    readonly_fields = ("status",)


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("equipment", "borrower", "borrowed_at", "due_date", "returned_at")

    def save_model(self, request, obj, form, change):
        previous_equipment_id = (
            Loan.objects.filter(pk=obj.pk).values_list("equipment_id", flat=True).first()
            if change else None
        )
        super().save_model(request, obj, form, change)
        self.update_equipment_status({obj.equipment_id, previous_equipment_id})

    def delete_model(self, request, obj):
        equipment_id = obj.equipment_id
        super().delete_model(request, obj)
        self.update_equipment_status({equipment_id})

    def delete_queryset(self, request, queryset):
        equipment_ids = set(queryset.values_list("equipment_id", flat=True))
        super().delete_queryset(request, queryset)
        self.update_equipment_status(equipment_ids)

    @staticmethod
    def update_equipment_status(equipment_ids):
        items = Equipment.objects.filter(pk__in=equipment_ids)
        active_ids = Loan.objects.filter(
            equipment_id__in=equipment_ids, returned_at__isnull=True
        ).values("equipment_id")
        items.filter(pk__in=active_ids).update(status="lent")
        items.exclude(pk__in=active_ids).update(status="available")
