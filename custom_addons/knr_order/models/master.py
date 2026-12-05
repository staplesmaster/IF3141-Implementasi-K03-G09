from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

# CR-01/CR-02: client contact details are visible only to roles whose work needs them
# (M4 DF-13 gives them to Pengiriman; DF-06/09/11 to Cake Shop and production carry none).
CLIENT_CONTACT_GROUPS = ",".join("knr_order.group_knr_" + role for role in ("controller", "deputy", "admin", "marketing", "delivery"))


class KnrClient(models.Model):
    _name = "knr.client"
    _description = "Klien Institusi"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(string="Nama Institusi", required=True, tracking=True)
    contact_name = fields.Char(string="Nama Narahubung", required=True, groups=CLIENT_CONTACT_GROUPS)
    phone = fields.Char(string="Nomor Kontak", required=True, groups=CLIENT_CONTACT_GROUPS)
    email = fields.Char(string="Email", groups=CLIENT_CONTACT_GROUPS)
    address = fields.Text(string="Alamat", groups=CLIENT_CONTACT_GROUPS)
    partnership = fields.Selection([("partner", "Mitra"), ("regular", "Non-mitra")], string="Kemitraan", default="regular", required=True, tracking=True)
    active = fields.Boolean(string="Aktif", default=True, tracking=True)
    order_ids = fields.One2many("knr.order", "client_id", string="Riwayat Pesanan")
    order_count = fields.Integer(string="Jumlah Pesanan", compute="_compute_order_count")

    @api.depends("order_ids")
    def _compute_order_count(self):
        for rec in self:
            rec.order_count = len(rec.order_ids)

    @api.onchange("name", "phone")
    def _onchange_possible_duplicate(self):
        for rec in self:
            if rec.name or rec.phone:
                domain = [("id", "!=", rec._origin.id or 0), ("active", "=", True)]
                conditions = []
                if rec.name:
                    conditions.append(("name", "ilike", rec.name))
                if rec.phone:
                    conditions.append(("phone", "=", rec.phone))
                if len(conditions) == 2:
                    domain += ["|"] + conditions
                elif conditions:
                    domain += conditions
                duplicate = self.search(domain, limit=1)
                if duplicate:
                    return {"warning": {"title": _("Kemungkinan Duplikasi"), "message": _("Klien dengan nama atau nomor kontak serupa sudah tersedia: %s") % duplicate.name}}

    def action_view_orders(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": "Riwayat Pesanan", "res_model": "knr.order", "view_mode": "tree,form", "domain": [("client_id", "=", self.id)]}


class KnrProduct(models.Model):
    _name = "knr.product"
    _description = "Produk dan Paket"
    _inherit = ["mail.thread"]
    _order = "category, name"

    name = fields.Char(string="Nama Produk", required=True, tracking=True)
    category = fields.Selection([("snack", "Snack Box"), ("catering", "Catering")], string="Kategori", required=True, default="snack", tracking=True)
    uom = fields.Char(string="Satuan", default="Porsi", required=True)
    price = fields.Monetary(string="Harga Jual", required=True, default=0)
    currency_id = fields.Many2one("res.currency", default=lambda self: self.env.company.currency_id, required=True)
    department = fields.Selection([("bakery", "Bakery"), ("kitchen", "Dapur Saji")], string="Bagian Produksi", required=True)
    description = fields.Text(string="Keterangan")
    active = fields.Boolean(string="Aktif", default=True)

    @api.constrains("name", "category", "active")
    def _check_unique_name(self):
        # Case-insensitive and ignoring surrounding spaces; archived products do not block a name.
        for rec in self.filtered("active"):
            name = (rec.name or "").strip()
            clash = self.with_context(active_test=True).search([("id", "!=", rec.id), ("category", "=", rec.category), ("name", "ilike", name)])
            if clash.filtered(lambda p: (p.name or "").strip().lower() == name.lower()):
                raise ValidationError(_("Nama produk sudah digunakan dalam kategori tersebut."))


class KnrShippingConfig(models.Model):
    """Shipping rule (D-04). Each order keeps the rule it was priced with (D-05 id_ketentuan)."""
    _name = "knr.shipping.config"
    _description = "Ketentuan Ongkos Kirim"
    _order = "effective_from desc, id desc"

    name = fields.Char(string="Nama Ketentuan", default="Ketentuan Ongkos Kirim", required=True)
    rate_per_km = fields.Monetary(string="Tarif per Kilometer", required=True, default=0)
    free_distance_km = fields.Float(string="Batas Jarak Gratis (km)", required=True, default=0)
    effective_from = fields.Date(string="Berlaku Mulai", required=True, default=fields.Date.context_today)
    currency_id = fields.Many2one("res.currency", default=lambda self: self.env.company.currency_id)
    active = fields.Boolean(string="Aktif", default=True)
    order_count = fields.Integer(string="Dipakai Pesanan", compute="_compute_order_count")

    def _compute_order_count(self):
        counts = dict(self.env["knr.order"].sudo()._read_group([("shipping_config_id", "in", self.ids)], ["shipping_config_id"], ["__count"]))
        for rec in self:
            rec.order_count = counts.get(rec, 0)

    @api.model
    def _current(self, day=None):
        """The active rule with the latest effective date on or before `day` (default: today)."""
        day = day or fields.Date.context_today(self)
        return self.sudo().search([("active", "=", True), ("effective_from", "<=", day)], limit=1)

    def write(self, vals):
        locked = {"rate_per_km", "free_distance_km", "effective_from", "currency_id"}.intersection(vals)
        if locked and self.env["knr.order"].sudo().search_count([("shipping_config_id", "in", self.ids)], limit=1):
            raise ValidationError(_("Ketentuan ini sudah dipakai pesanan, sehingga tarif, batas jarak, dan tanggal berlakunya tidak dapat diubah. Buat ketentuan baru dengan tanggal berlaku yang sesuai."))
        return super().write(vals)

    @api.constrains("rate_per_km", "free_distance_km")
    def _check_nonnegative(self):
        for rec in self:
            if rec.rate_per_km < 0 or rec.free_distance_km < 0:
                raise ValidationError(_("Tarif dan batas jarak tidak boleh negatif."))
