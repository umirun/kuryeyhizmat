from datetime import time

from django.core.management.base import BaseCommand

from config.demo import demo_user
from delivery.models import Branch, Parcel, calculate_price

BRANCHES = [
    ("Chilonzor", "Toshkent", "Bunyodkor ko'chasi, 12", "+998712001010", time(8), time(20)),
    ("Yunusobod", "Toshkent", "Amir Temur shoh ko'chasi, 108", "+998712002020", time(9), time(18)),
    ("Markaziy", "Samarqand", "Registon ko'chasi, 4", "+998662003030", time(9), time(18)),
    ("Eski shahar", "Buxoro", "Bahouddin Naqshband ko'chasi, 7", "+998652004040", time(9), time(17)),
    ("Markaziy", "Farg'ona", "Mustaqillik ko'chasi, 21", "+998732005050", time(8, 30), time(19)),
    ("Bobur", "Andijon", "Bobur shoh ko'chasi, 15", "+998742006060", time(9), time(18)),
]


class Command(BaseCommand):
    help = "Namunaviy filiallar, posilkalar va foydalanuvchilarni yaratadi"

    def handle(self, *args, **options):
        courier = demo_user("kuryer", "courier")
        client = demo_user("mijoz", "client")
        branches = []
        for name, city, address, phone, opens, closes in BRANCHES:
            branch, _ = Branch.objects.get_or_create(
                name=name, city=city,
                defaults={"address": address, "phone": phone, "opens": opens, "closes": closes},
            )
            branches.append(branch)
        if not Parcel.objects.exists():
            for to_branch, weight, receiver in [(branches[2], 2500, "Aziz Karimov"), (branches[1], 800, "Malika Rahimova")]:
                parcel = Parcel.objects.create(
                    sender=client, from_branch=branches[0], to_branch=to_branch, receiver_name=receiver,
                    receiver_phone="+998901234567", weight_g=weight,
                    price=calculate_price(branches[0], to_branch, weight),
                )
                parcel.add_event("Posilka filialda qabul qilindi.")
            parcel.status, parcel.courier = Parcel.Status.IN_TRANSIT, courier
            parcel.save()
            parcel.add_event("Kuryer kuryer posilkani oldi.")
        self.stdout.write(self.style.SUCCESS("Namunaviy ma'lumotlar tayyor."))
