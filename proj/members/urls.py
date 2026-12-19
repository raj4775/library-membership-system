
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("members/", views.member_list, name="member_list"),
    path("members/add/", views.member_create, name="member_create"),

    path(
        "members/<int:pk>/",
        views.member_detail,
        name="member_detail"
    ),

    path(
        "members/<int:pk>/edit/",
        views.member_edit,
        name="member_edit"
    ),

    path(
        "members/<int:pk>/renew/",
        views.member_renew,
        name="member_renew"
    ),

    path(
        "members/<int:pk>/payment/",
        views.member_payment,
        name="member_payment"
    ),

    path(
        "members/<int:pk>/delete/",
        views.member_delete,
        name="member_delete"
    ),
    path(
    "members/<int:pk>/delete/",
    views.member_delete,
    name="member_delete"
    ),
    path(
    "members/<int:pk>/delete/",
    views.member_delete,
    name="member_delete"
    ),

    path("activity/", views.activity_log, name="activity_log"),

]
