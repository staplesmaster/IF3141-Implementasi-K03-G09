from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged

from .common import ROLES, KnrCase


@tagged("post_install", "-at_install")
class TestCakeShopVerification(KnrCase):
    """Q-01: Kepala Cake Shop records a verification result that does not block production."""

    def test_only_cake_shop_records_verification(self):
        order = self.make_order()
        self.assertEqual(order.cake_check, "pending")
        for role in set(ROLES) - {"cake"}:
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).action_cake_ok()
        with self.assertRaises(UserError, msg="direct write"):
            order.with_user(self.users["controller"]).write({"cake_check": "ok"})
        order.with_user(self.users["cake"]).action_cake_ok("Rincian lengkap")
        self.assertEqual((order.cake_check, order.cake_check_note, order.cake_checked_by), ("ok", "Rincian lengkap", self.users["cake"]))
        self.assertTrue(order.cake_checked_at)

    def test_issue_needs_note_and_notifies_order_desk(self):
        order = self.make_order()
        cake = self.users["cake"]
        with self.assertRaises(UserError):
            order.with_user(cake).action_cake_issue("  ")
        order.with_user(cake).action_cake_issue("Jam layanan bentrok dengan acara lain")
        self.assertEqual(order.cake_check, "issue")
        message = order.message_ids.filtered(lambda m: "Perlu Perbaikan" in (m.body or ""))[:1]
        self.assertEqual(message.author_id, cake.partner_id)
        self.assertIn(self.users["controller"].partner_id, message.partner_ids)
        self.assertIn(self.users["deputy"].partner_id, message.partner_ids)
        self.assertNotIn(self.users["bakery"].partner_id, message.partner_ids)

    def test_dialog_records_result(self):
        order = self.make_order()
        dialog = self.env["knr.cake.check"].with_user(self.users["cake"]).with_context(default_order_id=order.id, default_result="issue")
        with self.assertRaises(UserError):
            dialog.create({}).action_confirm()
        dialog.create({"note": "Alamat kurang lengkap"}).action_confirm()
        self.assertEqual((order.cake_check, order.cake_check_note), ("issue", "Alamat kurang lengkap"))

    def test_production_goes_ahead_while_unverified(self):
        order = self.make_order()
        self.confirm_capacity(order)
        order.with_user(self.users["bakery"]).action_start_production()
        self.assertEqual((order.state, order.cake_check), ("produced", "pending"))

    def test_product_or_time_change_resets_verification(self):
        order = self.make_order()
        controller = order.with_user(self.users["controller"])
        order.with_user(self.users["cake"]).action_cake_ok()
        controller.write({"special_notes": "Tanpa kacang", "change_reason": "Permintaan klien"})
        self.assertEqual(order.cake_check, "ok", "a note change keeps the verification")
        controller.write({"service_datetime": "2026-12-21 03:00:00", "change_reason": "Jadwal dimundurkan"})
        self.assertEqual(order.cake_check, "pending")
        self.assertFalse(order.cake_checked_by)
        order.with_user(self.users["cake"]).action_cake_ok()
        controller.write({"line_ids": [(1, order.line_ids.id, {"quantity": 20})], "change_reason": "Tambah jumlah"})
        self.assertEqual(order.cake_check, "pending")

    def test_closed_order_cannot_be_verified(self):
        order = self.make_order()
        order.with_user(self.users["controller"]).write({"cancellation_reason": "Batal"})
        order.with_user(self.users["controller"]).action_cancel_order()
        with self.assertRaises(UserError):
            order.with_user(self.users["cake"]).action_cake_ok()


