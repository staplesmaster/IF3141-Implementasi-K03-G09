from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import KnrCase


@tagged("post_install", "-at_install")
class TestReviewFixes(KnrCase):

    def test_user_without_email_can_save_and_cancel(self):
        user = self.controller_no_email
        self.assertFalse(user.email)
        order = self.make_order(user=user)
        self.assertEqual(order.state, "received")
        message = order.message_ids.filtered(lambda m: order.name in (m.body or "") and "Diterima" in (m.body or ""))
        self.assertTrue(message, "the new-order notification is posted")
        self.assertEqual(message[:1].author_id, user.partner_id, "the acting user stays the author")
        order.with_user(user).write({"cancellation_reason": "Klien membatalkan"})
        order.with_user(user).action_cancel_order()
        self.assertEqual(order.state, "cancel")

    def test_no_email_user_change_and_capacity_message(self):
        order = self.make_order(user=self.controller_no_email)
        order.with_user(self.controller_no_email).write({"special_notes": "Tanpa kacang", "change_reason": "Permintaan klien"})
        bakery = self.users["bakery"]
        bakery.partner_id.email = False
        order.capacity_ids.with_user(bakery).action_confirm_yes()
        self.assertEqual(order.state, "capacity")

    def test_marketing_moves_stage(self):
        marketing = self.users["marketing"]
        opportunity = self.env["knr.opportunity"].with_user(marketing).create({"name": "Peluang Uji", "client_id": self.client.id})
        opportunity.with_user(marketing).write({"stage": "offered"})
        self.assertEqual(opportunity.stage, "offered")

    def test_followup_assigned_by_user_without_email(self):
        marketing = self.users["marketing"]
        marketing.partner_id.email = False
        self.users["controller"].notification_type = "inbox"
        opportunity = self.env["knr.opportunity"].with_user(marketing).create({
            "name": "Peluang Tindak Lanjut", "client_id": self.client.id, "followup_date": "2026-12-20",
            "followup_plan": "Telepon klien", "user_id": self.users["controller"].id})
        self.assertEqual(len(opportunity.activity_ids), 1)
        self.assertEqual(opportunity.activity_ids.user_id, self.users["controller"])

    def test_stage_statusbar_is_clickable(self):
        arch = self.env["knr.opportunity"].get_view(view_type="form")["arch"]
        self.assertIn("clickable", arch)

    def test_product_name_unique_ignores_case(self):
        with self.assertRaises(ValidationError):
            self.env["knr.product"].create({"name": "  snack box uji ", "category": "snack", "price": 1, "department": "bakery"})
        # Same name in another category is allowed; an archived product does not block its name.
        self.env["knr.product"].create({"name": "Snack Box Uji", "category": "catering", "price": 1, "department": "bakery"})
        self.bakery_product.active = False
        self.env["knr.product"].create({"name": "SNACK BOX UJI", "category": "snack", "price": 1, "department": "bakery"})
        with self.assertRaises(ValidationError):
            self.bakery_product.active = True

    def test_report_screens_do_not_store_rows(self):
        self.assertTrue(self.env["knr.production.report"]._transient)
        self.assertTrue(self.env["knr.delivery.report"]._transient)
        order = self.make_order(products=[self.bakery_product, self.kitchen_product])
        report = self.env["knr.production.report"].with_user(self.users["kitchen"]).create({"service_date": "2026-12-20", "department": "kitchen"})
        self.assertIn(order, report.order_ids)
        self.assertEqual(report.line_ids.product_id, self.kitchen_product)
        self.assertEqual(self.env["knr.production.report"].with_user(self.users["bakery"]).default_get(["department"])["department"], "bakery")
