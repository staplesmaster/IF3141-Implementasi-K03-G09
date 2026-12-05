from odoo.tests.common import TransactionCase, new_test_user

ROLES = ("controller", "deputy", "admin", "cake", "bakery", "kitchen", "delivery", "marketing")


class KnrCase(TransactionCase):
    """Shared fixture: one non-superuser account per KNR role plus master data."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ctx = {"no_reset_password": True, "mail_create_nosubscribe": True}
        cls.users = {
            role: new_test_user(cls.env, login="knr_" + role, groups="base.group_user,knr_order.group_knr_" + role,
                                email="knr_%s@knr.test" % role, context=ctx)
            for role in ROLES
        }
        # A plain login such as "controller" leaves the account without an email address.
        cls.controller_no_email = new_test_user(cls.env, login="knr_controller_noemail",
                                                groups="base.group_user,knr_order.group_knr_controller", context=ctx)
        cls.controller_no_email.partner_id.email = False
        cls.env["knr.shipping.config"].search([]).write({"active": False})
        cls.shipping = cls.env["knr.shipping.config"].create({"name": "Tarif Uji", "rate_per_km": 2000, "free_distance_km": 5})
        cls.client = cls.env["knr.client"].create({
            "name": "Klien Uji KNR", "contact_name": "Narahubung", "phone": "080000000001",
            "email": "klien@knr.test", "address": "Jl. Uji 1", "partnership": "regular",
        })
        cls.partner_client = cls.env["knr.client"].create({
            "name": "Klien Mitra Uji", "contact_name": "Mitra", "phone": "080000000002",
            "address": "Jl. Uji 2", "partnership": "partner",
        })
        cls.bakery_product = cls.env["knr.product"].create({
            "name": "Snack Box Uji", "category": "snack", "uom": "box", "price": 25000, "department": "bakery"})
        cls.kitchen_product = cls.env["knr.product"].create({
            "name": "Nasi Box Uji", "category": "catering", "uom": "box", "price": 40000, "department": "kitchen"})

    def as_(self, role, records):
        return records.with_user(self.users[role])

    def make_order(self, products=None, user=None, client=None, distance=7.0, **vals):
        products = products or [self.bakery_product]
        values = {
            "client_id": (client or self.client).id,
            "service_datetime": "2026-12-20 03:00:00",
            "delivery_address": "Jl. Uji 1",
            "distance_km": distance,
            "line_ids": [(0, 0, {"product_id": p.id, "quantity": 10, "unit_price": p.price}) for p in products],
        }
        values.update(vals)
        return self.env["knr.order"].with_user(user or self.users["controller"]).create(values)

    def confirm_capacity(self, order):
        for capacity in order.capacity_ids:
            role = "bakery" if capacity.department == "bakery" else "kitchen"
            capacity.with_user(self.users[role]).action_confirm_yes()
