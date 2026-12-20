
from datetime import timedelta
from decimal import Decimal
from django.db.models import IntegerField
from django.db.models.functions import Cast
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum, F, Case, When, Value, DecimalField
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import MemberForm, PaymentForm
from .models import ActivityLog, Member, MembershipPayment


def log_activity(request, action, member, details=""):
    ip = (
        request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
        or request.META.get("REMOTE_ADDR")
        or None
    )

    ActivityLog.objects.create(
        user=request.user,
        username=request.user.username,
        action=action,
        member=member,
        member_label=str(member),
        details=details,
        device=request.META.get("HTTP_USER_AGENT", "")[:255],
        ip_address=ip,
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password")
        )

        if user is not None and user.is_active:
            login(request, user)
            return redirect("dashboard")

        messages.error(request, "Invalid username or password.")

    return render(request, "members/login.html")


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard(request):
    today = timezone.localdate()
    members = Member.objects.all()

    total_due = members.aggregate(
        total=Sum(
            Case(
                When(
                    fees_amount__gt=F("fees_paid"),
                    then=F("fees_amount") - F("fees_paid")
                ),
                default=Value(Decimal("0.00")),
                output_field=DecimalField(
                    max_digits=11,
                    decimal_places=2
                )
            )
        )
    )["total"] or Decimal("0.00")

    context = {
        "total": members.count(),

        "active": members.filter(
            membership_end__gte=today
        ).count(),

        "expired": members.filter(
            membership_end__lt=today
        ).count(),

        "expiring": members.filter(
            membership_end__gte=today,
            membership_end__lte=today + timedelta(days=7)
        ).count(),

        "recent": members.order_by("-created_at")[:6],

        "payments_total": MembershipPayment.objects.filter(
            paid_on__year=today.year,
            paid_on__month=today.month
        ).aggregate(total=Sum("amount"))["total"] or 0,

        "paid_count": members.filter(
            fees_amount__lte=F("fees_paid")
        ).count(),

        "due_count": members.filter(
            fees_amount__gt=F("fees_paid")
        ).count(),

        "total_due": total_due,
    }

    return render(request, "members/dashboard.html", context)


@login_required

@login_required
def member_list(request):
    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    today = timezone.localdate()

    members = Member.objects.all()

    if query:
        members = members.filter(
            Q(full_name__icontains=query)
            | Q(member_id__icontains=query)
            | Q(mobile__icontains=query)
        )

    if status == "active":
        members = members.filter(membership_end__gte=today)

    elif status == "expired":
        members = members.filter(membership_end__lt=today)

    elif status == "paid":
        members = members.filter(
            fees_amount__lte=F("fees_paid")
        )

    elif status == "due":
        members = members.filter(
            fees_amount__gt=F("fees_paid")
        )

    # Sort desk numbers numerically
    members = members.annotate(
        desk_sort=Cast("desk_number", IntegerField())
    ).order_by("desk_sort", "id")

    page = Paginator(members, 15).get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "members/member_list.html",
        {
            "page": page,
            "query": query,
            "status": status,
        }
    )



@login_required
def member_create(request):
    form = MemberForm(
        request.POST or None,
        request.FILES or None
    )

    if request.method == "POST" and form.is_valid():
        member = form.save()

        log_activity(
            request,
            "CREATE",
            member,
            f"Added {member.full_name}, plan {member.get_plan_display()}"
        )

        messages.success(
            request,
            f"Member {member.full_name} added."
        )

        return redirect("member_detail", pk=member.pk)

    return render(
        request,
        "members/member_form.html",
        {
            "form": form,
            "heading": "Add new member"
        }
    )


@login_required
def member_detail(request, pk):
    member = get_object_or_404(Member, pk=pk)

    return render(
        request,
        "members/member_detail.html",
        {"member": member}
    )


@login_required
def member_edit(request, pk):
    member = get_object_or_404(Member, pk=pk)

    form = MemberForm(
        request.POST or None,
        request.FILES or None,
        instance=member
    )

    if request.method == "POST" and form.is_valid():
        changes = [
            f"{f}: {form.initial.get(f) or '-'} -> "
            f"{form.cleaned_data.get(f) or '-'}"
            for f in form.changed_data
            if f != "photo"
            and str(form.initial.get(f) or "")
            != str(form.cleaned_data.get(f) or "")
        ]

        if "photo" in form.changed_data:
            changes.append("photo changed")

        form.save()

        log_activity(
            request,
            "UPDATE",
            member,
            "; ".join(changes)
        )

        messages.success(
            request,
            "Member details updated."
        )

        return redirect("member_detail", pk=pk)

    return render(
        request,
        "members/member_form.html",
        {
            "form": form,
            "heading": "Edit member"
        }
    )


