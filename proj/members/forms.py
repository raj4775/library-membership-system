from django import forms
from .models import Member, MembershipPayment

class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = [
            "full_name", "mobile", "email", "date_of_birth", "address",
            "emergency_contact", "joined_on", "plan", "membership_start",
            "membership_end", "fees_amount", "fees_paid", "photo", "notes",
            "desk_number",
        ]
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "joined_on": forms.DateInput(attrs={"type": "date"}),
            "membership_start": forms.DateInput(attrs={"type": "date"}),
            "membership_end": forms.DateInput(attrs={"type": "date"}),
            "address": forms.Textarea(attrs={"rows": 2}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

class PaymentForm(forms.ModelForm):
    class Meta:
        model = MembershipPayment
        fields = ["amount", "paid_on", "method", "note"]
        widgets = {"paid_on": forms.DateInput(attrs={"type": "date"})}
