from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import KnrCase


@tagged("post_install", "-at_install")
class TestShippingRuleHistory(KnrCase):
    """D-04/D-05: an order keeps the shipping rule it was priced with."""

    def new_rule(self, rate, free_km=5, days=0, name="Tarif Baru"):
        return self.env["knr.shipping.config"].with_user(self.users["admin"]).create({
            "name": name, "rate_per_km": rate, "free_distance_km": free_km,
            "effective_from": fields.Date.today() + timedelta(days=days)})

    def test_order_keeps_fee_after_rate_change(self):
        order = self.make_order(distance=10)
        self.assertEqual(order.shipping_config_id, self.shipping)
        self.assertEqual((order.shipping_fee, order.shipping_basis), (20000, "Tarif per km x jarak (Tarif Uji)"))
        with self.assertRaises(ValidationError):
            self.shipping.with_user(self.users["admin"]).write({"rate_per_km": 3000})
        self.shipping.with_user(self.users["admin"]).write({"name": "Tarif Uji 2026"})
        new_rule = self.new_rule(3000)

        order.with_user(self.users["controller"]).write({"distance_km": 12, "change_reason": "Alamat pindah gedung"})
        self.assertEqual(order.shipping_config_id, self.shipping, "an edit keeps the original rule")
        self.assertEqual(order.shipping_fee, 24000)

        later = self.make_order(distance=10)
        self.assertEqual((later.shipping_config_id, later.shipping_fee), (new_rule, 30000))

    def test_future_rule_waits_for_its_date(self):
        self.new_rule(9000, days=3, name="Tarif Bulan Depan")
        self.assertEqual(self.make_order(distance=10).shipping_config_id, self.shipping)

    def test_archived_rule_keeps_its_orders(self):
        order = self.make_order(distance=10)
        self.shipping.with_user(self.users["admin"]).active = False
        self.assertEqual(self.shipping.order_count, 1)
        self.assertFalse(self.make_order(distance=10).shipping_config_id, "no active rule")
        order.with_user(self.users["controller"]).write({"special_notes": "Tanpa kacang", "change_reason": "Permintaan klien"})
        self.assertEqual((order.shipping_config_id, order.shipping_fee), (self.shipping, 20000))

    def test_order_without_rule_picks_current_on_edit(self):
        self.shipping.active = False
        order = self.make_order(distance=10)
        self.assertEqual((order.shipping_fee, order.shipping_basis), (0, "Ketentuan ongkos kirim belum diatur"))
        rule = self.new_rule(1000)
        order.with_user(self.users["controller"]).write({"special_notes": "x", "change_reason": "Lengkapi ongkir"})
        self.assertEqual((order.shipping_config_id, order.shipping_fee), (rule, 10000))

    def test_unused_rule_stays_editable(self):
        rule = self.new_rule(3000, days=7)
        rule.write({"rate_per_km": 3500})
        self.assertEqual(rule.rate_per_km, 3500)


@tagged("post_install", "-at_install")
class TestCapacityHistory(KnrCase):
    """D-09: superseded capacity decisions stay as rows that are no longer valid."""

    def test_reconfirmation_keeps_previous_decision(self):
        order = self.make_order()
        row = order.capacity_ids
        row.with_user(self.users["bakery"]).write({"reason": "Oven sedang diperbaiki"})
        row.with_user(self.users["bakery"]).action_confirm_no()
        order.with_user(self.users["controller"]).action_reset_capacity()

        self.assertEqual(order.capacity_ids.decision, "pending")
        self.assertNotEqual(order.capacity_ids, row)
        old = order.capacity_history_ids
        self.assertEqual(old, row)
        self.assertEqual((old.active, old.decision, old.reason, old.confirmed_by), (False, "no", "Oven sedang diperbaiki", self.users["bakery"]))
        self.assertTrue(old.invalidated_at)

        self.confirm_capacity(order)
        self.assertEqual(order.state, "capacity", "only valid rows count")
        with self.assertRaises(Exception):
            old.with_user(self.users["bakery"]).write({"active": True})

    def test_dropped_department_is_archived_not_deleted(self):
        order = self.make_order(products=[self.bakery_product, self.kitchen_product])
        self.confirm_capacity(order)
        kitchen_line = order.line_ids.filtered(lambda line: line.department == "kitchen")
        order.with_user(self.users["controller"]).write({"line_ids": [(2, kitchen_line.id)], "change_reason": "Catering dibatalkan"})
        self.assertEqual(order.state, "received")
        self.assertEqual(order.capacity_ids.mapped("department"), ["bakery"])
        self.assertEqual(order.capacity_ids.decision, "pending")
        self.assertEqual(sorted(order.capacity_history_ids.mapped("department")), ["bakery", "kitchen"])
        self.assertTrue(all(row.decision == "yes" for row in order.capacity_history_ids))

    def test_pending_rows_are_not_duplicated(self):
        order = self.make_order()
        order.with_user(self.users["controller"]).action_reset_capacity()
        self.assertEqual(len(order.capacity_ids), 1)
        self.assertFalse(order.capacity_history_ids)

    def test_capacity_list_shows_valid_rows_only(self):
        order = self.make_order()
        order.capacity_ids.with_user(self.users["bakery"]).action_confirm_yes()
        order.with_user(self.users["controller"]).write({"service_datetime": "2026-12-21 03:00:00", "change_reason": "Mundur"})
        rows = self.env["knr.capacity"].with_user(self.users["bakery"]).search([("order_id", "=", order.id)])
        self.assertEqual(rows.mapped("decision"), ["pending"])
