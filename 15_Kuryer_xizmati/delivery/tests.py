from datetime import time
from unittest import mock

from django.core.cache import cache
from rest_framework.test import APITestCase

from users.models import User

from .models import Branch, Parcel


class DeliveryTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.client_user = User.objects.create_user("mijoz", "mijoz@test.uz", "x")
        self.other_client = User.objects.create_user("boshqa", "boshqa@test.uz", "x")
        self.courier = User.objects.create_user("kuryer", "kuryer@test.uz", "x", role="courier")
        self.courier2 = User.objects.create_user("kuryer2", "kuryer2@test.uz", "x", role="courier")
        self.admin = User.objects.create_user("admin", "admin@test.uz", "x", is_staff=True)
        hours = {"phone": "+998712000000", "opens": time(9), "closes": time(18)}
        self.chilonzor = Branch.objects.create(name="Chilonzor", city="Toshkent", address="Bunyodkor 1", **hours)
        self.yunusobod = Branch.objects.create(name="Yunusobod", city="Toshkent", address="Amir Temur 5", **hours)
        self.samarkand = Branch.objects.create(name="Markaziy", city="Samarqand", address="Registon 2", **hours)

    def parcel_data(self, **extra):
        return {
            "from_branch": self.chilonzor.pk, "to_branch": self.yunusobod.pk, "receiver_name": "Aziz Karimov",
            "receiver_phone": "+998901234567", "weight_g": 2500, **extra,
        }

    def make_parcel(self, **extra):
        self.client.force_authenticate(self.client_user)
        response = self.client.post("/api/parcels/", self.parcel_data(**extra))
        self.assertEqual(response.status_code, 201, response.data)
        return Parcel.objects.get(pk=response.data["id"])

    def test_courier_role_is_not_open(self):
        data = {"username": "xaker", "email": "x@test.uz", "password": "Murakkab#2026", "role": "courier"}
        self.assertEqual(self.client.post("/api/auth/register/", data).status_code, 400)

    def test_client_sends_parcel_and_server_counts_price(self):
        self.client.force_authenticate(self.client_user)
        response = self.client.post("/api/parcels/", self.parcel_data(price=1))
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["price"], 30000)  # 15000 + 3 kg * 5000
        self.assertRegex(response.data["tracking_code"], r"^UZ[0-9A-F]{10}$")
        self.assertEqual((response.data["status"], len(response.data["events"])), ("created", 1))
        intercity = self.client.post("/api/parcels/", self.parcel_data(to_branch=self.samarkand.pk, weight_g=1000))
        self.assertEqual(intercity.data["price"], 30000)  # 15000 + 5000 + 10000

    def test_parcel_validation(self):
        self.client.force_authenticate(self.courier)
        self.assertEqual(self.client.post("/api/parcels/", self.parcel_data()).status_code, 403)
        self.client.force_authenticate(self.client_user)
        Branch.objects.filter(pk=self.samarkand.pk).update(is_active=False)
        cases = [
            {"weight_g": 50}, {"weight_g": 30001}, {"receiver_phone": "901234567"},
            {"to_branch": self.chilonzor.pk}, {"to_branch": self.samarkand.pk},
        ]
        for extra in cases:
            with self.subTest(extra=extra):
                self.assertEqual(self.client.post("/api/parcels/", self.parcel_data(**extra)).status_code, 400)

    def test_price_calculator(self):
        url = "/api/price/"
        data = self.client.get(url, {"from_branch": self.chilonzor.pk, "to_branch": self.samarkand.pk, "weight_g": 2001}).data
        self.assertEqual(data, {"price": 40000, "kg": 3, "intercity": True})
        same = self.client.get(url, {"from_branch": self.chilonzor.pk, "to_branch": self.yunusobod.pk, "weight_g": 100}).data
        self.assertEqual(same["price"], 20000)
        self.assertEqual(self.client.get(url, {"from_branch": self.chilonzor.pk, "weight_g": 500}).status_code, 400)

    def test_public_tracking_hides_personal_data(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(None)
        response = self.client.get(f"/api/track/{parcel.tracking_code.lower()}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.data["receiver"], response.data["to_city"]), ("A*** K***", "Toshkent"))
        self.assertNotIn("+998901234567", str(response.data))
        self.assertEqual(self.client.get("/api/track/UZ0000000000/").status_code, 404)

    def test_courier_takes_parcel_once(self):
        parcel = self.make_parcel()
        url = f"/api/parcels/{parcel.pk}/take/"
        self.assertEqual(self.client.post(url).status_code, 403)  # mijoz ololmaydi
        self.client.force_authenticate(self.courier)
        response = self.client.post(url)
        self.assertEqual((response.data["status"], response.data["courier_name"]), ("in_transit", "kuryer"))
        self.client.force_authenticate(self.courier2)
        self.assertEqual(self.client.post(url).status_code, 404)  # endi unga ko'rinmaydi
        Parcel.objects.filter(pk=parcel.pk).update(status="cancelled", courier=None)
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_status_flow(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(self.courier)
        self.client.post(f"/api/parcels/{parcel.pk}/take/")
        url = f"/api/parcels/{parcel.pk}/status/"
        self.assertEqual(self.client.post(url, {"status": "delivered"}).status_code, 400)  # sakrab bo'lmaydi
        self.assertEqual(self.client.post(url, {"status": "arrived"}).data["status"], "arrived")
        response = self.client.post(url, {"status": "delivered", "note": "Qo'lga berildi"})
        self.assertEqual(response.data["status"], "delivered")
        self.assertEqual([e["status"] for e in response.data["events"]], ["created", "in_transit", "arrived", "delivered"])
        self.assertEqual(self.client.post(url, {"status": "arrived"}).status_code, 400)
        self.client.force_authenticate(self.courier2)
        self.assertEqual(self.client.post(url, {"status": "arrived"}).status_code, 404)

    def test_cancel_rules(self):
        parcel = self.make_parcel()
        url = f"/api/parcels/{parcel.pk}/cancel/"
        self.client.force_authenticate(self.other_client)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.post(url).data["status"], "cancelled")
        second = self.make_parcel()
        self.client.force_authenticate(self.courier)
        self.client.post(f"/api/parcels/{second.pk}/take/")
        self.client.force_authenticate(self.client_user)
        self.assertEqual(self.client.post(f"/api/parcels/{second.pk}/cancel/").status_code, 400)

    def test_visibility(self):
        mine = self.make_parcel()
        self.client.force_authenticate(self.other_client)
        self.client.post("/api/parcels/", self.parcel_data())
        self.assertEqual(self.client.get("/api/parcels/").data["count"], 1)
        self.client.force_authenticate(self.courier)
        self.client.post(f"/api/parcels/{mine.pk}/take/")
        self.assertEqual(self.client.get("/api/parcels/").data["count"], 2)  # o'zi olgan + bo'sh
        self.client.force_authenticate(self.courier2)
        self.assertEqual(self.client.get("/api/parcels/").data["count"], 1)
        self.assertEqual(self.client.get("/api/parcels/", {"status": "in_transit"}).data["count"], 0)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/parcels/").status_code, 401)

    def test_branch_filters_and_hours(self):
        Branch.objects.filter(pk=self.samarkand.pk).update(opens=time(7), closes=time(9))
        with mock.patch("delivery.models.now_time", return_value=time(8, 30)):
            data = self.client.get("/api/branches/", {"open_now": "true"}).data
            self.assertEqual([b["name"] for b in data["results"]], ["Markaziy"])
            self.assertTrue(data["results"][0]["is_open"])
        with mock.patch("delivery.models.now_time", return_value=time(12)):
            self.assertEqual(self.client.get("/api/branches/", {"open_now": "true"}).data["count"], 2)
        self.assertEqual(self.client.get("/api/branches/", {"city": "toshkent"}).data["count"], 2)
        self.client.force_authenticate(self.admin)
        bad = {"name": "Yangi", "city": "Buxoro", "address": "Markaz", "phone": "+998652000000", "opens": "18:00", "closes": "09:00"}
        self.assertEqual(self.client.post("/api/branches/", bad).status_code, 400)
        self.assertEqual(self.client.post("/api/branches/", {**bad, "opens": "09:00", "closes": "18:00"}).status_code, 201)

    def test_waybill_download(self):
        parcel = self.make_parcel()
        response = self.client.get(f"/api/parcels/{parcel.pk}/waybill/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        text = response.content.decode()
        self.assertIn(parcel.tracking_code, text)
        self.assertIn("Narxi: 30 000 so'm", text)
        self.assertIn("Og'irligi: 2.5 kg", text)
        self.client.force_authenticate(self.other_client)
        self.assertEqual(self.client.get(f"/api/parcels/{parcel.pk}/waybill/").status_code, 404)
