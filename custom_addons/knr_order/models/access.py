"""FR-12: account change log (D-21) and substitute assignments (D-20)."""
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

CHANGE_TYPES = [("create", "Akun Dibuat"), ("groups", "Grup Berubah"), ("active", "Status Aktif"), ("login", "Login Berubah")]
# Fields of res.users whose change is an access change. Odoo's user form also writes
# groups through reified fields named in_group_<id> and sel_groups_<id>_<id>.
_WATCHED_USER_FIELDS = {"groups_id", "active", "login"}
_SYNC_SOURCE = "Penetapan Pengganti"


def _touches_access(vals):
    return any(key in _WATCHED_USER_FIELDS or key.startswith(("in_group_", "sel_groups_")) for key in vals)


class KnrAccessLog(models.Model):
    """LogPerubahanAkun: written by the system only, read by Kepala Administrasi."""
    _name = "knr.access.log"
    _description = "Log Perubahan Akun"
    _order = "changed_at desc, id desc"
    _rec_name = "target_name"

    changed_at = fields.Datetime(string="Waktu", required=True, default=fields.Datetime.now, readonly=True)
    admin_id = fields.Many2one("res.users", string="Diubah Oleh", readonly=True, ondelete="set null")
    target_user_id = fields.Many2one("res.users", string="Akun", readonly=True, ondelete="set null")
    target_name = fields.Char(string="Nama Akun", readonly=True, help="Disimpan agar log tetap terbaca bila akun dihapus.")
    change_type = fields.Selection(CHANGE_TYPES, string="Jenis Perubahan", required=True, readonly=True)
    description = fields.Text(string="Keterangan", readonly=True)

    def write(self, vals):
        raise UserError(_("Log perubahan akun tidak dapat diubah."))

    def unlink(self):
        if not self.env.su:
            raise UserError(_("Log perubahan akun tidak dapat dihapus."))
        return super().unlink()

    @api.model
    def _record(self, user, change_type, description):
        """LogPerubahanAkun.catat(): one row per account and kind of change."""
        source = self.env.context.get("knr_access_log_source")
        if source:
            description = _("Otomatis (%s): %s") % (source, description)
        return self.sudo().create({
            "admin_id": self.env.uid, "target_user_id": user.id, "target_name": "%s (%s)" % (user.name, user.login),
            "change_type": change_type, "description": description,
        })


class ResUsers(models.Model):
    _inherit = "res.users"

    def _knr_access_snapshot(self):
        users = self.sudo().with_context(active_test=False)
        users.invalidate_recordset(["groups_id", "active", "login"])
        return {user.id: (frozenset(user.groups_id.ids), user.active, user.login) for user in users}

    def _knr_log_access_changes(self, before):
        Groups = self.env["res.groups"].sudo()
        Log = self.env["knr.access.log"]
        users = self.browse(list(before)).sudo().with_context(active_test=False)
        after = users._knr_access_snapshot()
        for user in users:
            old_groups, old_active, old_login = before[user.id]
            new_groups, new_active, new_login = after[user.id]
            if old_groups != new_groups:
                parts = []
                added, removed = Groups.browse(sorted(new_groups - old_groups)), Groups.browse(sorted(old_groups - new_groups))
                if added:
                    parts.append(_("Ditambahkan: %s") % ", ".join(sorted(added.mapped("full_name"))))
                if removed:
                    parts.append(_("Dicabut: %s") % ", ".join(sorted(removed.mapped("full_name"))))
                Log._record(user, "groups", "\n".join(parts))
            if old_active != new_active:
                Log._record(user, "active", _("Akun diaktifkan") if new_active else _("Akun dinonaktifkan"))
            if old_login != new_login:
                Log._record(user, "login", "%s → %s" % (old_login, new_login))

    @api.model_create_multi
    def create(self, vals_list):
        users = super().create(vals_list)
        Log = self.env["knr.access.log"]
        for user in users.sudo():
            groups = ", ".join(sorted(user.groups_id.mapped("full_name")))
            Log._record(user, "create", _("Login: %s\nGrup: %s") % (user.login, groups or "-"))
        return users

    def write(self, vals):
        if not _touches_access(vals):
            return super().write(vals)
        before = self._knr_access_snapshot()
        result = super().write(vals)
        self._knr_log_access_changes(before)
        return result


class ResGroups(models.Model):
    _inherit = "res.groups"

    def write(self, vals):
        # Membership edited from the group side, or rights implied by another group.
        if not {"users", "implied_ids"}.intersection(vals):
            return super().write(vals)
        user_ids = set(self.sudo().with_context(active_test=False).users.ids)
        for command in vals.get("users") or []:
            if command[0] in (1, 2, 3, 4):
                user_ids.add(command[1])
            elif command[0] == 6:
                user_ids.update(command[2])
        Users = self.env["res.users"].browse(sorted(user_ids))
        before = Users._knr_access_snapshot()
        result = super().write(vals)
        Users._knr_log_access_changes(before)
        return result


