from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("equipment", "0002_category_and_loan")]

    operations = [
        migrations.RemoveField(
            model_name='equipment',
            name='borrower',
        ),
        migrations.RemoveField(
            model_name='equipment',
            name='due_date',
        ),
    ]