@tagged("post_install", "-at_install")
class TestDepartmentProduction(KnrCase):
    """Q-05: each department marks its own part; Diproduksi needs every department."""

    def setUp(self):
        super().setUp()
        self.order = self.make_order(products=[self.bakery_product, self.kitchen_product])
        self.confirm_capacity(self.order)

    def row(self, department):
        return self.order.capacity_ids.filtered(lambda c: c.department == department)

    def test_one_department_leaves_order_in_capacity(self):
        bakery = self.users["bakery"]
        self.assertTrue(self.order.with_user(bakery).can_mark_production)
        self.order.with_user(bakery).action_start_production()
        self.assertEqual(self.order.state, "capacity")
        self.assertEqual((self.row("bakery").production_done, self.row("bakery").produced_by), (True, bakery))
        self.assertFalse(self.row("kitchen").production_done)
        self.assertEqual(self.order.production_progress, "Bakery: Selesai, Dapur Saji: Belum")
        self.assertFalse(self.order.with_user(bakery).can_mark_production)
        with self.assertRaises(UserError):
            self.order.with_user(bakery).action_start_production()
        with self.assertRaises(UserError):
            self.row("bakery").with_user(bakery).write({"production_done": False})

    def test_both_departments_reach_produced(self):
        self.order.with_user(self.users["kitchen"]).action_start_production()
        self.order.with_user(self.users["bakery"]).action_start_production()
        self.assertEqual(self.order.state, "produced")
        self.assertTrue(all(self.order.capacity_ids.mapped("production_done")))

    def test_return_to_received_clears_marks(self):
        self.order.with_user(self.users["bakery"]).action_start_production()
        self.order.with_user(self.users["controller"]).write({
            "line_ids": [(1, self.order.line_ids[0].id, {"quantity": 30})], "change_reason": "Tambah jumlah"})
        self.assertEqual(self.order.state, "received")
        self.assertFalse(any(self.order.capacity_ids.mapped("production_done")))
        self.assertFalse(self.row("bakery").produced_by)

    def test_production_report_shows_progress(self):
        self.order.with_user(self.users["kitchen"]).action_start_production()
        report = self.env["knr.production.report"].with_user(self.users["bakery"]).create({"service_date": "2026-12-20", "department": "bakery"})
        self.assertEqual(report.order_ids.production_progress, "Bakery: Belum, Dapur Saji: Selesai")


@tagged("post_install", "-at_install")
class TestOrderCopy(KnrCase):
    """Q-02: the copy opens an unsaved, pre-filled form with current catalogue prices."""

    def test_copy_opens_unsaved_form_at_current_prices(self):
        source = self.make_order(products=[self.bakery_product, self.kitchen_product], special_notes="Tanpa kacang")
        self.bakery_product.price = 27500
        count = self.env["knr.order"].search_count([])
        action = source.with_user(self.users["deputy"]).action_copy_order()
        self.assertEqual(self.env["knr.order"].search_count([]), count, "opening the copy creates no order")
        self.assertEqual(action["res_model"], "knr.order")
        self.assertFalse(action.get("res_id"))

        form = Form(self.env["knr.order"].with_user(self.users["deputy"]).with_context(action["context"]))
        self.assertFalse(form.service_datetime, "the service date must be entered again")
        self.assertEqual((form.client_id, form.distance_km, form.special_notes), (self.client, source.distance_km, "Tanpa kacang"))
        form.service_datetime = "2027-01-10 03:00:00"
        copy = form.save()

        self.assertEqual(copy.state, "received")
        self.assertNotEqual(copy.name, source.name)
        self.assertEqual(copy.copied_from_id, source)
        prices = {line.product_id: line.unit_price for line in copy.line_ids}
        self.assertEqual(prices, {self.bakery_product: 27500, self.kitchen_product: 40000})
        self.assertEqual(copy.line_ids.mapped("quantity"), [10, 10])
        self.assertEqual(len(copy.capacity_ids), 2)
        with self.assertRaises(UserError):
            copy.with_user(self.users["controller"]).write({"copied_from_id": False})

    def test_archived_products_are_left_out(self):
        source = self.make_order(products=[self.bakery_product, self.kitchen_product])
        self.kitchen_product.active = False
        action = source.with_user(self.users["controller"]).action_copy_order()
        lines = action["context"]["default_line_ids"]
        self.assertEqual([vals["product_id"] for _cmd, _id, vals in lines], [self.bakery_product.id])
        self.bakery_product.active = False
        with self.assertRaises(UserError):
            source.with_user(self.users["controller"]).action_copy_order()


@tagged("post_install", "-at_install")
class TestTemporaryForm(KnrCase):
    """Q-10: an order taken on a paper form during an outage names the form's approver."""

    def test_form_number_needs_approver(self):
        with self.assertRaises(ValidationError):
            self.make_order(temporary_form_no="FS-001")
        order = self.make_order(temporary_form_no="FS-001", temporary_form_approver_id=self.users["cake"].id)
        self.assertEqual(order.temporary_form_approver_id, self.users["cake"])

    def test_approver_change_is_recorded(self):
        order = self.make_order(temporary_form_no="FS-002", temporary_form_approver_id=self.users["cake"].id)
        controller = order.with_user(self.users["controller"])
        with self.assertRaises(ValidationError):
            controller.write({"temporary_form_approver_id": False, "change_reason": "Salah isi"})
        controller.write({"temporary_form_approver_id": self.users["bakery"].id, "change_reason": "Penyetuju sebenarnya Kepala Bakery"})
        history = order.history_ids.filtered(lambda h: h.description == "Penyetuju sebenarnya Kepala Bakery")
        self.assertIn(self.users["bakery"].name, history.new_summary)
        self.assertIn(self.users["cake"].name, history.old_summary)