@login_required
def member_renew(request, pk):
    member = get_object_or_404(Member, pk=pk)

    if request.method == "POST":
        from dateutil.relativedelta import relativedelta

        plan = request.POST.get("plan", "MONTHLY")

        months = {
            "MONTHLY": 1,
            "QUARTERLY": 3,
            "HALF_YEARLY": 6,
            "YEARLY": 12,
        }.get(plan, 1)

        today = timezone.localdate()

        start = (
            max(today, member.membership_end + timedelta(days=1))
            if member.membership_end >= today
            else today
        )

        old_end = member.membership_end

        member.plan = plan
        member.membership_start = start
        member.membership_end = (
            start + relativedelta(months=months)
            - timedelta(days=1)
        )

        member.fees_amount = (
            request.POST.get("fees_amount")
            or member.fees_amount
        )

        member.fees_paid = (
            request.POST.get("fees_paid") or "0"
        )

        member.save()

        log_activity(
            request,
            "RENEW",
            member,
            f"{plan}: expiry {old_end} -> {member.membership_end}"
        )

        messages.success(request, "Membership renewed.")

        return redirect("member_detail", pk=pk)

    return render(
        request,
        "members/renew.html",
        {"member": member}
    )


@login_required
def member_payment(request, pk):
    member = get_object_or_404(Member, pk=pk)

    form = PaymentForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        payment = form.save(commit=False)

        if payment.amount <= 0:
            form.add_error(
                "amount",
                "Payment must be greater than zero."
            )

        elif payment.amount > member.pending_fees:
            form.add_error(
                "amount",
                f"Payment cannot exceed pending amount "
                f"₹{member.pending_fees}."
            )

        else:
            with transaction.atomic():
                payment.member = member
                payment.recorded_by = request.user
                payment.save()

                member.fees_paid += payment.amount
                member.save(
                    update_fields=["fees_paid", "updated_at"]
                )

                log_activity(
                    request,
                    "PAYMENT",
                    member,
                    f"Rs {payment.amount} via "
                    f"{payment.method or 'n/a'}"
                )

            messages.success(
                request,
                "Payment recorded successfully."
            )

            return redirect("member_detail", pk=pk)

    return render(
        request,
        "members/payment_form.html",
        {
            "member": member,
            "form": form
        }
    )


@login_required
def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)

    if request.method == "POST":
        member_name = member.full_name
        member_label = str(member)

        ip = (
            request.META.get(
                "HTTP_X_FORWARDED_FOR", ""
            ).split(",")[0].strip()
            or request.META.get("REMOTE_ADDR")
            or None
        )

        ActivityLog.objects.create(
            user=request.user,
            username=request.user.username,
            action="DELETE",
            member=None,
            member_label=member_label,
            details=f"Deleted member: {member_name}",
            device=request.META.get(
                "HTTP_USER_AGENT", ""
            )[:255],
            ip_address=ip,
        )

        member.delete()

        messages.success(
            request,
            f"{member_name} deleted successfully."
        )

        return redirect("member_list")

    return render(
        request,
        "members/member_confirm_delete.html",
        {"member": member}
    )


@login_required
def activity_log(request):
    page = Paginator(
        ActivityLog.objects.select_related("member"),
        25
    ).get_page(request.GET.get("page"))

    return render(
        request,
        "members/activity.html",
        {"page": page}
    )
@login_required
def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)

    if request.method == "POST":
        member.delete()
        messages.success(request, "Member deleted successfully.")
        return redirect("member_list")

    return render(
        request,
        "members/member_confirm_delete.html",
        {"member": member}
    )
@login_required
def member_delete(request, pk):
    member = get_object_or_404(Member, pk=pk)

    if request.method == "POST":
        member.delete()
        messages.success(request, "Member deleted successfully.")
        return redirect("member_list")

    return render(
        request,
        "members/member_confirm_delete.html",
        {"member": member}
    )