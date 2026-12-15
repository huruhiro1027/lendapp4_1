from django.urls import path

from . import views

app_name = "equipment"

urlpatterns = [
    path("api/loans/", views.api_loans, name="api_loans"),
    path("api/equipment/", views.api_equipment_list, name="api_list"),
    path("api/equipment/<int:pk>/", views.api_equipment_detail, name="api_detail"),
    path("api/my-loans/", views.api_my_loans, name="api_my_loans"),
    path("", views.equipment_list, name="list"),
    path("my/", views.my_loans, name="my_loans"),
    path("my/<int:loan_pk>/return/", views.equipment_return, name="my_return"),
    path("<int:pk>/history/", views.equipment_history, name="history"),
    path("categories/", views.category_list, name="category_list"),
    path("categories/new/", views.category_create, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
    path("new/", views.equipment_create, name="create"),
    path("<int:pk>/edit/", views.equipment_update, name="update"),
    path("<int:pk>/delete/", views.equipment_delete, name="delete"),
    path("<int:pk>/lend/", views.equipment_lend, name="lend"),
    path("<int:pk>/return/", views.equipment_return, name="return"),
]
