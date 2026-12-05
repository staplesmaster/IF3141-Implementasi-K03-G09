def migrate(cr, version):
    """Product-name uniqueness moved from an SQL constraint to a case-insensitive Python check."""
    cr.execute("ALTER TABLE knr_product DROP CONSTRAINT IF EXISTS knr_product_name_category_unique")
    cr.execute("DELETE FROM ir_model_constraint WHERE name = 'knr_product_name_category_unique'")
