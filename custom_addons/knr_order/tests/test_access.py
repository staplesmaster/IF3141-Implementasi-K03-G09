from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from .common import KnrCase


@tagged("post_install", "-at_install")
class TestAccessLog(KnrCase):
    """D-21 / FR-12: every account and access change is logged with who did it."""

    def setUp(self):
        super().setUp()
        self.admin = self.users["admin"]
        self.Log = self.env["knr.access.log"]
        self.group = lambda role: self.env.ref("knr_order.group_knr_" + role)

    def logs(self, user, change_type):
        return self.Log.search([("target_user_id", "=", user.id), ("change_type", "=", change_type)])

    def new_account(self):
        return self.env["res.users"].with_user(self.admin).with_context(no_reset_password=True).create({
            "name": "Petugas Baru", "login": "petugas_baru",
            "groups_id": [(6, 0, [self.env.ref("base.group_user").id, self.group("delivery").id])]})

    def test_account_creation_and_group_change(self):
        user = self.new_account()
        created = self.logs(user, "create")
        self.assertEqual((len(created), created.admin_id), (1, self.admin))
        self.assertIn("Petugas Pengiriman", created.description)

        user.with_user(self.admin).write({"groups_id": [(4, self.group("kitchen").id), (3, self.group("delivery").id)]})
        changed = self.logs(user, "groups")
        self.assertEqual((len(changed), changed.admin_id, changed.target_name), (1, self.admin, "Petugas Baru (petugas_baru)"))
        self.assertIn("Ditambahkan: Kedai Nyonya Rumah / Kepala Dapur Saji", changed.description)
        self.assertIn("Dicabut: Kedai Nyonya Rumah / Petugas Pengiriman", changed.description)

    def test_user_form_checkbox_is_logged(self):
        user = self.new_account()
        user.with_user(self.admin).write({"in_group_%d" % self.group("cake").id: True})
        self.assertIn("Kepala Cake Shop", self.logs(user, "groups").description)

    def test_group_side_membership_is_logged(self):
        user = self.new_account()
        self.group("marketing").with_user(self.admin).write({"users": [(4, user.id)]})
        self.assertIn("Kepala Marketing", self.logs(user, "groups").description)

    def test_implied_rights_count_as_group_change(self):
        user = self.new_account()
        user.with_user(self.admin).write({"groups_id": [(4, self.group("admin").id)]})
        description = self.logs(user, "groups").description
        self.assertIn("Kepala Administrasi", description)
        self.assertIn("Access Rights", description, "rights implied by Kepala Administrasi are listed too")

    def test_deactivation_and_login_change(self):
        user = self.new_account()
        user.with_user(self.admin).write({"login": "petugas_kirim"})
        self.assertEqual(self.logs(user, "login").description, "petugas_baru → petugas_kirim")
        user.with_user(self.admin).write({"active": False})
        self.assertEqual(self.logs(user, "active").description, "Akun dinonaktifkan")
        self.assertFalse(self.logs(self.users["controller"], "groups"), "unrelated accounts are not logged")

    def test_other_writes_are_not_logged(self):
        user = self.new_account()
        before = self.Log.search_count([])
        user.with_user(self.admin).write({"name": "Petugas Kirim"})
        self.assertEqual(self.Log.search_count([]), before)

    def test_log_is_read_only(self):
        row = self.logs(self.new_account(), "create").with_user(self.admin)
        self.assertTrue(row.read(["description"]))
        with self.assertRaises(UserError):
            row.write({"description": "diubah"})
        with self.assertRaises(UserError):  # AccessError is a UserError
            row.unlink()
        for role in ("controller", "deputy", "marketing"):
            with self.assertRaises(AccessError, msg=role):
                self.Log.with_user(self.users[role]).search([])


@tagged("post_install", "-at_install")
class TestSubstituteAssignment(KnrCase):
    """D-20: the Petugas Pengganti group follows the assignment period."""

    def setUp(self):
        super().setUp()
        self.today = fields.Date.today()
        self.deputy_group = self.env.ref("knr_order.group_knr_deputy")
        self.staff = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Staf Gudang", "login": "staf_gudang", "groups_id": [(6, 0, [self.env.ref("base.group_user").id])]})
        self.Assignment = self.env["knr.substitute.assignment"].with_user(self.users["admin"])

    def assign(self, start=0, end=None, user=None):
        return self.Assignment.create({
            "substitute_id": (user or self.staff).id, "replaced_id": self.users["controller"].id,
            "date_start": self.today + timedelta(days=start),
            "date_end": self.today + timedelta(days=end) if end is not None else False,
            "approved_by": "Direktur Operasional"})

    def is_deputy(self, user=None):
        return (user or self.staff).with_context(active_test=False).has_group("knr_order.group_knr_deputy")

    def test_assignment_grants_within_period_and_revokes_after(self):
        assignment = self.assign(0, 2)
        self.assertEqual(assignment.state, "active")
        self.assertTrue(assignment.is_active())
        self.assertTrue(self.is_deputy())
        log = self.env["knr.access.log"].search([("target_user_id", "=", self.staff.id), ("change_type", "=", "groups")])
        self.assertEqual(log.admin_id, self.users["admin"])
        self.assertIn("Otomatis (Penetapan Pengganti)", log.description)
        self.assertIn("Petugas Pengganti", log.description)

        self.Assignment._sync_deputy_group(day=self.today + timedelta(days=3))
        self.assertFalse(self.is_deputy())
        self.assertFalse(assignment.is_active(self.today + timedelta(days=3)))

    def test_planned_assignment_starts_on_its_date(self):
        assignment = self.assign(1, 5)
        self.assertEqual(assignment.state, "planned")
        self.assertFalse(self.is_deputy())
        self.Assignment._cron_sync_deputy_group()
        self.assertFalse(self.is_deputy())
        self.Assignment._sync_deputy_group(day=self.today + timedelta(days=1))
        self.assertTrue(self.is_deputy())

    def test_ending_early_revokes_now(self):
        assignment = self.assign(-3)
        self.assertTrue(self.is_deputy())
        assignment.write({"date_end": self.today - timedelta(days=1)})
        self.assertEqual(assignment.state, "ended")
        self.assertFalse(self.is_deputy())
        self.assertIn(assignment, self.Assignment.search([("state", "=", "ended")]))

    def test_grant_without_assignment_is_revoked(self):
        deputy = self.users["deputy"]
        self.assertTrue(self.is_deputy(deputy))
        self.assign(0)
        self.assertFalse(self.is_deputy(deputy), "the assignments decide who is Petugas Pengganti")

    def test_assignment_rules(self):
        with self.assertRaises(ValidationError):
            self.assign(2, 1)
        with self.assertRaises(ValidationError):
            self.assign(0, user=self.users["controller"])
        with self.assertRaises(ValidationError):
            self.Assignment.create({"substitute_id": self.staff.id, "replaced_id": self.users["controller"].id, "approved_by": "  "})
        assignment = self.assign(0)
        with self.assertRaises(UserError):
            assignment.unlink()
        # The sync made staff the only Petugas Pengganti, so staff stands in for that role here.
        for user in (self.users["controller"], self.staff):
            self.assertTrue(assignment.with_user(user).read(["state"]), user.login)
            with self.assertRaises(AccessError, msg=user.login):
                self.env["knr.substitute.assignment"].with_user(user).create({
                    "substitute_id": self.staff.id, "replaced_id": self.users["controller"].id, "approved_by": "X"})
