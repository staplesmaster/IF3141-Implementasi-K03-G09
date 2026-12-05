def migrate(cr, version):
    """D-04/D-05: rules get an effective date and orders keep the rule they use.

    Plain SQL on purpose: going through the ORM would recompute the stored fee of
    every order (including done ones) with the newest rule, which is the re-pricing
    this change exists to prevent. Stored fees are left exactly as they were.
    """
    cr.execute("UPDATE knr_shipping_config SET effective_from = create_date::date")
    cr.execute("""
        SELECT id, name FROM knr_shipping_config
         WHERE active ORDER BY effective_from DESC, id DESC LIMIT 1
    """)
    row = cr.fetchone()
    if not row:
        return
    rule_id, rule_name = row
    cr.execute("UPDATE knr_order SET shipping_config_id = %s WHERE shipping_config_id IS NULL", (rule_id,))
    for basis in ("Gratis - dalam batas jarak", "Tarif per km x jarak"):
        cr.execute("UPDATE knr_order SET shipping_basis = %s WHERE shipping_basis = %s",
                   ("%s (%s)" % (basis, rule_name), basis))
