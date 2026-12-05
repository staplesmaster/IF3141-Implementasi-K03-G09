import json
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models, _
from odoo.exceptions import UserError, AccessError, ValidationError
from odoo.tools.misc import clean_context

from .master import CLIENT_CONTACT_GROUPS


# Only parent order operations may mutate items; an RPC context cannot forge this token.
_LINE_EDIT_TOKEN = object()
ORDER_STATES = [
    ("received", "Diterima"), ("capacity", "Kapasitas Dikonfirmasi"),
    ("produced", "Diproduksi"), ("sent", "Dikirim"), ("done", "Selesai"),
]
DEPARTMENTS = [("bakery", "Bakery"), ("kitchen", "Dapur Saji")]
DEPARTMENT_ORDER = [dept for dept, _label in DEPARTMENTS]
DEPARTMENT_GROUPS = {"bakery": "knr_order.group_knr_bakery", "kitchen": "knr_order.group_knr_kitchen"}
CAKE_CHECK_RESULTS = [("pending", "Belum Diperiksa"), ("ok", "Sesuai"), ("issue", "Perlu Perbaikan")]
CAKE_CHECK_FIELDS = ("cake_check", "cake_check_note", "cake_checked_by", "cake_checked_at")
# Events routed to the order desk (Controller and Pengganti) instead of Cake Shop and production.
ORDER_DESK_EVENTS = ("rejected", "cake_issue")


def _own_departments(user):
    return {dept for dept, group in DEPARTMENT_GROUPS.items() if user.has_group(group)}


def _service_date_domain(service_date, timezone):
    if not service_date:
        return [("id", "=", 0)]
    day = fields.Date.to_date(service_date)
    zone = pytz.timezone(timezone or "UTC")
    start = zone.localize(datetime.combine(day, time.min)).astimezone(pytz.UTC).replace(tzinfo=None)
    end = zone.localize(datetime.combine(day + timedelta(days=1), time.min)).astimezone(pytz.UTC).replace(tzinfo=None)
    return [("service_datetime", ">=", start), ("service_datetime", "<", end)]


