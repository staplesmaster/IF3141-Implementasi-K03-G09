from odoo import SUPERUSER_ID, api, fields


def migrate(cr, version):
    """D-20: substitute rights now follow assignments.

    Every current Petugas Pengganti member gets an open-ended assignment so no one
    loses access; Kepala Administrasi then sets the real period and approver.
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    deputies = env.ref("knr_order.group_knr_deputy").with_context(active_test=False).users.filtered(lambda u: u.active and not u.share)
    if not deputies:
        return
    controllers = env.ref("knr_order.group_knr_controller").users.filtered(lambda u: u.active and not u.share)
    Assignment = env["knr.substitute.assignment"]
    for deputy in deputies:
        replaced = (controllers - deputy)[:1] or env.ref("base.user_admin")
        Assignment.create({
            "substitute_id": deputy.id,
            "replaced_id": replaced.id,
            "date_start": fields.Date.context_today(Assignment),
            "approved_by": "Belum dicatat (penetapan sebelum versi 17.0.1.7.0)",
            "note": "Dibuat otomatis saat upgrade agar akses petugas pengganti yang sudah ada tidak hilang. Lengkapi periode dan pengesah.",
        })
