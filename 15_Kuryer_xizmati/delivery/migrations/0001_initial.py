import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import delivery.models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Branch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, verbose_name="Nomi")),
                ("city", models.CharField(max_length=50, verbose_name="Shahar")),
                ("address", models.CharField(max_length=200, verbose_name="Manzil")),
                ("phone", models.CharField(max_length=13, validators=[django.core.validators.RegexValidator("^\\+998\\d{9}$", "Telefon +998901234567 ko'rinishida bo'lsin.")], verbose_name="Telefon")),
                ("opens", models.TimeField(verbose_name="Ochilish vaqti")),
                ("closes", models.TimeField(verbose_name="Yopilish vaqti")),
                ("is_active", models.BooleanField(default=True, verbose_name="Ishlayaptimi")),
            ],
            options={"verbose_name": "Filial", "verbose_name_plural": "Filiallar", "ordering": ["city", "name"]},
        ),
        migrations.CreateModel(
            name="Parcel",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("receiver_name", models.CharField(max_length=100, verbose_name="Qabul qiluvchi")),
                ("receiver_phone", models.CharField(max_length=13, validators=[django.core.validators.RegexValidator("^\\+998\\d{9}$", "Telefon +998901234567 ko'rinishida bo'lsin.")], verbose_name="Qabul qiluvchi telefoni")),
                ("weight_g", models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(100), django.core.validators.MaxValueValidator(30000)], verbose_name="Og'irligi (gramm)")),
                ("description", models.CharField(blank=True, max_length=200, verbose_name="Ichida nima bor")),
                ("price", models.PositiveIntegerField(default=0, verbose_name="Narxi (so'm)")),
                ("tracking_code", models.CharField(default=delivery.models.generate_tracking_code, editable=False, max_length=12, unique=True, verbose_name="Kuzatuv kodi")),
                ("status", models.CharField(choices=[("created", "Qabul qilindi"), ("in_transit", "Yo'lda"), ("arrived", "Filialga yetib keldi"), ("delivered", "Topshirildi"), ("cancelled", "Bekor qilindi")], default="created", max_length=12, verbose_name="Holati")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan")),
                ("courier", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="deliveries", to=settings.AUTH_USER_MODEL, verbose_name="Kuryer")),
                ("from_branch", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="outgoing", to="delivery.branch", verbose_name="Qayerdan")),
                ("sender", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="sent_parcels", to=settings.AUTH_USER_MODEL, verbose_name="Jo'natuvchi")),
                ("to_branch", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="incoming", to="delivery.branch", verbose_name="Qayerga")),
            ],
            options={"verbose_name": "Posilka", "verbose_name_plural": "Posilkalar", "ordering": ["-created_at", "-id"]},
        ),
        migrations.CreateModel(
            name="StatusEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("created", "Qabul qilindi"), ("in_transit", "Yo'lda"), ("arrived", "Filialga yetib keldi"), ("delivered", "Topshirildi"), ("cancelled", "Bekor qilindi")], max_length=12, verbose_name="Holati")),
                ("note", models.CharField(blank=True, max_length=200, verbose_name="Izoh")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Vaqti")),
                ("parcel", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="events", to="delivery.parcel", verbose_name="Posilka")),
            ],
            options={"verbose_name": "Holat", "verbose_name_plural": "Holatlar tarixi", "ordering": ["created_at", "id"]},
        ),
    ]
