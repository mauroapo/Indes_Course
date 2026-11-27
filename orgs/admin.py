"""Admin for the orgs app.

Organisation, membership, package and seat models are intentionally NOT
registered in the Django admin: organisation / commerce management is not an
operator surface. Re-register here only if that policy changes.
"""
