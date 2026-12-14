
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from . import views

urlpatterns = [
    # Database
    path(
        "api/health/database/",
        views.database_health,
        name="database-health",
    ),

    # Authentication
    path("api/auth/csrf/", views.csrf_token, name="csrf-token"),
    path("api/auth/login/", views.login_view, name="login"),
    path("api/auth/logout/", views.logout_view, name="logout"),
    path("api/auth/me/", views.current_account, name="current-account"),

    # Password recovery
    path(
        "api/auth/forgot-password/",
        views.forgot_password_view,
        name="forgot-password",
    ),
    path(
        "api/auth/reset-password/",
        views.reset_password_view,
        name="reset-password",
    ),

    # Admin dashboard
    path(
        "api/admin/students/",
        views.admin_students,
        name="admin-students",
    ),
    path(
        "api/admin/dashboard/stats/",
        views.admin_dashboard_stats,
        name="admin-dashboard-stats",
    ),

    # Admin listing management
    path(
        "api/admin/listings/",
        views.admin_listings,
        name="admin-listings",
    ),
    path(
        "api/admin/listings/<int:listing_id>/decision/",
        views.admin_listing_decision,
        name="admin-listing-decision",
    ),

    # Student APIs
    path(
        "api/students/me/profile/",
        views.student_profile,
        name="student-profile",
    ),
    path(
        "api/students/register/",
        views.register_student,
        name="student-register"
    ),
    path(
        "api/students/me/verification-status/",
        views.student_verification_status,
        name="student-verification-status",
    ),
    path(
        "api/students/me/display-name/",
        views.update_student_display_name,
        name="update-student-display-name",
    ),

    # Student seller listings
    path(
        "api/students/me/listings/",
        views.student_listings,
        name="student-listings",
    ),

    # Public approved seller listings
    path(
        "api/listings/approved/",
        views.approved_listings,
        name="approved-listings",
    ),

    # Marketplace Catalog
    path(
        "api/catalog",
        views.catalog_list,
        name="catalog-list",
    ),

    # Locker APIs
    path(
        "api/students/me/lockers/",
        views.student_lockers,
        name="student-lockers",
    ),
    path(
        "api/admin/lockers/",
        views.admin_lockers,
        name="admin-lockers",
    ),

    # Payment
    path(
        "api/payment/create-checkout",
        views.create_checkout,
        name="create-checkout",
    ),
]

# Media files during local development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