class KnrSubstituteAssignment(models.Model):
    """PenetapanPengganti: who substitutes for which Controller, for which period, approved by whom.

    The active assignments decide who is in Petugas Pengganti. The group is synced
    whenever an assignment is saved and once a day by a scheduled action.
    """
    _name = "knr.substitute.assignment"
    _description = "Penetapan Petugas Pengganti"
    _inherit = ["mail.thread"]
    _order = "date_start desc, id desc"

    substitute_id = fields.Many2one("res.users", string="Petugas Pengganti", required=True, tracking=True, ondelete="restrict",
                                    domain=[("share", "=", False)])
    replaced_id = fields.Many2one("res.users", string="Menggantikan", required=True, tracking=True, ondelete="restrict",
                                  domain=lambda self: [("groups_id", "in", self.env.ref("knr_order.group_knr_controller").ids)])
    date_start = fields.Date(string="Tanggal Mulai", required=True, default=fields.Date.context_today, tracking=True)
    date_end = fields.Date(string="Tanggal Selesai", tracking=True, help="Kosongkan bila penetapan berlaku sampai diakhiri.")
    approved_by = fields.Char(string="Disahkan Oleh", required=True, tracking=True)
    note = fields.Text(string="Keterangan")
    state = fields.Selection([("planned", "Terjadwal"), ("active", "Berlaku"), ("ended", "Berakhir")], string="Status",
                             compute="_compute_state", search="_search_state")

    @api.depends("date_start", "date_end")
    @api.depends_context("tz")
    def _compute_state(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.date_start and rec.date_start > today:
                rec.state = "planned"
            elif rec.date_end and rec.date_end < today:
                rec.state = "ended"
            else:
                rec.state = "active"

    def _search_state(self, operator, value):
        if operator not in ("=", "!=", "in", "not in"):
            raise UserError(_("Operator pencarian status tidak didukung."))
        values = {value} if isinstance(value, str) else set(value)
        today = fields.Date.context_today(self)
        domains = {
            "planned": [("date_start", ">", today)],
            "active": [("date_start", "<=", today), "|", ("date_end", "=", False), ("date_end", ">=", today)],
            "ended": [("date_end", "<", today)],
        }
        ids = set()
        for state in values:
            ids |= set(self.search(domains.get(state, [("id", "=", 0)])).ids)
        return [("id", "in" if operator in ("=", "in") else "not in", list(ids))]

    @api.depends("substitute_id", "replaced_id", "date_start", "date_end")
    def _compute_display_name(self):
        for rec in self:
            period = "%s - %s" % (rec.date_start or "", rec.date_end or _("selesai belum ditentukan"))
            rec.display_name = _("%(sub)s menggantikan %(rep)s (%(period)s)", sub=rec.substitute_id.name or "", rep=rec.replaced_id.name or "", period=period)

    def is_active(self, day=None):
        """PenetapanPengganti.isAktif()."""
        self.ensure_one()
        day = day or fields.Date.context_today(self)
        return self.date_start <= day and (not self.date_end or self.date_end >= day)

    @api.constrains("substitute_id", "replaced_id", "date_start", "date_end", "approved_by")
    def _check_assignment(self):
        for rec in self:
            if rec.substitute_id == rec.replaced_id:
                raise ValidationError(_("Petugas pengganti tidak dapat menggantikan dirinya sendiri."))
            if rec.date_end and rec.date_end < rec.date_start:
                raise ValidationError(_("Tanggal selesai tidak boleh sebelum tanggal mulai."))
            if not (rec.approved_by or "").strip():
                raise ValidationError(_("Nama pengesah penetapan wajib diisi."))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self._sync_deputy_group()
        return records

    def write(self, vals):
        result = super().write(vals)
        self._sync_deputy_group()
        return result

    def unlink(self):
        raise UserError(_("Penetapan pengganti tidak dapat dihapus. Isi Tanggal Selesai untuk mengakhirinya."))

    @api.model
    def _sync_deputy_group(self, day=None):
        """Grant Petugas Pengganti to the substitutes of active assignments and revoke it from everyone else."""
        day = day or fields.Date.context_today(self)
        group = self.env.ref("knr_order.group_knr_deputy").sudo()
        assignments = self.sudo().search([("date_start", "<=", day), "|", ("date_end", "=", False), ("date_end", ">=", day)])
        wanted = assignments.substitute_id.filtered("active")
        current = group.with_context(active_test=False).users
        commands = [(4, user.id) for user in wanted - current] + [(3, user.id) for user in current - wanted]
        if commands:
            group.with_context(knr_access_log_source=_SYNC_SOURCE).write({"users": commands})
        return True

    @api.model
    def _cron_sync_deputy_group(self):
        # The scheduler runs as a user without a timezone; dates follow the business's local day.
        tz = self.env.context.get("tz") or self.env.ref("base.user_admin").sudo().tz or "Asia/Jakarta"
        return self.with_context(tz=tz)._sync_deputy_group()
