from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError


class KnrOpportunity(models.Model):
    _name = "knr.opportunity"
    _description = "Peluang Pesanan Institusi"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "followup_date, id desc"

    name = fields.Char(string="Nama Peluang", required=True, tracking=True)
    client_id = fields.Many2one("knr.client", string="Klien Institusi", required=True)
    need_description = fields.Text(string="Kebutuhan Klien")
    expected_value = fields.Monetary(string="Perkiraan Nilai")
    expected_datetime = fields.Datetime(string="Perkiraan Waktu Pesanan")
    stage = fields.Selection([("new", "Baru"), ("offered", "Ditawarkan"), ("agreed", "Disepakati"), ("lost", "Batal")], string="Tahap", default="new", tracking=True, required=True)
    interaction_notes = fields.Text(string="Catatan Interaksi")
    followup_plan = fields.Text(string="Rencana Tindak Lanjut")
    followup_date = fields.Date(string="Tenggat Tindak Lanjut")
    currency_id = fields.Many2one("res.currency", default=lambda self: self.env.company.currency_id)
    user_id = fields.Many2one("res.users", string="Penanggung Jawab", default=lambda self: self.env.user, required=True)
    order_ids = fields.One2many("knr.order", "opportunity_id", copy=False)
    order_id = fields.Many2one("knr.order", string="Pesanan yang Dibuat", compute="_compute_order_id", store=True)

    @api.depends("order_ids")
    def _compute_order_id(self):
        for rec in self:
            rec.order_id = rec.order_ids[:1]

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get("order_id") or vals.get("order_ids") for vals in vals_list):
            raise UserError(_("Hubungan pesanan dibuat melalui konversi peluang."))
        records = super().create(vals_list)
        records._sync_followup_activity()
        return records

    def write(self, vals):
        if {"order_id", "order_ids"}.intersection(vals):
            raise UserError(_("Hubungan pesanan dibuat melalui konversi peluang."))
        result = super().write(vals)
        if {"followup_date", "followup_plan", "stage", "user_id"}.intersection(vals):
            self._sync_followup_activity()
        return result

    def _sync_followup_activity(self):
        activity_xmlid = "knr_order.activity_type_followup"
        # sudo: Odoo refuses to notify the assignee when the acting user has no
        # email address; the acting user is still recorded as the author.
        self.sudo().activity_unlink([activity_xmlid])
        for rec in self.sudo():
            if rec.followup_date and rec.stage not in ("agreed", "lost"):
                rec.activity_schedule(activity_xmlid, date_deadline=rec.followup_date, user_id=rec.user_id.id, summary=_("Tindak lanjut: %s") % rec.name, note=rec.followup_plan or "")

    def action_create_order(self):
        self.ensure_one()
        if not self.env["knr.order"]._is_order_operator():
            raise AccessError(_("Hanya Controller atau Petugas Pengganti yang dapat melanjutkan peluang menjadi pesanan."))
        if self.order_id:
            return {"type": "ir.actions.act_window", "res_model": "knr.order", "view_mode": "form", "res_id": self.order_id.id}
        if self.stage != "agreed":
            raise UserError(_("Peluang harus berstatus Disepakati sebelum dibuat menjadi pesanan."))
        action = self.env["ir.actions.actions"]._for_xml_id("knr_order.action_knr_order_new")
        action["context"] = {
            "default_client_id": self.client_id.id,
            "default_service_datetime": self.expected_datetime,
            "default_delivery_address": self.client_id.address,
            "default_special_notes": self.need_description,
            "default_opportunity_id": self.id,
        }
        return action
