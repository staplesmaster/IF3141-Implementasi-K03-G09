from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError

RECONCILIATION_RESULTS = [("pending", "Belum Dicocokkan"), ("matched", "Sesuai"), ("difference", "Selisih")]


class KnrReconciliation(models.Model):
    """One rekap row per order, created with the order (Q-13)."""
    _name = "knr.reconciliation"
    _description = "Pencocokan Pembayaran POS CSA"
    _inherit = ["mail.thread"]
    _order = "service_datetime desc"
    _rec_name = "order_id"

    order_id = fields.Many2one("knr.order", string="Nomor Pesanan", required=True, ondelete="restrict")
    client_id = fields.Many2one(related="order_id.client_id", store=True, string="Klien")
    service_datetime = fields.Datetime(related="order_id.service_datetime", store=True, string="Tanggal Layanan")
    order_subtotal = fields.Monetary(related="order_id.subtotal", store=True, string="Nilai Pesanan")
    shipping_fee = fields.Monetary(related="order_id.shipping_fee", store=True, string="Ongkos Kirim")
    order_total = fields.Monetary(related="order_id.total", store=True, string="Total")
    order_state = fields.Selection(related="order_id.state", store=True, string="Status Pesanan")
    result = fields.Selection(RECONCILIATION_RESULTS, string="Hasil Pencocokan", default="pending", required=True, tracking=True)
    notes = fields.Text(string="Catatan Tindak Lanjut")
    reopen_reason = fields.Text(string="Alasan Membuka Kembali")
    checked_by = fields.Many2one("res.users", string="Dicocokkan Oleh", readonly=True)
    checked_at = fields.Datetime(string="Waktu Pencocokan", readonly=True)
    currency_id = fields.Many2one(related="order_id.currency_id")

    _sql_constraints = [("order_reconcile_unique", "unique(order_id)", "Setiap pesanan hanya memiliki satu catatan pencocokan.")]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("result", "pending") != "pending" or vals.get("checked_by") or vals.get("checked_at"):
                raise UserError(_("Hasil pencocokan harus dicatat melalui tombol hasil pencocokan."))
        return super().create(vals_list)

    def write(self, vals):
        if {"result", "checked_by", "checked_at", "order_id"}.intersection(vals):
            raise UserError(_("Hasil pencocokan hanya dapat diubah melalui tombol hasil pencocokan."))
        return super().write(vals)

    def _check_admin(self):
        if not self.env.user.has_group("knr_order.group_knr_admin"):
            raise AccessError(_("Hanya Kepala Administrasi yang dapat mencatat hasil pencocokan."))

    def action_mark_matched(self):
        self._mark("matched")

    def action_mark_difference(self):
        self._mark("difference")

    def _mark(self, result):
        self._check_admin()
        for rec in self:
            if rec.result != "pending":
                raise UserError(_("Hasil pencocokan sudah dicatat."))
            if result == "difference" and not (rec.notes or "").strip():
                raise UserError(_("Catatan tindak lanjut wajib diisi jika terdapat selisih."))
            super(KnrReconciliation, rec).write({"result": result, "checked_by": self.env.uid, "checked_at": fields.Datetime.now(), "reopen_reason": False})

    def action_reopen(self):
        """Return a recorded Sesuai/Selisih mark to Belum Dicocokkan, with a reason (Q-13)."""
        self._check_admin()
        labels = dict(RECONCILIATION_RESULTS)
        for rec in self:
            if rec.result == "pending":
                raise UserError(_("Hasil pencocokan belum dicatat, sehingga tidak perlu dibuka kembali."))
            reason = (rec.reopen_reason or "").strip()
            if not reason:
                raise UserError(_("Alasan membuka kembali hasil pencocokan wajib diisi."))
            old = labels[rec.result]
            super(KnrReconciliation, rec).write({"result": "pending", "checked_by": False, "checked_at": False, "reopen_reason": False})
            # sudo: an account without an email address may still post; the acting user stays the author.
            rec.sudo().message_post(
                body=_("Hasil pencocokan %(old)s dibuka kembali oleh %(user)s. Alasan: %(reason)s", old=old, user=self.env.user.name, reason=reason),
                author_id=self.env.user.partner_id.id, message_type="notification", subtype_xmlid="mail.mt_note")
