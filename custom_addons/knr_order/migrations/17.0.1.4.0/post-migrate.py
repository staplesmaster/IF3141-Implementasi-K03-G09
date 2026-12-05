def migrate(cr, version):
    """Q-05: production is now marked per department.

    Orders that already reached Diproduksi or later had every department's part done,
    so their capacity rows are marked; who marked them and when is not known.
    """
    cr.execute("""
        UPDATE knr_capacity c
           SET production_done = TRUE
          FROM knr_order o
         WHERE c.order_id = o.id
           AND o.state IN ('produced', 'sent', 'done')
    """)
