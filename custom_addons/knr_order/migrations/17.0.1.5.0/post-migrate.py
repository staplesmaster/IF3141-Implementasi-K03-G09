from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Q-13: every order has a rekap row; create the missing ones as Belum Dicocokkan."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    orders = env["knr.order"].with_context(active_test=False).search([("reconciliation_ids", "=", False)])
    env["knr.reconciliation"].create([{"order_id": order.id} for order in orders])
