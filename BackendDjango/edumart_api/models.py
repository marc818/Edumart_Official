
"""Read/write mappings for the existing EduMart PostgreSQL schema.

Legacy business tables are unmanaged. Django will not recreate or alter them.
"""
from django.db import models


class Student(models.Model):
    student_id = models.BigAutoField(primary_key=True)
    full_name = models.CharField(max_length=160)
    institutional_email = models.CharField(max_length=255, unique=True)
    student_number = models.CharField(max_length=80, unique=True)
    school = models.CharField(max_length=160)
    college = models.CharField(max_length=160)
    program = models.CharField(max_length=160)
    password_hash = models.CharField(max_length=255, null=True, blank=True)
    year_level = models.CharField(max_length=40, null=True, blank=True)
    contact = models.CharField(max_length=40, null=True, blank=True)
    document_path = models.CharField(max_length=500, null=True, blank=True)
    verification_status = models.CharField(max_length=32)
    verification_reason = models.TextField(null=True, blank=True)
    verified_by = models.BigIntegerField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    display_name = models.CharField(max_length=80, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "students"


class AdminAccount(models.Model):
    admin_id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=160)
    email = models.CharField(max_length=255, unique=True)
    password_hash = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=20)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "admins"


class Listing(models.Model):
    listing_id = models.BigAutoField(primary_key=True)
    seller_id = models.BigIntegerField()
    item_name = models.CharField(max_length=180)
    category = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    condition_label = models.CharField(max_length=60)
    price_centavos = models.IntegerField()
    photos = models.JSONField(null=True, blank=True)
    listing_status = models.CharField(max_length=32)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "listings"


class VerificationAuditLog(models.Model):
    audit_id = models.BigAutoField(primary_key=True)
    student_id = models.BigIntegerField(null=True, blank=True)
    listing_id = models.BigIntegerField(null=True, blank=True)
    admin_id = models.BigIntegerField()
    action = models.CharField(max_length=80)
    previous_status = models.CharField(max_length=40, null=True, blank=True)
    new_status = models.CharField(max_length=40)
    reason = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "verification_audit_logs"


class Order(models.Model):
    order_id = models.CharField(max_length=100, primary_key=True)
    buyer_student_id = models.BigIntegerField(null=True, blank=True)
    buyer_email = models.CharField(max_length=255)
    payment_status = models.CharField(max_length=16)
    receipt_number = models.CharField(
        max_length=120, null=True, blank=True, unique=True)
    claim_token = models.CharField(
        max_length=128, null=True, blank=True, unique=True)
    payment_reference = models.CharField(max_length=160, null=True, blank=True)
    total_centavos = models.IntegerField()
    created_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "orders"


class CatalogItem(models.Model):
    item_id = models.IntegerField(primary_key=True)
    category = models.CharField(max_length=100)
    name = models.CharField(max_length=180)
    seller = models.CharField(max_length=120)
    price_centavos = models.IntegerField()
    icon = models.CharField(max_length=16, null=True, blank=True)
    condition_label = models.CharField(max_length=60)
    stock = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "catalog_items"


class PasswordResetToken(models.Model):
    """Hashed, single-use password-reset tokens for student/admin accounts."""

    token_hash = models.CharField(max_length=64, unique=True)
    account_type = models.CharField(max_length=12)
    account_id = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "edumart_password_reset_tokens"
        indexes = [
            models.Index(
                fields=["account_type", "account_id"],
                name="edumart_pa_account_0c5b4a_idx",
            )
        ]