class KnrOrder(models.Model):
    _name = "knr.order"
    _description = "Pesanan Institusi"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "service_datetime desc, id desc"

    name = fields.Char(string="Nomor Pesanan", required=True, copy=False, readonly=True, default="New", tracking=True)
    client_id = fields.Many2one("knr.client", string="Klien Institusi", required=True, tracking=True, domain=[("active", "=", True)])
    line_ids = fields.One2many("knr.order.line", "order_id", string="Produk Pesanan", copy=True)
    service_datetime = fields.Datetime(string="Tanggal dan Jam Layanan", required=True, tracking=True)
    delivery_address = fields.Text(string="Alamat Tujuan", required=True)
    client_contact_name = fields.Char(related="client_id.contact_name", string="Narahubung Penerima", groups=CLIENT_CONTACT_GROUPS)
    client_phone = fields.Char(related="client_id.phone", string="Kontak Penerima", groups=CLIENT_CONTACT_GROUPS)
    distance_km = fields.Float(string="Jarak Pengiriman (km)", required=True, default=0)
    shipping_fee = fields.Monetary(string="Ongkos Kirim", compute="_compute_amounts", store=True, tracking=True)
    shipping_basis = fields.Char(string="Dasar Ongkos Kirim", compute="_compute_amounts", store=True)
    shipping_config_id = fields.Many2one("knr.shipping.config", string="Ketentuan Ongkos Kirim", readonly=True, copy=False, ondelete="restrict",
                                         help="Ketentuan yang dipakai pesanan ini. Ditetapkan saat pesanan dibuat dan tidak berubah ketika tarif baru berlaku.")
    manual_shipping = fields.Boolean(string="Penyesuaian Manual")
    manual_shipping_amount = fields.Monetary(string="Ongkos Kirim Manual")
    change_reason = fields.Char(string="Alasan Perubahan", copy=False)
    manual_shipping_reason = fields.Char(string="Alasan Penyesuaian Ongkir")
    special_notes = fields.Text(string="Catatan Khusus")
    temporary_form_no = fields.Char(string="Nomor Formulir Sementara", copy=False)
    temporary_form_approver_id = fields.Many2one("res.users", string="Formulir Disetujui Oleh", copy=False, tracking=True, domain=[("share", "=", False)])
    cake_check = fields.Selection(CAKE_CHECK_RESULTS, string="Verifikasi Cake Shop", default="pending", required=True, copy=False, tracking=True)
    cake_check_note = fields.Text(string="Catatan Verifikasi", copy=False, tracking=True)
    cake_checked_by = fields.Many2one("res.users", string="Diverifikasi Oleh", readonly=True, copy=False)
    cake_checked_at = fields.Datetime(string="Waktu Verifikasi", readonly=True, copy=False)
    copied_from_id = fields.Many2one("knr.order", string="Disalin dari Pesanan", readonly=True, copy=False)
    production_progress = fields.Char(string="Progres Produksi", compute="_compute_production_progress")
    can_mark_production = fields.Boolean(compute="_compute_production_progress")
    received_at = fields.Datetime(string="Waktu Penerimaan", default=fields.Datetime.now, readonly=True, copy=False)
    recorder_id = fields.Many2one("res.users", string="Pencatat", default=lambda self: self.env.user, readonly=True, copy=False)
    state = fields.Selection(ORDER_STATES + [("cancel", "Dibatalkan")], string="Status", default="received", required=True, tracking=True, copy=False)
    subtotal = fields.Monetary(string="Nilai Pesanan", compute="_compute_amounts", store=True)
    total = fields.Monetary(string="Total", compute="_compute_amounts", store=True)
    currency_id = fields.Many2one("res.currency", default=lambda self: self.env.company.currency_id)
    capacity_ids = fields.One2many("knr.capacity", "order_id", string="Konfirmasi Kapasitas")
    capacity_history_ids = fields.One2many("knr.capacity", "order_id", string="Riwayat Konfirmasi", domain=[("active", "=", False)], context={"active_test": False})
    history_ids = fields.One2many("knr.order.history", "order_id", string="Riwayat Perubahan")
    cancellation_reason = fields.Text(string="Alasan Pembatalan", tracking=True, copy=False)
    delivery_datetime = fields.Datetime(string="Waktu Dikirim", readonly=True, copy=False)
    completion_datetime = fields.Datetime(string="Waktu Selesai", readonly=True, copy=False)
    reconciliation_ids = fields.One2many("knr.reconciliation", "order_id", copy=False)
    reconciliation_state = fields.Selection([("pending", "Belum Dicocokkan"), ("matched", "Sesuai"), ("difference", "Selisih")], compute="_compute_reconciliation_state", store=True, string="Pencocokan Pembayaran", tracking=True)
    opportunity_id = fields.Many2one("knr.opportunity", string="Asal Peluang", copy=False, readonly=True)

    _sql_constraints = [("opportunity_unique", "unique(opportunity_id)", "Peluang ini sudah memiliki pesanan.")]

    @api.depends("reconciliation_ids.result")
    def _compute_reconciliation_state(self):
        for order in self:
            order.reconciliation_state = order.reconciliation_ids[:1].result or "pending"

    @api.depends("state", "capacity_ids.department", "capacity_ids.production_done")
    @api.depends_context("uid")
    def _compute_production_progress(self):
        labels = dict(DEPARTMENTS)
        own = _own_departments(self.env.user)
        for order in self:
            rows = order.capacity_ids.sorted(lambda row: DEPARTMENT_ORDER.index(row.department))
            order.production_progress = ", ".join(
                "%s: %s" % (labels[row.department], _("Selesai") if row.production_done else _("Belum")) for row in rows) or False
            order.can_mark_production = order.state == "capacity" and any(
                row.department in own and not row.production_done for row in rows)

    def _is_order_operator(self):
        return self.env.user.has_group("knr_order.group_knr_controller") or self.env.user.has_group("knr_order.group_knr_deputy")

    @api.model_create_multi
    def create(self, vals_list):
        if not self._is_order_operator():
            raise AccessError(_("Hanya Controller atau Petugas Pengganti yang dapat mencatat pesanan."))
        # Readonly fields are not sent by the form, so values passed as default_* context
        # (opportunity conversion, order copy) are applied here.
        defaults = self.default_get(["opportunity_id", "client_id", "copied_from_id"])
        for vals in vals_list:
            for key, value in defaults.items():
                vals.setdefault(key, value)
            if vals.get("state", "received") != "received" or vals.get("cake_check", "pending") != "pending" or any(vals.get(key) for key in ("delivery_datetime", "completion_datetime", "capacity_ids", "history_ids", "reconciliation_ids", "cancellation_reason", "cake_check_note", "cake_checked_by", "cake_checked_at")):
                raise UserError(_("Pesanan baru harus dimulai dari Diterima tanpa data operasional lama."))
            if vals.get("reconciliation_state", "pending") != "pending":
                raise UserError(_("Pesanan baru belum dicocokkan."))
            if any(key in vals for key in ("manual_shipping", "manual_shipping_amount", "manual_shipping_reason")) and not self.env.user.has_group("knr_order.group_knr_admin"):
                if vals.get("manual_shipping") or vals.get("manual_shipping_amount") or vals.get("manual_shipping_reason"):
                    raise AccessError(_("Penyesuaian ongkos kirim hanya dapat dilakukan Kepala Administrasi."))
            if vals.get("opportunity_id"):
                opportunity = self.env["knr.opportunity"].browse(vals["opportunity_id"])
                if opportunity.stage != "agreed" or opportunity.client_id.id != vals.get("client_id"):
                    raise UserError(_("Peluang harus Disepakati dan menggunakan klien yang sama."))
                if opportunity.order_id:
                    raise UserError(_("Peluang ini sudah memiliki pesanan."))
            vals.update(state="received", received_at=fields.Datetime.now(), recorder_id=self.env.uid,
                        shipping_config_id=self.env["knr.shipping.config"]._current().id)
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("knr.order") or "New"
        records = super(KnrOrder, self.with_context(knr_line_edit=_LINE_EDIT_TOKEN)).create(vals_list).with_env(self.env)
        # Q-13: every order is listed in the rekap from the start. clean_context keeps the
        # form's default_* keys (e.g. default_service_datetime) off the rekap's related fields.
        self.env["knr.reconciliation"].sudo().with_context(clean_context(self.env.context)).create([{"order_id": rec.id} for rec in records])
        for rec in records:
            rec._create_capacity_rows()
            rec._notify_event("new", _("Pesanan dibuat dengan status Diterima."))
        return records

    def _create_capacity_rows(self):
        self._sync_capacity_rows()

    def _sync_capacity_rows(self, reset=False):
        for order in self:
            departments = set(order.line_ids.mapped("product_id.department"))
            # D-09: a dropped department or a decision that no longer holds is kept as
            # history (archived, "Masih Berlaku" off) and replaced by a fresh pending row.
            for capacity in order.capacity_ids:
                if capacity.department not in departments or (reset and (capacity.decision != "pending" or capacity.production_done)):
                    capacity.sudo()._invalidate()
            order.invalidate_recordset(["capacity_ids"])
            for dept in sorted(departments, key=DEPARTMENT_ORDER.index):
                if not order.capacity_ids.filtered(lambda c: c.department == dept):
                    self.env["knr.capacity"].sudo().create({"order_id": order.id, "department": dept})

    @api.depends("line_ids.subtotal", "distance_km", "client_id.partnership", "manual_shipping", "manual_shipping_amount",
                 "shipping_config_id.rate_per_km", "shipping_config_id.free_distance_km")
    def _compute_amounts(self):
        for order in self:
            config = order.shipping_config_id.sudo()
            order.subtotal = sum(order.line_ids.mapped("subtotal"))
            if order.manual_shipping:
                fee = order.manual_shipping_amount
                basis = "Penyesuaian manual oleh Kepala Administrasi"
            elif order.client_id.partnership == "partner":
                fee, basis = 0, "Gratis - klien mitra"
            elif config and order.distance_km <= config.free_distance_km:
                fee, basis = 0, "Gratis - dalam batas jarak (%s)" % config.name
            elif config:
                fee, basis = config.rate_per_km * order.distance_km, "Tarif per km x jarak (%s)" % config.name
            else:
                fee, basis = 0, "Ketentuan ongkos kirim belum diatur"
            order.shipping_fee = fee
            order.shipping_basis = basis
            order.total = order.subtotal + fee

    @api.constrains("manual_shipping", "manual_shipping_amount", "manual_shipping_reason")
    def _check_manual_shipping(self):
        for order in self:
            if order.manual_shipping and (order.manual_shipping_amount < 0 or not order.manual_shipping_reason):
                raise ValidationError(_("Ongkos kirim manual harus bernilai tidak negatif dan memiliki alasan."))

    @api.constrains("line_ids", "distance_km", "temporary_form_no")
    def _check_order_data(self):
        for order in self:
            if order.distance_km < 0:
                raise ValidationError(_("Jarak pengiriman tidak boleh negatif."))
            if not order.line_ids:
                raise ValidationError(_("Pesanan harus memiliki minimal satu produk."))
            if order.temporary_form_no:
                duplicate = self.search([("id", "!=", order.id), ("temporary_form_no", "=", order.temporary_form_no)], limit=1)
                if duplicate:
                    raise ValidationError(_("Nomor formulir sementara sudah pernah digunakan."))

    @api.constrains("temporary_form_no", "temporary_form_approver_id")
    def _check_temporary_form_approver(self):
        for order in self:
            if order.temporary_form_no and not order.temporary_form_approver_id:
                raise ValidationError(_("Pesanan dari formulir sementara wajib mencantumkan penyetuju formulir."))

    def write(self, vals):
        protected = {"state", "reconciliation_state", "reconciliation_ids", "capacity_ids", "capacity_history_ids", "shipping_config_id", "history_ids", "received_at", "recorder_id", "delivery_datetime", "completion_datetime", "opportunity_id", "copied_from_id", "name", "subtotal", "shipping_fee", "shipping_basis", "total", *CAKE_CHECK_FIELDS}
        if protected.intersection(vals):
            raise UserError(_("Data proses hanya dapat diubah melalui tindakan yang sesuai."))
        shipping_fields = {"manual_shipping", "manual_shipping_amount", "manual_shipping_reason"}
        tracked = {"client_id", "line_ids", "service_datetime", "delivery_address", "distance_km", "special_notes", "temporary_form_no", "temporary_form_approver_id", "currency_id"}
        business_fields = tracked | shipping_fields | {"change_reason", "cancellation_reason"}
        if business_fields.intersection(vals) and any(order.state in ("done", "cancel") for order in self):
            raise UserError(_("Pesanan selesai atau dibatalkan tidak dapat diubah."))
        if shipping_fields.intersection(vals) and not self.env.user.has_group("knr_order.group_knr_admin"):
            raise AccessError(_("Penyesuaian ongkos kirim hanya dapat dilakukan Kepala Administrasi."))
        if (tracked | {"change_reason", "cancellation_reason"}).intersection(vals) and not self._is_order_operator():
            raise AccessError(_("Hanya Controller atau Petugas Pengganti yang dapat mengubah rincian pesanan."))
        if (tracked | shipping_fields).intersection(vals):
            for order in self:
                if tracked.intersection(vals) and not (vals.get("change_reason") or "").strip():
                    raise UserError(_("Alasan perubahan pesanan wajib diisi."))
                if shipping_fields.intersection(vals) and not (vals.get("manual_shipping_reason", order.manual_shipping_reason) or "").strip():
                    raise UserError(_("Alasan penyesuaian ongkos kirim wajib diisi."))
                old_state = order.state
                snapshot_fields = (tracked | shipping_fields).intersection(vals)
                if shipping_fields.intersection(vals):
                    snapshot_fields |= {"shipping_fee"}
                old_values = order._snapshot(snapshot_fields)
                old_departments = set(order.line_ids.mapped("department"))
                order_vals = dict(vals)
                if not order.shipping_config_id:
                    # An order saved before any rule existed picks up the current rule on its next edit.
                    order_vals["shipping_config_id"] = self.env["knr.shipping.config"]._current().id
                super(KnrOrder, order.with_context(knr_line_edit=_LINE_EDIT_TOKEN)).write(order_vals)
                reason = vals.get("change_reason") or vals.get("manual_shipping_reason") or order.manual_shipping_reason
                new_values = order._snapshot(snapshot_fields)
                self.env["knr.order.history"].sudo().create({"order_id": order.id, "description": reason, "changed_by": self.env.uid, "old_summary": old_values, "new_summary": new_values})
                super(KnrOrder, order).write({"change_reason": False})
                if {"line_ids", "service_datetime"}.intersection(vals):
                    if old_state in ("capacity", "produced", "sent"):
                        order._set_state("received", {"delivery_datetime": False, "completion_datetime": False})
                    order._sync_capacity_rows(reset=True)
                    if order.cake_check != "pending":
                        super(KnrOrder, order).write(dict.fromkeys(CAKE_CHECK_FIELDS, False) | {"cake_check": "pending"})
                delivery_changed = old_state in ("capacity", "produced", "sent") and bool({"delivery_address", "service_datetime"}.intersection(vals))
                order._notify_event("changed", _("Rincian pesanan diperbarui: %s\nNilai lama: %s\nNilai baru: %s") % (reason, old_values, new_values), delivery_changed=delivery_changed, departments=old_departments | set(order.line_ids.mapped("department")))
            return True
        return super().write(vals)

    def _snapshot(self, field_names):
        self.ensure_one()
        values = {}
        for key in sorted(field_names):
            if key == "line_ids":
                values[key] = [{"product": line.product_id.display_name, "product_id": line.product_id.id, "quantity": line.quantity, "unit_price": line.unit_price} for line in self.line_ids]
            else:
                value = self[key]
                values[key] = value.display_name if self._fields[key].type == "many2one" else value
        return json.dumps(values, ensure_ascii=False, default=str)

    def _notify_event(self, event, summary, delivery_changed=False, departments=None):
        self.ensure_one()
        groups = ["controller", "deputy"] if event in ORDER_DESK_EVENTS else ["cake"]
        if event not in ORDER_DESK_EVENTS:
            groups += sorted(departments if departments is not None else set(self.line_ids.mapped("department")))
        if delivery_changed:
            groups.append("delivery")
        users = self.env["res.users"].sudo().browse()
        for group in groups:
            users |= self.env.ref("knr_order.group_knr_" + group).sudo().users
        partners = users.filtered(lambda user: user.active and not user.share).mapped("partner_id")
        return self._knr_post("%s: %s" % (self.name, summary), partners)

    def _knr_post(self, body, partners=None):
        """Post a chatter notification authored by the acting user.

        Runs as superuser because Odoo refuses to post for a user whose account
        has no email address; the author is still set to the acting user, and
        delivery goes to the Odoo Inbox only (see _notify_get_recipients).
        """
        self.ensure_one()
        partner_ids = partners.ids if partners else []
        return self.sudo().with_context(knr_internal_notification=True).message_post(
            body=body, partner_ids=partner_ids, author_id=self.env.user.partner_id.id,
            message_type="notification", subtype_xmlid="mail.mt_note")

    def _notify_get_recipients(self, message, msg_vals, **kwargs):
        recipients = super()._notify_get_recipients(message, msg_vals, **kwargs)
        if self.env.context.get("knr_internal_notification"):
            for recipient in recipients:
                recipient["notif"] = "inbox"
        return recipients

    def _set_state(self, new_state, extra_vals=None):
        for order in self:
            transitions = {"received": {"capacity", "cancel"}, "capacity": {"received", "produced", "cancel"}, "produced": {"received", "sent", "cancel"}, "sent": {"received", "done", "cancel"}}
            if new_state not in transitions.get(order.state, set()):
                raise UserError(_("Perpindahan status pesanan tidak diizinkan."))
            vals = dict(extra_vals or {})
            vals["state"] = new_state
            super(KnrOrder, order).write(vals)

    def _update_capacity_state(self):
        for order in self:
            if order.state == "received" and order.capacity_ids and all(c.decision == "yes" for c in order.capacity_ids):
                order._set_state("capacity")

    def action_reset_capacity(self):
        if not self._is_order_operator():
            raise AccessError(_("Hanya Controller yang dapat meminta konfirmasi ulang."))
        for order in self:
            if order.state != "received":
                raise UserError(_("Konfirmasi ulang hanya dapat diminta saat status Diterima."))
            order._sync_capacity_rows(reset=True)
            order._notify_event("changed", _("Konfirmasi kapasitas diminta ulang oleh %s.") % self.env.user.name)

    def action_start_production(self):
        """Mark the acting user's department part as produced (Q-05).

        The order becomes Diproduksi once every department on it has marked its part.
        """
        own = _own_departments(self.env.user)
        if not own:
            raise AccessError(_("Hanya bagian produksi yang dapat memperbarui status produksi."))
        labels = dict(DEPARTMENTS)
        for order in self:
            rows = order.capacity_ids.filtered(lambda c: c.department in own)
            if not rows:
                raise AccessError(_("Pesanan ini bukan tanggung jawab bagian produksi Anda."))
            if order.state != "capacity" or any(c.decision != "yes" for c in order.capacity_ids):
                raise UserError(_("Pesanan belum memiliki konfirmasi kapasitas lengkap."))
            pending = rows.filtered(lambda c: not c.production_done)
            if not pending:
                raise UserError(_("Bagian Anda sudah menandai produksi selesai untuk pesanan ini."))
            pending._mark_produced()
            order._knr_post(_("%s menandai produksi bagiannya selesai untuk pesanan %s.") % (
                ", ".join(labels[dept] for dept in pending.mapped("department")), order.name))
            if all(c.production_done for c in order.capacity_ids):
                order._set_state("produced")

    def _check_cake_verifier(self):
        if not self.env.user.has_group("knr_order.group_knr_cake"):
            raise AccessError(_("Hanya Kepala Cake Shop yang dapat mencatat verifikasi pesanan."))
        if any(order.state in ("done", "cancel") for order in self):
            raise UserError(_("Pesanan selesai atau dibatalkan tidak dapat diverifikasi."))

    def _record_cake_check(self, result, note):
        self._check_cake_verifier()
        for order in self:
            # Cake Shop reads orders only; the result is written the way _set_state writes state.
            super(KnrOrder, order.sudo()).write({
                "cake_check": result, "cake_check_note": (note or "").strip() or False,
                "cake_checked_by": self.env.uid, "cake_checked_at": fields.Datetime.now(),
            })

    def action_cake_ok(self, note=False):
        """Q-01: Kepala Cake Shop records that the order details are correct."""
        self._record_cake_check("ok", note)

    def action_cake_issue(self, note=False):
        """Q-01: Kepala Cake Shop records a problem; Controller and Pengganti are notified.

        The result is informative only: capacity confirmation and production go ahead.
        """
        self._check_cake_verifier()
        if not (note or "").strip():
            raise UserError(_("Catatan verifikasi wajib diisi untuk hasil Perlu Perbaikan."))
        self._record_cake_check("issue", note)
        for order in self:
            order._notify_event("cake_issue", _("Kepala Cake Shop mencatat Perlu Perbaikan: %s") % note.strip())

    def action_mark_sent(self):
        if not self.env.user.has_group("knr_order.group_knr_delivery"):
            raise AccessError(_("Hanya Petugas Pengiriman yang dapat memperbarui status pengiriman."))
        for order in self:
            if order.state != "produced":
                raise UserError(_("Pesanan harus berstatus Diproduksi sebelum Dikirim."))
            order._set_state("sent", {"delivery_datetime": fields.Datetime.now()})

    def action_mark_done(self):
        if not self.env.user.has_group("knr_order.group_knr_delivery"):
            raise AccessError(_("Hanya Petugas Pengiriman yang dapat menyelesaikan pesanan."))
        for order in self:
            if order.state != "sent":
                raise UserError(_("Pesanan harus berstatus Dikirim sebelum Selesai."))
            order._set_state("done", {"completion_datetime": fields.Datetime.now()})

    def action_cancel_order(self):
        for order in self:
            if not self._is_order_operator():
                raise AccessError(_("Hanya Controller atau Petugas Pengganti yang dapat membatalkan pesanan."))
            if order.state in ("done", "cancel"):
                raise UserError(_("Pesanan selesai atau dibatalkan tidak dapat dibatalkan kembali."))
            if not (order.cancellation_reason or "").strip():
                raise UserError(_("Alasan pembatalan wajib diisi."))
            order._set_state("cancel")
            order._notify_event("cancel", _("Pesanan dibatalkan oleh %s. Alasan: %s") % (self.env.user.name, order.cancellation_reason))

    def action_open_reconciliation(self):
        self.ensure_one()
        if not self.env.user.has_group("knr_order.group_knr_admin"):
            raise AccessError(_("Hanya Kepala Administrasi yang dapat membuka rekap pencocokan."))
        rec = self.env["knr.reconciliation"].search([("order_id", "=", self.id)], limit=1)
        if not rec:
            rec = self.env["knr.reconciliation"].sudo().with_context(clean_context(self.env.context)).create({"order_id": self.id}).with_env(self.env)
        return {"type": "ir.actions.act_window", "res_model": "knr.reconciliation", "view_mode": "form", "res_id": rec.id}

    def action_copy_order(self):
        self.ensure_one()
        if not self._is_order_operator():
            raise AccessError(_("Hanya Controller atau Petugas Pengganti yang dapat menyalin pesanan."))
        # Q-02: open an unsaved new-order form; nothing is numbered or notified until it is saved.
        lines = [(0, 0, {"product_id": line.product_id.id, "quantity": line.quantity, "unit_price": line.product_id.price})
                 for line in self.line_ids if line.product_id.active]
        if not lines:
            raise UserError(_("Semua produk pada pesanan ini sudah tidak aktif, sehingga pesanan tidak dapat disalin."))
        action = self.env["ir.actions.actions"]._for_xml_id("knr_order.action_knr_order_new")
        action["name"] = _("Salinan %s") % self.name
        action["context"] = {
            "default_client_id": self.client_id.id,
            "default_delivery_address": self.delivery_address,
            "default_distance_km": self.distance_km,
            "default_special_notes": self.special_notes,
            "default_line_ids": lines,
            "default_copied_from_id": self.id,
        }
        return action

    def copy(self, default=None):
        values = dict(default or {})
        values.update(state="received", name="New", opportunity_id=False, temporary_form_no=False, copied_from_id=self.id,
                      cancellation_reason=False, delivery_datetime=False, completion_datetime=False,
                      capacity_ids=[], history_ids=[], reconciliation_ids=[], reconciliation_state="pending",
                      manual_shipping=False, manual_shipping_amount=0, manual_shipping_reason=False, change_reason=False)
        return super().copy(values)

    def action_set_manual_shipping(self):
        if not self.env.user.has_group("knr_order.group_knr_admin"):
            raise AccessError(_("Penyesuaian ongkos kirim hanya dapat dilakukan Kepala Administrasi."))
        for order in self:
            if order.state in ("done", "cancel"):
                raise UserError(_("Pesanan selesai atau dibatalkan tidak dapat diubah."))
            if not order.manual_shipping_reason:
                raise UserError(_("Alasan penyesuaian ongkos kirim wajib diisi."))
            # The write path records the actual old/new amounts, even without this button.
            order._knr_post(_("Penyesuaian ongkos kirim tercatat pada riwayat. Alasan: %s") % order.manual_shipping_reason)


