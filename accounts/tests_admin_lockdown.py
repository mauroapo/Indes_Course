"""Admin surface lockdown: orgs, carts and credential codes are not operator tables.

Run with::

    python manage.py test --settings=ong_platform.settings_dev
"""

from django.contrib import admin
from django.test import TestCase

from accounts.models import (
    CustomUser, Profile, EmailVerificationCode, PasswordResetCode,
)
from cart.models import Cart, CartItem
from orgs.models import (
    Organization, OrgMember, OrgPackage, OrgPackageItem, OrgSeatAssignment,
)


class AdminLockdownTests(TestCase):
    def test_orgs_models_not_registered(self):
        for model in (Organization, OrgMember, OrgPackage, OrgPackageItem,
                      OrgSeatAssignment):
            with self.subTest(model=model.__name__):
                self.assertFalse(admin.site.is_registered(model))

    def test_cart_models_not_registered(self):
        for model in (Cart, CartItem):
            with self.subTest(model=model.__name__):
                self.assertFalse(admin.site.is_registered(model))

    def test_credential_code_models_not_registered(self):
        for model in (EmailVerificationCode, PasswordResetCode):
            with self.subTest(model=model.__name__):
                self.assertFalse(admin.site.is_registered(model))

    def test_users_and_profiles_still_registered(self):
        for model in (CustomUser, Profile):
            with self.subTest(model=model.__name__):
                self.assertTrue(admin.site.is_registered(model))
