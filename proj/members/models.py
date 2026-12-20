from django.db import models
from django.utils import timezone
import uuid


class Member(models.Model):
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("EXPIRED", "Expired"),
        ("INACTIVE", "Inactive"),
    ]

    PLAN_CHOICES = [
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("HALF_YEARLY", "Half-yearly"),
        ("YEARLY", "Yearly"),
    ]

    member_id = models.CharField(
        max_length=16, unique=True, editable=False
    )
    desk_number = models.IntegerField(
    max_length=10,
    blank=True,
    default="",
    verbose_name="Desk Number"
    )
    full_name = models.CharField(max_length=120)
    mobile = models.CharField(max_length=15, db_index=True)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=15, blank=True)
    joined_on = models.DateField(default=timezone.localdate)
    plan = models.CharField(
        max_length=20, choices=PLAN_CHOICES, default="MONTHLY"
    )
    membership_start = models.DateField(default=timezone.localdate)
    membership_end = models.DateField()

    fees_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0
    )
    fees_paid = models.DecimalField(
        max_digits=9, decimal_places=2, default=0
    )

    notes = models.TextField(blank=True)
    photo = models.ImageField(
        upload_to="member_photos/", blank=True, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]

    def save(self, *args, **kwargs):
        if not self.member_id:
            self.member_id = "LIB-" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    @property
    def status(self):
        if self.membership_end < timezone.localdate():
            return "EXPIRED"
        return "ACTIVE"

    @property
    def pending_fees(self):
        return max(self.fees_amount - self.fees_paid, 0)

    @property
    def payment_status(self):
        if self.pending_fees <= 0:
            return "PAID"
        return "DUE"

    def __str__(self):
        return f"{self.member_id} - {self.full_name}"


class MembershipPayment(models.Model):
    member = models.ForeignKey(
        Member,
        on_delete=models.CASCADE,
        related_name="payments"
    )
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    paid_on = models.DateField(default=timezone.localdate)
    method = models.CharField(
        max_length=30,
        blank=True,
        help_text="Cash, UPI, bank transfer, etc."
    )
    note = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_on", "-created_at"]

    def __str__(self):
        return f"{self.member.full_name} - ₹{self.amount}"


class ActivityLog(models.Model):
    ACTION_CHOICES = [
        ("CREATE", "Added member"),
        ("UPDATE", "Edited member"),
        ("RENEW", "Renewed membership"),
        ("PAYMENT", "Recorded payment"),
        ("DELETE", "Deleted member"),
    ]

    user = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    username = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    member = models.ForeignKey(
        Member,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity"
    )
    member_label = models.CharField(max_length=160, blank=True)
    details = models.TextField(blank=True)
    device = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(
        null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.username} - "
            f"{self.get_action_display()} - "
            f"{self.member_label}"
        )