class KnrOrderLine(models.Model):
    _name = "knr.order.line"
    _description = "Baris Pesanan"

    order_id = fields.Many2one("knr.order", string="Pesanan", required=True, ondelete="cascade")
    product_id = fields.Many2one("knr.product", string="Produk", required=True, domain=[("active", "=", True)])
    description = fields.Text(related="product_id.description", string="Keterangan", readonly=True)
    quantity = fields.Float(string="Jumlah", required=True, default=1)
    unit_price = fields.Monetary(string="Harga Satuan", required=True)
    subtotal = fields.Monetary(string="Subtotal", compute="_compute_subtotal", store=True)
    department = fields.Selection(related="product_id.department", string="Bagian Produksi", store=True)
    currency_id = fields.Many2one(related="order_id.currency_id", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        self._check_parent_edit()
        return super().create(vals_list)

    def write(self, vals):
        self._check_parent_edit()
        if "order_id" in vals and any(line.order_id.id != vals["order_id"] for line in self):
            raise UserError(_("Item tidak dapat dipindahkan antar pesanan."))
        return super().write(vals)

    def unlink(self):
        self._check_parent_edit()
        return super().unlink()

    def _check_parent_edit(self):
        if self.env.context.get("knr_line_edit") is not _LINE_EDIT_TOKEN:
            raise UserError(_("Ubah item melalui form pesanan beserta alasan perubahan."))

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.unit_price = self.product_id.price

    @api.depends("quantity", "unit_price")
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.unit_price

    @api.constrains("quantity", "unit_price")
    def _check_values(self):
        for line in self:
            if line.quantity <= 0 or line.unit_price < 0:
                raise ValidationError(_("Jumlah harus lebih dari nol dan harga tidak boleh negatif."))


class KnrCapacity(models.Model):
    _name = "knr.capacity"
    _description = "Konfirmasi Kapasitas Produksi"
    _inherit = ["mail.thread"]
    _order = "id"

    order_id = fields.Many2one("knr.order", string="Pesanan", required=True, ondelete="cascade")
    order_state = fields.Selection(related="order_id.state", string="Status Pesanan")
    department = fields.Selection(DEPARTMENTS, string="Bagian Produksi", required=True, tracking=True)
    decision = fields.Selection([("pending", "Menunggu"), ("yes", "Sanggup"), ("no", "Tidak Sanggup")], string="Keputusan", default="pending", required=True, tracking=True)
    reason = fields.Text(string="Alasan jika tidak sanggup")
    confirmed_by = fields.Many2one("res.users", string="Dikonfirmasi Oleh", readonly=True)
    confirmed_at = fields.Datetime(string="Waktu Konfirmasi", readonly=True)
    active = fields.Boolean(string="Masih Berlaku", default=True, readonly=True)
    invalidated_at = fields.Datetime(string="Tidak Berlaku Sejak", readonly=True)
    production_done = fields.Boolean(string="Produksi Bagian Selesai", readonly=True)
    produced_by = fields.Many2one("res.users", string="Ditandai Oleh", readonly=True)
    produced_at = fields.Datetime(string="Waktu Produksi Selesai", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            raise AccessError(_("Konfirmasi kapasitas dibuat otomatis dari pesanan."))
        return super().create(vals_list)

    def write(self, vals):
        protected = {"decision", "confirmed_by", "confirmed_at", "order_id", "department", "production_done", "produced_by", "produced_at", "active", "invalidated_at"}
        if protected.intersection(vals):
            raise UserError(_("Keputusan kapasitas dan produksi hanya dapat diubah melalui tombol yang tersedia."))
        if "reason" in vals:
            self._check_department_access()
        return super().write(vals)

    @api.depends("order_id.name", "department")
    def _compute_display_name(self):
        labels = dict(DEPARTMENTS)
        for rec in self:
            rec.display_name = "%s - %s" % (rec.order_id.name or "", labels.get(rec.department, ""))

    def _invalidate(self):
        """KonfirmasiKapasitas.invalidate(): keep the row as history, no longer valid (D-09)."""
        super(KnrCapacity, self).write({"active": False, "invalidated_at": fields.Datetime.now()})

    def _mark_produced(self):
        super(KnrCapacity, self).write({"production_done": True, "produced_by": self.env.uid, "produced_at": fields.Datetime.now()})

    def action_confirm_yes(self):
        self._check_department_access()
        for rec in self:
            super(KnrCapacity, rec).write({"decision": "yes", "confirmed_by": self.env.uid, "confirmed_at": fields.Datetime.now(), "reason": False})
            rec.order_id._knr_post(_("%s menyatakan SANGGUP untuk pesanan %s.") % (dict(rec._fields["department"].selection).get(rec.department), rec.order_id.name))
            rec.order_id._update_capacity_state()

    def action_confirm_no(self):
        self._check_department_access()
        for rec in self:
            if not (rec.reason or "").strip():
                raise UserError(_("Alasan ketidaksanggupan wajib diisi."))
            super(KnrCapacity, rec).write({"decision": "no", "confirmed_by": self.env.uid, "confirmed_at": fields.Datetime.now()})
            rec.order_id._notify_event("rejected", _("Kapasitas %s tidak sanggup: %s") % (rec.department, rec.reason))

    def _check_department_access(self):
        for rec in self:
            allowed = (rec.department == "bakery" and self.env.user.has_group("knr_order.group_knr_bakery")) or (rec.department == "kitchen" and self.env.user.has_group("knr_order.group_knr_kitchen"))
            if not allowed:
                raise AccessError(_("Anda tidak berwenang mengonfirmasi kapasitas bagian ini."))
            if rec.order_id.state != "received" or rec.decision != "pending":
                raise UserError(_("Konfirmasi hanya dapat dilakukan saat pesanan Diterima dan keputusan Menunggu."))


class KnrOrderHistory(models.Model):
    _name = "knr.order.history"
    _description = "Riwayat Perubahan Pesanan"
    _order = "changed_at desc"

    order_id = fields.Many2one("knr.order", string="Pesanan", required=True, ondelete="cascade")
    description = fields.Char(string="Alasan", required=True)
    old_summary = fields.Text(string="Nilai Lama")
    new_summary = fields.Text(string="Nilai Baru")
    changed_by = fields.Many2one("res.users", string="Diubah Oleh", default=lambda self: self.env.user, readonly=True)
    changed_at = fields.Datetime(string="Waktu Perubahan", default=fields.Datetime.now, readonly=True)


class KnrCakeCheck(models.TransientModel):
    """Dialog in which Kepala Cake Shop enters the verification result and note."""
    _name = "knr.cake.check"
    _description = "Verifikasi Cake Shop"

    order_id = fields.Many2one("knr.order", string="Pesanan", required=True, ondelete="cascade")
    result = fields.Selection(CAKE_CHECK_RESULTS[1:], string="Hasil Verifikasi", required=True, default="ok")
    note = fields.Text(string="Catatan Verifikasi")

    def action_confirm(self):
        self.ensure_one()
        order = self.order_id.with_context(clean_context(self.env.context))
        if self.result == "issue":
            order.action_cake_issue(self.note)
        else:
            order.action_cake_ok(self.note)
        return {"type": "ir.actions.act_window_close"}


class KnrProductionReport(models.TransientModel):
    _name = "knr.production.report"
    _description = "Daftar Kebutuhan Produksi"

    service_date = fields.Date(string="Tanggal Layanan", default=fields.Date.context_today, required=True)
    department = fields.Selection([("bakery", "Bakery"), ("kitchen", "Dapur Saji")], string="Bagian Produksi", required=True, default=lambda self: self._default_department())
    state = fields.Selection(ORDER_STATES, string="Status Pesanan")
    order_ids = fields.Many2many("knr.order", string="Pesanan", compute="_compute_orders")
    line_ids = fields.Many2many("knr.order.line", string="Rincian Produk", compute="_compute_lines")

    def _default_department(self):
        user = self.env.user
        bakery, kitchen = user.has_group("knr_order.group_knr_bakery"), user.has_group("knr_order.group_knr_kitchen")
        if bakery != kitchen:
            return "bakery" if bakery else "kitchen"
        return False

    @api.depends("service_date", "department", "state")
    @api.depends_context("tz")
    def _compute_orders(self):
        for rec in self:
            domain = _service_date_domain(rec.service_date, self.env.context.get("tz") or self.env.user.tz)
            domain += [("state", "=", rec.state)] if rec.state else [("state", "!=", "cancel")]
            rec.order_ids = self.env["knr.order"].search(domain + [("line_ids.department", "=", rec.department)])

    @api.depends("order_ids", "department")
    def _compute_lines(self):
        for rec in self:
            rec.line_ids = rec.order_ids.line_ids.filtered(lambda line: line.department == rec.department)

    def _get_product_totals(self):
        self.ensure_one()
        totals = {}
        for line in self.line_ids:
            product = line.product_id
            if product.id not in totals:
                totals[product.id] = {"name": product.display_name, "uom": product.uom, "quantity": 0}
            totals[product.id]["quantity"] += line.quantity
        return sorted(totals.values(), key=lambda row: row["name"])

    def action_print(self):
        return self.env.ref("knr_order.action_report_production").report_action(self)


class KnrDeliveryReport(models.TransientModel):
    _name = "knr.delivery.report"
    _description = "Jadwal Pengiriman per Tanggal"

    service_date = fields.Date(string="Tanggal Layanan", default=fields.Date.context_today, required=True)
    state = fields.Selection(ORDER_STATES, string="Status Pesanan")
    order_ids = fields.Many2many("knr.order", string="Pesanan", compute="_compute_orders")

    @api.depends("service_date", "state")
    @api.depends_context("tz")
    def _compute_orders(self):
        for rec in self:
            domain = _service_date_domain(rec.service_date, self.env.context.get("tz") or self.env.user.tz)
            domain += [("state", "=", rec.state)] if rec.state else [("state", "!=", "cancel")]
            rec.order_ids = self.env["knr.order"].search(domain, order="service_datetime asc")

    def action_print(self):
        return self.env.ref("knr_order.action_report_delivery").report_action(self)
