from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged
from odoo.tools import mute_logger

from .common import KnrCase


@tagged("post_install", "-at_install")
class TestAutomaticRekap(KnrCase):
    """Q-13: every order is in the rekap without a per-order step; a mark can be reopened."""

    def rekap(self, order):
        return self.env["knr.reconciliation"].with_user(self.users["admin"]).search([("order_id", "=", order.id)])

    def default_rekap(self):
        """Rows the rekap menu shows with its default filter."""
        action = self.env.ref("knr_order.action_knr_reconciliation")
        self.assertIn("search_default_not_cancelled", action.context)
        return self.env["knr.reconciliation"].with_user(self.users["admin"]).search([("order_state", "!=", "cancel")])

    def test_order_is_listed_without_a_click(self):
        order = self.make_order(distance=10)
        row = self.rekap(order)
        self.assertEqual(len(row), 1)
        self.assertEqual((row.result, order.reconciliation_state), ("pending", "pending"))
        self.assertIn(row, self.default_rekap())
        self.assertEqual((row.order_subtotal, row.shipping_fee, row.order_total), (250000, 20000, 270000))
        order.with_user(self.users["controller"]).write({"line_ids": [(1, order.line_ids.id, {"quantity": 20})], "change_reason": "Tambah"})
        self.assertEqual((row.order_subtotal, row.order_total), (500000, 520000), "the rekap follows order changes")

    def test_cancelled_order_kept_but_filtered_out(self):
        order = self.make_order()
        controller = order.with_user(self.users["controller"])
        controller.write({"cancellation_reason": "Acara batal"})
        controller.action_cancel_order()
        row = self.rekap(order)
        self.assertEqual(row.order_state, "cancel")
        self.assertNotIn(row, self.default_rekap())

    def test_order_from_opportunity_and_copy_get_one_row(self):
        marketing = self.users["marketing"]
        opportunity = self.env["knr.opportunity"].with_user(marketing).create({
            "name": "Peluang Rekap", "client_id": self.client.id, "expected_datetime": "2026-12-22 03:00:00"})
        opportunity.with_user(marketing).write({"stage": "agreed"})
        action = opportunity.with_user(self.users["controller"]).action_create_order()
        form = Form(self.env["knr.order"].with_user(self.users["controller"]).with_context(action["context"]))
        with form.line_ids.new() as line:
            line.product_id = self.bakery_product
        order = form.save()
        self.assertEqual(len(self.rekap(order)), 1)
        self.assertEqual(self.rekap(order).service_datetime, order.service_datetime)
        copy_action = order.with_user(self.users["controller"]).action_copy_order()
        form = Form(self.env["knr.order"].with_user(self.users["controller"]).with_context(copy_action["context"]))
        form.service_datetime = "2027-01-05 03:00:00"
        self.assertEqual(len(self.rekap(form.save())), 1)

    def test_open_rekap_button(self):
        order = self.make_order()
        action = order.with_user(self.users["admin"]).action_open_reconciliation()
        self.assertEqual(action["res_id"], self.rekap(order).id)
        for role in ("controller", "deputy", "delivery"):
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).action_open_reconciliation()

    def test_rows_are_not_created_by_hand(self):
        order = self.make_order()
        with self.assertRaises(Exception), mute_logger("odoo.sql_db"):
            with self.cr.savepoint():
                self.env["knr.reconciliation"].with_user(self.users["admin"]).create({"order_id": order.id})

    def test_reopen_needs_admin_and_reason(self):
        order = self.make_order()
        row = self.rekap(order)
        row.action_mark_matched()
        self.assertEqual((row.result, row.checked_by, order.reconciliation_state), ("matched", self.users["admin"], "matched"))
        with self.assertRaises(UserError):
            row.action_reopen()
        row.write({"reopen_reason": "Struk POS salah dibaca"})
        for role in ("controller", "deputy", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                row.with_user(self.users[role]).action_reopen()
        row.action_reopen()
        self.assertEqual((row.result, row.checked_by, row.checked_at, row.reopen_reason), ("pending", self.env["res.users"], False, False))
        self.assertEqual(order.reconciliation_state, "pending")
        message = row.message_ids.filtered(lambda m: "dibuka kembali" in (m.body or ""))
        self.assertTrue(message)
        self.assertIn("Sesuai", message.body)
        self.assertIn("Struk POS salah dibaca", message.body)
        self.assertEqual(message.author_id, self.users["admin"].partner_id)
        with self.assertRaises(UserError, msg="a pending row cannot be reopened"):
            row.action_reopen()
        row.write({"notes": "Selisih Rp5.000"})
        row.action_mark_difference()
        self.assertEqual(row.result, "difference")

    def test_admin_without_email_can_reopen(self):
        admin = self.users["admin"]
        admin.partner_id.email = False
        row = self.rekap(self.make_order())
        row.with_user(admin).action_mark_matched()
        row.with_user(admin).write({"reopen_reason": "Salah pilih"})
        row.with_user(admin).action_reopen()
        self.assertEqual(row.result, "pending")
