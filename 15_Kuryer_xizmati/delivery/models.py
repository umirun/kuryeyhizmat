import math
import secrets

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone

phone_validator = RegexValidator(r"^\+998\d{9}$", "Telefon +998901234567 ko'rinishida bo'lsin.")

BASE_PRICE = 15000
PRICE_PER_KG = 5000
INTERCITY_PRICE = 10000


def now_time():
    """Hozirgi vaqt. Testlarda shu funksiya almashtiriladi (mock)."""
    return timezone.localtime().time()


def generate_tracking_code():
    return "UZ" + secrets.token_hex(5).upper()


def calculate_price(from_branch, to_branch, weight_g):
    kg = math.ceil(weight_g / 1000)  # har boshlangan kilogramm hisoblanadi
    price = BASE_PRICE + kg * PRICE_PER_KG
    if from_branch.city != to_branch.city:
        price += INTERCITY_PRICE
    return price


class BranchQuerySet(models.QuerySet):
    def open_now(self):
        moment = now_time()
        return self.filter(opens__lte=moment, closes__gt=moment)


class Branch(models.Model):
    name = models.CharField("Nomi", max_length=100)
    city = models.CharField("Shahar", max_length=50)
    address = models.CharField("Manzil", max_length=200)
    phone = models.CharField("Telefon", max_length=13, validators=[phone_validator])
    opens = models.TimeField("Ochilish vaqti")
    closes = models.TimeField("Yopilish vaqti")
    is_active = models.BooleanField("Ishlayaptimi", default=True)

    objects = BranchQuerySet.as_manager()

    class Meta:
        verbose_name = "Filial"
        verbose_name_plural = "Filiallar"
        ordering = ["city", "name"]

    def __str__(self):
        return f"{self.city}, {self.name}"

    def is_open_now(self):
        return self.opens <= now_time() < self.closes


class Parcel(models.Model):
    class Status(models.TextChoices):
        CREATED = "created", "Qabul qilindi"
        IN_TRANSIT = "in_transit", "Yo'lda"
        ARRIVED = "arrived", "Filialga yetib keldi"
        DELIVERED = "delivered", "Topshirildi"
        CANCELLED = "cancelled", "Bekor qilindi"

    # Qaysi holatdan qaysi holatga o'tish mumkin
    NEXT_STATUS = {
        Status.IN_TRANSIT: [Status.ARRIVED],
        Status.ARRIVED: [Status.DELIVERED],
    }

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_parcels",
        verbose_name="Jo'natuvchi",
    )
    from_branch = models.ForeignKey(
        Branch, on_delete=models.PROTECT, related_name="outgoing", verbose_name="Qayerdan"
    )
    to_branch = models.ForeignKey(
        Branch, on_delete=models.PROTECT, related_name="incoming", verbose_name="Qayerga"
    )
    receiver_name = models.CharField("Qabul qiluvchi", max_length=100)
    receiver_phone = models.CharField("Qabul qiluvchi telefoni", max_length=13, validators=[phone_validator])
    weight_g = models.PositiveIntegerField(
        "Og'irligi (gramm)", validators=[MinValueValidator(100), MaxValueValidator(30000)]
    )
    description = models.CharField("Ichida nima bor", max_length=200, blank=True)
    price = models.PositiveIntegerField("Narxi (so'm)", default=0)
    tracking_code = models.CharField(
        "Kuzatuv kodi", max_length=12, unique=True, default=generate_tracking_code, editable=False
    )
    status = models.CharField("Holati", max_length=12, choices=Status.choices, default=Status.CREATED)
    courier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries",
        verbose_name="Kuryer",
    )
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Posilka"
        verbose_name_plural = "Posilkalar"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.tracking_code

    def add_event(self, note=""):
        return self.events.create(status=self.status, note=note)


class StatusEvent(models.Model):
    parcel = models.ForeignKey(
        Parcel, on_delete=models.CASCADE, related_name="events", verbose_name="Posilka"
    )
    status = models.CharField("Holati", max_length=12, choices=Parcel.Status.choices)
    note = models.CharField("Izoh", max_length=200, blank=True)
    created_at = models.DateTimeField("Vaqti", auto_now_add=True)

    class Meta:
        verbose_name = "Holat"
        verbose_name_plural = "Holatlar tarixi"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.parcel}: {self.status}"
