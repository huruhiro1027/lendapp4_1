from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Equipment, Loan


class EquipmentTests(TestCase):
    def setUp(self):
        users = get_user_model().objects
        self.yamada = users.create_user("yamada", password="test-password")
        self.sato = users.create_user("sato", password="test-password")
        self.staff = users.create_user("staff", is_staff=True)
        self.category = Category.objects.create(name="家具")
        self.item = Equipment.objects.create(name="椅子", location="201", category=self.category)
        self.client.force_login(self.yamada)

    def lend(self, days="7"):
        return self.client.post(reverse("equipment:lend", args=[self.item.pk]), {"days": days}, follow=True)

    def test_messages_and_crud(self):
        response = self.client.post(reverse("equipment:create"), {
            "name": "机", "location": "202", "category": self.category.pk,
        }, follow=True)
        self.assertContains(response, 'color:green;">机 を登録しました')
        self.assertNotContains(self.client.get("/"), "机 を登録しました")
        desk = Equipment.objects.get(name="机")
        response = self.client.post(reverse("equipment:update", args=[desk.pk]), {
            "name": "PC", "location": "111", "category": "",
        }, follow=True)
        self.assertContains(response, "PC を更新しました")
        response = self.client.post(reverse("equipment:delete", args=[desk.pk]), follow=True)
        self.assertContains(response, "PC を削除しました")
        self.assertFalse(Equipment.objects.filter(pk=desk.pk).exists())
        self.assertContains(self.lend(), "椅子 を貸し出しました")
        self.assertContains(self.client.get("/"), "yamada（あなた）")
        response = self.client.post(reverse("equipment:return", args=[self.item.pk]), follow=True)
        self.assertContains(response, "椅子 を返却しました")
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, "available")
        self.assertIsNotNone(Loan.objects.get(equipment=self.item).returned_at)

    def test_return_permissions(self):
        self.lend()
        loan = self.item.current_loan
        self.client.force_login(self.sato)
        self.assertNotContains(self.client.get("/"), "（あなた）")
        for url in [reverse("equipment:return", args=[self.item.pk]),
                    reverse("equipment:my_return", args=[loan.pk])]:
            response = self.client.post(url, follow=True)
            self.assertContains(response, 'color:red;">椅子 は yamada さんが借りています。返却できません')
            loan.refresh_from_db()
            self.item.refresh_from_db()
            self.assertIsNone(loan.returned_at)
            self.assertEqual(self.item.status, "lent")
        self.client.force_login(self.staff)
        response = self.client.post(reverse("equipment:return", args=[self.item.pk]), follow=True)
        self.assertContains(response, "椅子 を返却しました")
        loan.refresh_from_db()
        self.assertIsNotNone(loan.returned_at)

    def test_apis(self):
        self.lend()
        spare = Equipment.objects.create(name="マウス", location="倉庫")
        result = self.client.get(reverse("equipment:api_list"))
        self.assertEqual(result.json()["count"], 2)
        self.assertIn("椅子", result.content.decode())
        detail = self.client.get(reverse("equipment:api_detail", args=[self.item.pk])).json()
        self.assertEqual(detail["borrower"], "yamada")
        self.assertEqual(detail["category"], "家具")
        self.assertEqual(detail["due_date"], (timezone.localdate() + timedelta(days=7)).isoformat())
        self.assertIn(detail, result.json()["results"])
        detail = self.client.get(reverse("equipment:api_detail", args=[spare.pk])).json()
        for key in ["borrower", "due_date", "category"]:
            self.assertIsNone(detail[key])
        result = self.client.get(reverse("equipment:api_detail", args=[99999]))
        self.assertEqual(result.status_code, 404)
        self.assertEqual(result.json(), {"error": "見つかりません"})
        url = reverse("equipment:api_my_loans")
        self.assertFalse(self.client.get(url).json()["results"][0]["returned"])
        self.client.post(reverse("equipment:return", args=[self.item.pk]))
        self.assertTrue(self.client.get(url).json()["results"][0]["returned"])
        self.client.force_login(self.sato)
        self.assertEqual(self.client.get(url).json(), {"results": []})
        self.client.logout()
        result = self.client.get(url)
        self.assertEqual(result.status_code, 403)
        self.assertEqual(result.json(), {"error": "ログインが必要です"})

    def test_previous_features(self):
        for days in ["3", "7", "14"]:
            self.lend(days)
            loan = self.item.current_loan
            self.assertEqual(loan.due_date, timezone.localdate() + timedelta(days=int(days)))
            self.assertContains(self.client.get(reverse("equipment:history", args=[self.item.pk])), "椅子")
            self.client.post(reverse("equipment:my_return", args=[loan.pk]))
            loan.refresh_from_db()
            self.assertIsNotNone(loan.returned_at)
        self.assertEqual(self.item.loans.count(), 3)
        self.assertEqual(self.lend("5").status_code, 400)
        self.assertEqual(self.client.get(reverse("equipment:lend", args=[self.item.pk])).status_code, 405)
        self.assertContains(self.client.get("/?category=" + str(self.category.pk)), "椅子")
        self.assertEqual(self.client.get(reverse("equipment:category_list")).status_code, 200)
        response = self.client.post(reverse("equipment:category_create"), {"name": "PC"})
        self.assertEqual(response.status_code, 302)
        category = Category.objects.get(name="PC")
        self.client.post(reverse("equipment:category_update", args=[category.pk]), {"name": "パソコン"})
        category.refresh_from_db()
        self.assertEqual(category.name, "パソコン")
        self.client.post(reverse("equipment:category_delete", args=[category.pk]))
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_overdue_warning(self):
        self.lend()
        loan = self.item.current_loan
        loan.due_date = timezone.localdate() - timedelta(days=1)
        loan.save()
        response = self.client.get("/")
        self.assertContains(response, 'color:darkorange;">椅子 の返却予定日')
        loan.due_date = timezone.localdate()
        loan.save()
        self.assertNotContains(self.client.get("/"), "を過ぎています")
        loan.due_date = timezone.localdate() - timedelta(days=1)
        loan.returned_at = timezone.now()
        loan.save()
        self.assertNotContains(self.client.get("/"), "を過ぎています")

    def test_api_search_and_format(self):
        Equipment.objects.create(name="ノートPC", location="職員室")
        url = reverse("equipment:api_list")
        for query, count in [("ノート", 1), ("pc", 1), ("存在しない備品", 0), ("", 2), ("  ", 2)]:
            response = self.client.get(url, {"q": query})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["count"], count)
        response = self.client.get(url, {"q": "ノート"})
        self.assertIn("ノートPC", response.content.decode())
        self.assertIn('\n  "count":', response.content.decode())

    def test_loan_history_api(self):
        self.lend()
        first = self.item.current_loan
        self.client.post(reverse("equipment:return", args=[self.item.pk]))
        self.client.force_login(self.sato)
        self.lend()
        url = reverse("equipment:api_loans")
        data = self.client.get(url).json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["borrower"], "sato")
        self.assertFalse(data["results"][0]["returned"])
        self.assertIsNone(data["results"][0]["returned_at"])
        self.client.force_login(self.yamada)
        data = self.client.get(url).json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["id"], first.pk)
        self.assertTrue(data["results"][0]["returned"])
        self.assertIsNotNone(data["results"][0]["returned_at"])
        self.assertIsNotNone(data["results"][0]["borrowed_at"])
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).json()["count"], 2)
        self.client.logout()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), {"error": "ログインが必要です"})
