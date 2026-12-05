from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import ROLES, KnrCase

CONTACT_FIELDS = ["contact_name", "phone", "email", "address"]


@tagged("post_install", "-at_install")
class TestRoleMatrix(KnrCase):
    """QR-02: each role may do what the role matrix allows and nothing more."""

    def test_client_entry(self):
        client_vals = {"name": "Klien Baru", "contact_name": "A", "phone": "0812"}
        for role in ("controller", "admin"):
            self.env["knr.client"].with_user(self.users[role]).create(dict(client_vals, name="Klien " + role))
        for role in ("deputy", "cake", "bakery", "kitchen", "delivery", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                self.env["knr.client"].with_user(self.users[role]).create(dict(client_vals, name="Klien " + role))
        # A possible duplicate only warns (Q-08): saving the same name and phone is allowed.
        self.env["knr.client"].with_user(self.users["controller"]).create({"name": self.client.name, "contact_name": "B", "phone": self.client.phone})

    def test_contact_fields_restricted(self):
        for role in ("controller", "deputy", "admin", "marketing", "delivery"):
            self.assertTrue(self.client.with_user(self.users[role]).read(CONTACT_FIELDS), role)
        for role in ("cake", "bakery", "kitchen"):
            client = self.client.with_user(self.users[role])
            self.assertEqual(client.read(["name"])[0]["name"], self.client.name, role)
            with self.assertRaises(AccessError, msg=role):
                client.read(CONTACT_FIELDS)
        order = self.make_order()
        delivery_order = order.with_user(self.users["delivery"])
        self.assertEqual((delivery_order.client_contact_name, delivery_order.client_phone), (self.client.contact_name, self.client.phone))
        with self.assertRaises(AccessError):
            order.with_user(self.users["bakery"]).read(["client_phone"])

    def test_order_entry_and_copy(self):
        for role in ("controller", "deputy"):
            self.assertEqual(self.make_order(user=self.users[role]).state, "received")
        order = self.make_order()
        for role in ("admin", "cake", "bakery", "kitchen", "delivery", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                self.make_order(user=self.users[role])
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).action_copy_order()
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).write({"special_notes": "x", "change_reason": "x"})

    def test_every_role_opens_an_order(self):
        order = self.make_order(products=[self.bakery_product, self.kitchen_product])
        for role in ROLES:
            data = order.with_user(self.users[role]).web_read({
                "name": {}, "state": {}, "line_ids": {"fields": {"product_id": {}, "quantity": {}}},
                "capacity_ids": {"fields": {"department": {}, "decision": {}}}, "history_ids": {"fields": {"description": {}}},
            })
            self.assertEqual(len(data[0]["capacity_ids"]), 2, role)

    def test_manual_shipping_is_kepala_administrasi_only(self):
        self.assertFalse(self.env.ref("knr_order.group_knr_authorized", raise_if_not_found=False))
        order = self.make_order()
        vals = {"manual_shipping": True, "manual_shipping_amount": 5000, "manual_shipping_reason": "Lokasi khusus"}
        for role in ("controller", "deputy", "cake", "bakery", "kitchen", "delivery", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).write(vals)
        order.with_user(self.users["admin"]).write(vals)
        self.assertEqual(order.shipping_fee, 5000)
        self.assertEqual(order.shipping_basis, "Penyesuaian manual oleh Kepala Administrasi")
        self.assertTrue(order.history_ids.filtered(lambda h: h.description == "Lokasi khusus"))

    def test_capacity_and_fulfilment_steps(self):
        order = self.make_order(products=[self.bakery_product, self.kitchen_product])
        bakery_row = order.capacity_ids.filtered(lambda c: c.department == "bakery")
        for role in ("controller", "kitchen", "cake", "delivery"):
            with self.assertRaises(UserError, msg=role):
                bakery_row.with_user(self.users[role]).action_confirm_yes()
        self.confirm_capacity(order)
        self.assertEqual(order.state, "capacity")
        for role in ("controller", "delivery", "cake"):
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).action_start_production()
        order.with_user(self.users["bakery"]).action_start_production()
        self.assertEqual(order.state, "capacity")
        order.with_user(self.users["kitchen"]).action_start_production()
        self.assertEqual(order.state, "produced")
        for role in ("controller", "bakery"):
            with self.assertRaises(AccessError, msg=role):
                order.with_user(self.users[role]).action_mark_sent()
        order.with_user(self.users["delivery"]).action_mark_sent()
        order.with_user(self.users["delivery"]).action_mark_done()
        self.assertEqual(order.state, "done")

    def test_reconciliation_is_kepala_administrasi_only(self):
        for role in ("controller", "deputy", "marketing", "delivery"):
            with self.assertRaises(AccessError, msg=role):
                self.env["knr.reconciliation"].with_user(self.users[role]).search([])

    def test_kepala_administrasi_manages_accounts(self):
        admin = self.users["admin"]
        self.assertTrue(admin.has_group("base.group_erp_manager"))
        self.assertTrue(admin.has_group("base.group_allow_export"))
        new_user = self.env["res.users"].with_user(admin).with_context(no_reset_password=True).create({
            "name": "Petugas Baru", "login": "petugas_baru",
            "groups_id": [(6, 0, [self.env.ref("base.group_user").id, self.env.ref("knr_order.group_knr_delivery").id])],
        })
        self.assertTrue(new_user.has_group("knr_order.group_knr_delivery"))
        for role in ("controller", "deputy", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                self.env["res.users"].with_user(self.users[role]).create({"name": "X", "login": "x_" + role})
