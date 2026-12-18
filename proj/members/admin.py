from django.contrib import admin
from .models import ActivityLog, Member, MembershipPayment

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("member_id", "full_name", "mobile", "plan", "membership_end", "fees_amount", "fees_paid")
    search_fields = ("member_id", "full_name", "mobile", "email")
    list_filter = ("plan", "membership_end")
    readonly_fields = ("member_id", "created_at", "updated_at")

@admin.register(MembershipPayment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("member", "amount", "paid_on", "method", "recorded_by")
    search_fields = ("member__full_name", "member__member_id")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "username", "action", "member_label", "ip_address")
    list_filter = ("action", "username")
    readonly_fields = [f.name for f in ActivityLog._meta.fields]
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
