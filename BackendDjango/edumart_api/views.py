import io
import uuid

from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from PIL import Image

import urllib.error
import urllib.request
from django.db.models import Count, Q
import json
import hashlib
import secrets
import logging
import base64

from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import connection, transaction
from django.db.models.functions import Lower, Trim
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone

from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.views.decorators.http import (
    require_GET,
    require_POST,
    require_http_methods,
)

from .models import (
    AdminAccount,
    Student,
    Listing,
    CatalogItem,
    PasswordResetToken,
    VerificationAuditLog,
)

from .passwords import verify_password, hash_new_password


logger = logging.getLogger(__name__)


def get_admin_session(request):
    """Return the authenticated admin account, or an error response."""
    if request.session.get("account_type") != "admin":
        return None, JsonResponse(
            {"success": False, "message": "Administrator access required."},
            status=403,
        )

    admin = AdminAccount.objects.filter(
        admin_id=request.session.get("admin_id")
    ).first()

    if not admin:
        request.session.flush()
        return None, JsonResponse(
            {"success": False, "message": "Administrator session is invalid."},
            status=401,
        )

    return admin, None


def get_student_session(request):
    """Return the authenticated student, or an error response."""
    if request.session.get("account_type") != "student":
        return None, JsonResponse(
            {"success": False, "message": "Student authentication required."},
            status=401,
        )

    student = Student.objects.filter(
        student_id=request.session.get("student_id")
    ).first()

    if not student:
        request.session.flush()
        return None, JsonResponse(
            {"success": False, "message": "Student session is invalid."},
            status=401,
        )

    return student, None


@csrf_protect
@require_POST
def register_student(request):
    """Register a student using the existing PostgreSQL students table."""

    full_name = request.POST.get("full_name", "").strip()
    email = request.POST.get("institutional_email", "").strip().lower()
    student_number = request.POST.get("student_number", "").strip()
    school = request.POST.get("school", "").strip()
    college = request.POST.get("college", "").strip()
    program = request.POST.get("program", "").strip()
    year_level = request.POST.get("year_level", "").strip()
    contact = request.POST.get("contact", "").strip()
    password = request.POST.get("password", "")

    uploaded_file = request.FILES.get("student_id")

    required_fields = {
        "Full name": full_name,
        "Institutional email": email,
        "Student number": student_number,
        "School": school,
        "College": college,
        "Program": program,
    }

    missing = [
        label for label, value in required_fields.items()
        if not value
    ]

    if missing:
        return JsonResponse({
            "success": False,
            "message": "Required fields are missing: "
                       + ", ".join(missing),
        }, status=400)

    if "@" not in email or len(email) > 255:
        return JsonResponse({
            "success": False,
            "message": "Enter a valid institutional email."
        }, status=400)

    if len(full_name) > 160 or len(student_number) > 80:
        return JsonResponse({
            "success": False,
            "message": "Name or student number is too long."
        }, status=400)

    if len(school) > 160 or len(college) > 160 or len(program) > 160:
        return JsonResponse({
            "success": False,
            "message": "School, college, or program is too long."
        }, status=400)

    if len(year_level) > 40 or len(contact) > 40:
        return JsonResponse({
            "success": False,
            "message": "Year level or contact information is too long."
        }, status=400)

    if not isinstance(password, str) or len(password) < 8:
        return JsonResponse({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }, status=400)

    if len(password) > 128:
        return JsonResponse({
            "success": False,
            "message": "Password is too long."
        }, status=400)

    if not uploaded_file:
        return JsonResponse({
            "success": False,
            "message": "Student ID photo is required."
        }, status=400)

    # Check for existing email or student number.
    existing = Student.objects.filter(
        Q(institutional_email__iexact=email)
        | Q(student_number=student_number)
    ).first()

    if existing:
        return JsonResponse({
            "success": False,
            "message": (
                "An account with this institutional email "
                "or student number already exists."
            )
        }, status=409)

    # Validate the actual uploaded image.
    if uploaded_file.size <= 0 or uploaded_file.size > 5 * 1024 * 1024:
        return JsonResponse({
            "success": False,
            "message": "Student ID image must not exceed 5 MB."
        }, status=400)

    try:
        image_data = uploaded_file.read()
        uploaded_file.seek(0)

        image = Image.open(io.BytesIO(image_data))
        image.verify()

        image_format = image.format

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError()

        extension = ALLOWED_IMAGE_FORMATS[image_format]

    except Exception:
        return JsonResponse({
            "success": False,
            "message": "Upload a valid JPG, PNG, or WEBP image."
        }, status=400)

    saved_path = None

    try:
        with transaction.atomic():
            now = timezone.now()

            # Save the Student ID image using a generated filename.
            filename = (
                f"student_ids/{uuid.uuid4().hex}{extension}"
            )

            saved_path = default_storage.save(
                filename,
                ContentFile(image_data)
            )

            student = Student.objects.create(
                full_name=full_name,
                institutional_email=email,
                student_number=student_number,
                school=school,
                college=college,
                program=program,
                password_hash=hash_new_password(password),
                year_level=year_level or None,
                contact=contact or None,
                document_path=saved_path,
                verification_status="PENDING",
                verification_reason=None,
                verified_by=None,
                verified_at=None,
                display_name=full_name,
                created_at=now,
                updated_at=now,
            )

            # Establish a Django session for the newly registered student.
            request.session.cycle_key()
            request.session["account_type"] = "student"
            request.session["student_id"] = student.student_id
            request.session.pop("admin_id", None)

        return JsonResponse({
            "success": True,
            "message": "Registration submitted successfully.",
            "student": {
                "student_id": student.student_id,
                "full_name": student.full_name,
                "institutional_email": student.institutional_email,
                "student_number": student.student_number,
                "verification_status": student.verification_status,
            }
        }, status=201)

    except Exception:
        if saved_path:
            default_storage.delete(saved_path)

        logger.exception("Student registration failed.")

        return JsonResponse({
            "success": False,
            "message": "Unable to complete student registration."
        }, status=500)


@require_GET
def student_profile(request):
    student, error = get_student_session(request)
    if error:
        return error

    return JsonResponse({
        "success": True,
        "student": {
            "student_id": student.student_id,
            "full_name": student.full_name,
            "display_name": student.display_name,
            "institutional_email": student.institutional_email,
            "student_number": student.student_number,
            "school": student.school,
            "college": student.college,
            "program": student.program,
            "year_level": student.year_level,
            "contact": student.contact,
            "verification_status": student.verification_status,
            "verification_reason": student.verification_reason,
        },
    })


@require_GET
def student_verification_status(request):
    student, error = get_student_session(request)
    if error:
        return error

    return JsonResponse({
        "success": True,
        "student": {
            "student_id": student.student_id,
            "verification_status": student.verification_status,
            "verification_reason": student.verification_reason,
            "verified_at": (
                student.verified_at.isoformat()
                if student.verified_at else None
            ),
        },
    })


@require_http_methods(["PATCH"])
def update_student_display_name(request):
    student, error = get_student_session(request)
    if error:
        return error

    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request body.",
        }, status=400)

    display_name = payload.get("displayName")

    if not isinstance(display_name, str):
        return JsonResponse({
            "success": False,
            "message": "Display name must be text.",
        }, status=400)

    display_name = "".join(
        character for character in display_name
        if character.isprintable()
    ).strip()

    if not display_name:
        return JsonResponse({
            "success": False,
            "message": "Display name cannot be empty.",
        }, status=400)

    if len(display_name) > 80:
        return JsonResponse({
            "success": False,
            "message": "Display name cannot exceed 80 characters.",
        }, status=400)

    student.display_name = display_name
    student.save(update_fields=["display_name"])

    return JsonResponse({
        "success": True,
        "displayName": student.display_name,
    })


@require_GET
def catalog_list(request):
    items = CatalogItem.objects.order_by("item_id")

    results = [
        {
            "item_id": item.item_id,
            "category": item.category,
            "name": item.name,
            "seller": item.seller,
            "price_centavos": item.price_centavos,
            "icon": item.icon,
            "condition_label": item.condition_label,
            "stock": item.stock,
        }
        for item in items
    ]

    return JsonResponse({
        "success": True,
        "items": results,
    })


# ============================================================
# SELLER LISTINGS AND PHOTO UPLOAD
# ============================================================

MAX_LISTING_PHOTOS = 5
MAX_LISTING_PHOTO_SIZE = 5 * 1024 * 1024
MAX_TOTAL_PHOTO_SIZE = 20 * 1024 * 1024

ALLOWED_IMAGE_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}


def listing_payload(listing, request):
    """Convert a listing into a JSON-friendly response."""

    seller = Student.objects.filter(
        student_id=listing.seller_id
    ).first()

    photos = listing.photos or []

    photo_urls = [
        request.build_absolute_uri(default_storage.url(path))
        for path in photos
    ]

    latest_audit = (
        VerificationAuditLog.objects
        .filter(listing_id=listing.listing_id)
        .order_by("-created_at")
        .first()
    )

    return {
        "listing_id": listing.listing_id,
        "seller_id": listing.seller_id,
        "seller_name": (
            seller.display_name or seller.full_name
            if seller else "Unknown Seller"
        ),
        "item_name": listing.item_name,
        "category": listing.category,
        "description": listing.description,
        "condition_label": listing.condition_label,
        "price_centavos": listing.price_centavos,
        "listing_status": listing.listing_status,
        "photos": photo_urls,
        "admin_reason": (
            latest_audit.reason if latest_audit else None
        ),
        "created_at": (
            listing.created_at.isoformat()
            if listing.created_at else None
        ),
        "updated_at": (
            listing.updated_at.isoformat()
            if listing.updated_at else None
        ),
    }


def validate_listing_photo(uploaded_file):
    """Validate actual image content, not just its filename."""

    if uploaded_file.size <= 0:
        raise ValueError("An uploaded photo is empty.")

    if uploaded_file.size > MAX_LISTING_PHOTO_SIZE:
        raise ValueError(
            "Each photo must not exceed 5 MB."
        )

    image_data = uploaded_file.read()

    uploaded_file.seek(0)

    try:
        image = Image.open(io.BytesIO(image_data))
        image.verify()

        image_format = image.format

    except Exception:
        raise ValueError(
            "One of your uploaded files is not a valid image."
        )

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ValueError(
            "Only JPG, PNG, and WEBP images are allowed."
        )

    return (
        image_data,
        ALLOWED_IMAGE_FORMATS[image_format]
    )


@csrf_protect
@require_http_methods(["GET", "POST"])
def student_listings(request):

    student, error = get_student_session(request)

    if error:
        return error

    # --------------------------------------------------------
    # GET: Load the current student's own listings
    # --------------------------------------------------------

    if request.method == "GET":

        listings = Listing.objects.filter(
            seller_id=student.student_id
        ).order_by("-created_at")

        return JsonResponse({
            "success": True,
            "listings": [
                listing_payload(listing, request)
                for listing in listings
            ]
        })

    # --------------------------------------------------------
    # POST: Create a new listing
    # --------------------------------------------------------

    if (
        (student.verification_status or "").strip().upper()
        != "VERIFIED"
    ):
        return JsonResponse({
            "success": False,
            "message": (
                "Your student account must be verified "
                "before you can create a listing."
            )
        }, status=403)

    item_name = request.POST.get("item_name", "").strip()
    category = request.POST.get("category", "").strip()
    description = request.POST.get("description", "").strip()
    condition_label = request.POST.get(
        "condition_label", ""
    ).strip()

    raw_price = request.POST.get("price", "").strip()

    if not item_name or not category or not condition_label:
        return JsonResponse({
            "success": False,
            "message": (
                "Item name, category, and condition are required."
            )
        }, status=400)

    if len(item_name) > 180 or len(category) > 100:
        return JsonResponse({
            "success": False,
            "message": "Item name or category is too long."
        }, status=400)

    if len(condition_label) > 60:
        return JsonResponse({
            "success": False,
            "message": "Condition label is too long."
        }, status=400)

    if len(description) > 5000:
        return JsonResponse({
            "success": False,
            "message": "Description cannot exceed 5,000 characters."
        }, status=400)

    try:
        price = Decimal(raw_price)

        if not price.is_finite() or price <= 0:
            raise ValueError()

        price_centavos = int(price * 100)

        if price_centavos <= 0:
            raise ValueError()

    except (InvalidOperation, ValueError):
        return JsonResponse({
            "success": False,
            "message": "Enter a valid price greater than zero."
        }, status=400)

    uploaded_photos = request.FILES.getlist("photos")

    if not uploaded_photos:
        return JsonResponse({
            "success": False,
            "message": "Upload at least one item photo."
        }, status=400)

    if len(uploaded_photos) > MAX_LISTING_PHOTOS:
        return JsonResponse({
            "success": False,
            "message": "You can upload a maximum of 5 photos."
        }, status=400)

    total_size = sum(
        photo.size for photo in uploaded_photos
    )

    if total_size > MAX_TOTAL_PHOTO_SIZE:
        return JsonResponse({
            "success": False,
            "message": "Total photo size cannot exceed 20 MB."
        }, status=400)

    saved_paths = []

    try:

        # Validate and save each image.
        for uploaded_file in uploaded_photos:

            image_data, extension = validate_listing_photo(
                uploaded_file
            )

            filename = (
                f"listings/{student.student_id}/"
                f"{uuid.uuid4().hex}{extension}"
            )

            saved_path = default_storage.save(
                filename,
                ContentFile(image_data)
            )

            saved_paths.append(saved_path)

        # Create listing only after all photos are saved.
        now = timezone.now()

        listing = Listing.objects.create(
            seller_id=student.student_id,
            item_name=item_name,
            category=category,
            description=description or None,
            condition_label=condition_label,
            price_centavos=price_centavos,
            photos=saved_paths,
            listing_status="PENDING_REVIEW",
            created_at=now,
            updated_at=now,
        )

        return JsonResponse({
            "success": True,
            "message": (
                "Your listing has been submitted "
                "and is waiting for admin approval."
            ),
            "listing": listing_payload(listing, request),
        }, status=201)

    except ValueError as exc:

        for path in saved_paths:
            default_storage.delete(path)

        return JsonResponse({
            "success": False,
            "message": str(exc),
        }, status=400)

    except Exception:

        logger.exception("Unable to create student listing.")

        for path in saved_paths:
            default_storage.delete(path)

        return JsonResponse({
            "success": False,
            "message": "Unable to submit your listing."
        }, status=500)


# ============================================================
# PUBLIC APPROVED LISTINGS
# ============================================================

@require_GET
def approved_listings(request):

    listings = Listing.objects.filter(
        listing_status__iexact="APPROVED"
    ).order_by("-created_at")

    return JsonResponse({
        "success": True,
        "listings": [
            listing_payload(listing, request)
            for listing in listings
        ]
    })


# ============================================================
# ADMIN LISTING MANAGEMENT
# ============================================================

@require_GET
def admin_listings(request):

    admin, error = get_admin_session(request)

    if error:
        return error

    status_filter = request.GET.get(
        "status", "PENDING"
    ).strip().upper()

    queryset = Listing.objects.all()

    if status_filter == "PENDING":
        queryset = queryset.filter(
            Q(listing_status__iexact="PENDING")
            | Q(listing_status__iexact="PENDING_REVIEW")
        )

    elif status_filter in {"APPROVED", "REJECTED"}:
        queryset = queryset.filter(
            listing_status__iexact=status_filter
        )

    elif status_filter != "ALL":
        return JsonResponse({
            "success": False,
            "message": "Invalid listing status filter."
        }, status=400)

    queryset = queryset.order_by("-created_at")

    return JsonResponse({
        "success": True,
        "listings": [
            listing_payload(listing, request)
            for listing in queryset
        ]
    })


# ============================================================
# ADMIN APPROVE OR REJECT LISTING
# ============================================================

@csrf_protect
@require_POST
def admin_listing_decision(request, listing_id):

    admin, error = get_admin_session(request)

    if error:
        return error

    try:
        payload = json.loads(request.body or "{}")

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request body."
        }, status=400)

    decision = str(
        payload.get("status", "")
    ).strip().upper()

    reason = str(
        payload.get("reason", "")
    ).strip()

    if decision not in {"APPROVED", "REJECTED"}:
        return JsonResponse({
            "success": False,
            "message": "Decision must be APPROVED or REJECTED."
        }, status=400)

    if decision == "REJECTED" and not reason:
        return JsonResponse({
            "success": False,
            "message": "A rejection reason is required."
        }, status=400)

    if len(reason) > 5000:
        return JsonResponse({
            "success": False,
            "message": "Reason is too long."
        }, status=400)

    try:

        with transaction.atomic():

            listing = (
                Listing.objects
                .select_for_update()
                .filter(listing_id=listing_id)
                .first()
            )

            if not listing:
                return JsonResponse({
                    "success": False,
                    "message": "Listing not found."
                }, status=404)

            previous_status = (
                listing.listing_status or ""
            ).strip().upper()

            if previous_status not in {
                "PENDING",
                "PENDING_REVIEW"
            }:
                return JsonResponse({
                    "success": False,
                    "message": (
                        "This listing has already been reviewed."
                    )
                }, status=409)

            listing.listing_status = decision
            listing.updated_at = timezone.now()

            listing.save(update_fields=[
                "listing_status",
                "updated_at"
            ])

            VerificationAuditLog.objects.create(
                student_id=None,
                listing_id=listing.listing_id,
                admin_id=admin.admin_id,
                action=f"LISTING_{decision}",
                previous_status=previous_status,
                new_status=decision,
                reason=reason or None,
                created_at=timezone.now(),
            )

        return JsonResponse({
            "success": True,
            "message": (
                "Listing approved."
                if decision == "APPROVED"
                else "Listing rejected."
            ),
            "listing_id": listing.listing_id,
            "listing_status": listing.listing_status,
        })

    except Exception:

        logger.exception(
            "Admin listing decision failed."
        )

        return JsonResponse({
            "success": False,
            "message": "Unable to update listing status."
        }, status=500)


@require_GET
def admin_students(request):
    admin, error = get_admin_session(request)
    if error:
        return error

    students = Student.objects.order_by("-created_at", "-student_id")

    results = []
    for student in students:
        results.append({
            "student_id": student.student_id,
            "full_name": student.full_name,
            "institutional_email": student.institutional_email,
            "student_number": student.student_number,
            "school": student.school,
            "college": student.college,
            "program": student.program,
            "year_level": student.year_level,
            "contact": student.contact,
            "verification_status": student.verification_status,
            "verification_reason": student.verification_reason,
            "created_at": (
                student.created_at.isoformat()
                if student.created_at else None
            ),
            "document_available": bool(student.document_path),
        })

    return JsonResponse({
        "success": True,
        "students": results,
    })


@require_GET
def admin_dashboard_stats(request):
    admin, error = get_admin_session(request)
    if error:
        return error

    student_stats = Student.objects.aggregate(
        total=Count("student_id"),
        pending=Count(
            "student_id",
            filter=Q(verification_status__iexact="PENDING"),
        ),
        verified=Count(
            "student_id",
            filter=Q(verification_status__iexact="VERIFIED"),
        ),
        suspended=Count(
            "student_id",
            filter=Q(verification_status__iexact="SUSPENDED"),
        ),
    )

    pending_listings = Listing.objects.filter(
        Q(listing_status__iexact="PENDING")
        | Q(listing_status__iexact="PENDING_REVIEW")
    ).count()

    return JsonResponse({
        "success": True,
        "stats": {
            "totalStudents": student_stats["total"],
            "pendingVerification": student_stats["pending"],
            "verifiedStudents": student_stats["verified"],
            "pendingListings": pending_listings,
            "suspendedAccounts": student_stats["suspended"],
        },
    })


def fetch_receipt_lockers():
    """Fetch locker data securely from the receipt service."""
    service_url = settings.RECEIPT_SERVICE_URL.rstrip("/")
    internal_key = settings.INTERNAL_API_KEY

    if not internal_key:
        raise RuntimeError("INTERNAL_API_KEY is not configured.")

    request = urllib.request.Request(
        f"{service_url}/lockers/status",
        headers={"x-internal-key": internal_key},
        method="GET",
    )

    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Receipt service returned HTTP {exc.code}."
        ) from exc

    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Cannot connect to the receipt service. Check whether it is running."
        ) from exc

    lockers = data.get("lockers", [])

    if not isinstance(lockers, list):
        raise RuntimeError("Invalid locker data received.")

    return lockers


def summarize_lockers(lockers):
    return {
        "total": len(lockers),
        "available": sum(
            locker.get("status") == "AVAILABLE" for locker in lockers
        ),
        "reserved": sum(
            locker.get("status") == "RESERVED" for locker in lockers
        ),
        "occupied": sum(
            locker.get("status") == "OCCUPIED" for locker in lockers
        ),
    }


@require_GET
def student_lockers(request):
    student, error = get_student_session(request)

    if error:
        return error

    try:
        lockers = fetch_receipt_lockers()

        student_email = (
            student.institutional_email or ""
        ).strip().lower()

        mine = []

        for locker in lockers:
            if locker.get("status") != "OCCUPIED":
                continue

            buyer_student_id = locker.get("buyerStudentId")

            if buyer_student_id:
                belongs_to_student = (
                    str(buyer_student_id) == str(student.student_id)
                )
            else:
                belongs_to_student = (
                    str(locker.get("customerEmail") or "").strip().lower()
                    == student_email
                )

            if belongs_to_student:
                mine.append({
                    "lockerId": locker.get("lockerId"),
                    "orderId": locker.get("orderId"),
                    "items": locker.get("items", []),
                    "paidAt": locker.get("paidAt"),
                    "qrExpiresAt": locker.get("qrExpiresAt"),
                    "qrExpired": locker.get("qrExpired", False),
                })

        return JsonResponse({
            "success": True,
            "summary": summarize_lockers(lockers),
            "lockers": [
                {
                    "lockerId": locker.get("lockerId"),
                    "status": locker.get("status"),
                }
                for locker in lockers
            ],
            "mine": mine,
            "updatedAt": timezone.now().isoformat(),
        })

    except Exception:
        logger.exception("Student locker request failed.")
        return JsonResponse({
            "success": False,
            "message": "Unable to load locker information.",
        }, status=503)


@require_GET
def admin_lockers(request):
    admin, error = get_admin_session(request)

    if error:
        return error

    try:
        lockers = fetch_receipt_lockers()

        return JsonResponse({
            "success": True,
            "summary": summarize_lockers(lockers),
            "lockers": lockers,
            "updatedAt": timezone.now().isoformat(),
        })

    except Exception:
        logger.exception("Admin locker request failed.")
        return JsonResponse({
            "success": False,
            "message": "Unable to load locker information.",
        }, status=503)


@require_GET
def database_health(_request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return JsonResponse({"connected": True, "database": connection.settings_dict["NAME"]})
    except Exception:
        return JsonResponse({"connected": False, "message": "Database is unavailable."}, status=503)


@ensure_csrf_cookie
def csrf_token(request):
    return JsonResponse({
        "csrfToken": get_token(request)
    })


@csrf_protect
@require_POST
def login_view(request):
    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"success": False, "message": "Invalid request body."}, status=400)

    email = str(payload.get("email", "")).strip().lower()
    password = payload.get("password", "")
    if not email or not isinstance(password, str) or not password:
        return JsonResponse({"success": False, "message": "Email and password are required."}, status=400)

    admin = (
        AdminAccount.objects
        .annotate(normalized_email=Lower(Trim("email")))
        .filter(normalized_email=email)
        .first()
    )

    student = (
        Student.objects
        .annotate(normalized_email=Lower(Trim("institutional_email")))
        .filter(normalized_email=email)
        .first()
    )

    if admin and verify_password(password, admin.password_hash):
        request.session.cycle_key()
        request.session["account_type"] = "admin"
        request.session["admin_id"] = admin.admin_id
        request.session.pop("student_id", None)
        return JsonResponse({"success": True, "account": {
            "accountType": "admin", "adminId": admin.admin_id,
            "email": admin.email, "name": admin.name,
        }})

    if student and verify_password(password, student.password_hash):
        request.session.cycle_key()
        request.session["account_type"] = "student"
        request.session["student_id"] = student.student_id
        request.session.pop("admin_id", None)
        return JsonResponse({"success": True, "account": {
            "accountType": "student", "studentId": student.student_id,
            "email": student.institutional_email, "name": student.full_name,
            "verificationStatus": student.verification_status,
        }})

    return JsonResponse({"success": False, "message": "Invalid email or password."}, status=401)


@csrf_protect
@require_POST
def logout_view(request):
    request.session.flush()
    return JsonResponse({"success": True})


@require_GET
def current_account(request):
    account_type = request.session.get("account_type")
    if account_type == "admin":
        admin = AdminAccount.objects.filter(
            admin_id=request.session.get("admin_id")).first()
        if admin:
            return JsonResponse({"authenticated": True, "account": {
                "accountType": "admin", "adminId": admin.admin_id,
                "email": admin.email, "name": admin.name,
            }})
    elif account_type == "student":
        student = Student.objects.filter(
            student_id=request.session.get("student_id")).first()
        if student:
            return JsonResponse({"authenticated": True, "account": {
                "accountType": "student", "studentId": student.student_id,
                "email": student.institutional_email, "name": student.full_name,
                "verificationStatus": student.verification_status,
            }})
    request.session.flush()
    return JsonResponse({"authenticated": False}, status=401)


RESET_REQUEST_MESSAGE = (
    "If an account exists for that email, "
    "a password reset link will be sent shortly."
)


@csrf_protect
@require_POST
def forgot_password_view(request):
    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request body."
        }, status=400)

    email_address = str(payload.get("email", "")).strip().lower()

    if not email_address or len(email_address) > 255 or "@" not in email_address:
        return JsonResponse({
            "success": True,
            "message": RESET_REQUEST_MESSAGE
        })

    # Basic rate limiting: one request per IP/email per minute.
    ip = request.META.get("REMOTE_ADDR", "unknown")

    throttle_key = "pwreset:" + hashlib.sha256(
        f"{ip}:{email_address}".encode()
    ).hexdigest()

    if cache.get(throttle_key):
        return JsonResponse({
            "success": True,
            "message": RESET_REQUEST_MESSAGE
        })

    cache.set(throttle_key, True, timeout=60)

    admin = (
        AdminAccount.objects
        .annotate(normalized_email=Lower(Trim("email")))
        .filter(normalized_email=email_address)
        .first()
    )

    student = (
        Student.objects
        .annotate(normalized_email=Lower(Trim("institutional_email")))
        .filter(normalized_email=email_address)
        .first()
    )

    account = None
    account_type = None

    if admin:
        account = admin
        account_type = "admin"
    elif student:
        account = student
        account_type = "student"

    if account:
        account_id = (
            account.admin_id
            if account_type == "admin"
            else account.student_id
        )

        raw_token = secrets.token_urlsafe(40)

        token_hash = hashlib.sha256(
            raw_token.encode("utf-8")
        ).hexdigest()

        # Invalidate previous unused tokens.
        PasswordResetToken.objects.filter(
            account_type=account_type,
            account_id=account_id,
            used_at__isnull=True
        ).update(used_at=timezone.now())

        PasswordResetToken.objects.create(
            token_hash=token_hash,
            account_type=account_type,
            account_id=account_id,
            expires_at=timezone.now() + timedelta(minutes=15)
        )

        reset_url = (
            f"{settings.FRONTEND_URL.rstrip('/')}"
            f"/reset-password?token={raw_token}"
        )

        message = (
            "We received a request to reset your EduMart password.\n\n"
            f"Click this link within 15 minutes:\n{reset_url}\n\n"
            "If you did not request this, ignore this email."
        )

        recipient = (
            account.email
            if account_type == "admin"
            else account.institutional_email
        )

        try:
            send_mail(
                subject="Reset your EduMart password",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False
            )
        except Exception:
            logger.exception(
                "EduMart password reset email could not be sent."
            )

    return JsonResponse({
        "success": True,
        "message": RESET_REQUEST_MESSAGE
    })


@csrf_protect
@require_POST
def reset_password_view(request):
    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request body."
        }, status=400)

    raw_token = str(payload.get("token", ""))
    new_password = payload.get("new_password", "")

    if (
        not raw_token
        or not isinstance(new_password, str)
        or len(new_password) < 8
    ):
        return JsonResponse({
            "success": False,
            "message": "Password must contain at least 8 characters."
        }, status=400)

    if len(new_password) > 128:
        return JsonResponse({
            "success": False,
            "message": "Password is too long."
        }, status=400)

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    with transaction.atomic():

        reset = (
            PasswordResetToken.objects
            .select_for_update()
            .filter(
                token_hash=token_hash,
                used_at__isnull=True,
                expires_at__gt=timezone.now()
            )
            .first()
        )

        if not reset:
            return JsonResponse({
                "success": False,
                "message": (
                    "Reset link is invalid, expired, or already used. "
                    "Please request a new one."
                )
            }, status=400)

        if reset.account_type == "admin":
            account = (
                AdminAccount.objects
                .select_for_update()
                .filter(admin_id=reset.account_id)
                .first()
            )

        elif reset.account_type == "student":
            account = (
                Student.objects
                .select_for_update()
                .filter(student_id=reset.account_id)
                .first()
            )

        else:
            account = None

        if not account:
            return JsonResponse({
                "success": False,
                "message": "Account associated with this link was not found."
            }, status=400)

        # Update only the password field.
        account.password_hash = hash_new_password(new_password)
        account.save(update_fields=["password_hash"])

        # Mark token as used.
        reset.used_at = timezone.now()
        reset.save(update_fields=["used_at"])

        # Invalidate other outstanding reset links.
        PasswordResetToken.objects.filter(
            account_type=reset.account_type,
            account_id=reset.account_id,
            used_at__isnull=True
        ).exclude(
            pk=reset.pk
        ).update(used_at=timezone.now())

    return JsonResponse({
        "success": True,
        "message": "Password successfully changed. You can now log in."
    })


@require_POST
@csrf_protect
def create_checkout(request):
    """
    Create an EduMart order and PayMongo Hosted Checkout Session.
    Uses the authenticated Django student session.
    """

    student, error = get_student_session(request)
    if error:
        return error

    if (student.verification_status or "").strip().upper() != "VERIFIED":
        return JsonResponse({
            "success": False,
            "message": "Student account verification is required before checkout."
        }, status=403)

    if not settings.PAYMONGO_SECRET_KEY:
        return JsonResponse({
            "success": False,
            "message": "PayMongo is not configured on the server."
        }, status=503)

    try:
        payload = json.loads(request.body or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request body."
        }, status=400)

    items = payload.get("items")
    buyer_email = payload.get("buyerEmail")
    payment_method = payload.get("paymentMethod", "gcash")

    if not isinstance(items, list) or not items:
        return JsonResponse({
            "success": False,
            "message": "Your cart is empty."
        }, status=400)

    if not isinstance(buyer_email, str) or "@" not in buyer_email:
        return JsonResponse({
            "success": False,
            "message": "A valid buyer email is required."
        }, status=400)

    buyer_email = buyer_email.strip()

    allowed_methods = {"gcash", "card", "qrph"}
    if payment_method not in allowed_methods:
        return JsonResponse({
            "success": False,
            "message": "Invalid payment method."
        }, status=400)

    # Validate positional cart entries and combine duplicate item IDs.
    wanted = {}

    for item in items:
        if not isinstance(item, list) or len(item) < 8:
            return JsonResponse({
                "success": False,
                "message": "Invalid item in cart."
            }, status=400)

        try:
            item_id = int(item[0])
            quantity = int(item[7])
        except (TypeError, ValueError):
            return JsonResponse({
                "success": False,
                "message": "Invalid item ID or quantity."
            }, status=400)

        if item_id <= 0 or quantity <= 0:
            return JsonResponse({
                "success": False,
                "message": "Invalid item ID or quantity."
            }, status=400)

        wanted[item_id] = wanted.get(item_id, 0) + quantity

    # Re-read authoritative names, prices and stock from PostgreSQL.
    catalog_rows = CatalogItem.objects.filter(
        item_id__in=list(wanted.keys())
    )

    catalog_by_id = {
        item.item_id: item
        for item in catalog_rows
    }

    order_items = []

    for item_id, quantity in wanted.items():
        catalog_item = catalog_by_id.get(item_id)

        if not catalog_item:
            return JsonResponse({
                "success": False,
                "message": "An item in your cart is no longer available."
            }, status=409)

        if catalog_item.stock < quantity:
            message = (
                f'Only {catalog_item.stock} of "{catalog_item.name}" left.'
                if catalog_item.stock > 0
                else f'"{catalog_item.name}" is sold out.'
            )
            return JsonResponse({
                "success": False,
                "message": message
            }, status=409)

        order_items.append({
            "itemId": catalog_item.item_id,
            "currency": "PHP",
            "amount": catalog_item.price_centavos,
            "name": catalog_item.name,
            "quantity": quantity
        })

    line_items = [
        {
            "currency": item["currency"],
            "amount": item["amount"],
            "name": item["name"],
            "quantity": item["quantity"]
        }
        for item in order_items
    ]

    order_amount = sum(
        item["amount"] * item["quantity"]
        for item in order_items
    )

    order_id = (
        f"ORDER-{int(timezone.now().timestamp() * 1000)}-"
        f"{secrets.token_hex(4)}"
    )

    customer_name = student.display_name or student.full_name

    # Register the unpaid order with the existing receipt service.
    receipt_payload = {
        "orderId": order_id,
        "customerName": customer_name,
        "customerEmail": buyer_email,
        "buyerStudentId": student.student_id,
        "amount": order_amount,
        "items": order_items
    }

    try:
        receipt_request = urllib.request.Request(
            f"{settings.RECEIPT_SERVICE_URL}/orders",
            data=json.dumps(receipt_payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(
            receipt_request,
            timeout=15
        ) as receipt_response:
            receipt_result = json.loads(
                receipt_response.read().decode("utf-8")
            )

        if not receipt_result.get("success"):
            raise ValueError("Receipt service did not register the order.")

    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        logger.error("Receipt order registration failed: %s", exc)
        return JsonResponse({
            "success": False,
            "message": "Unable to register your order with the receipt service."
        }, status=503)

    # Create the PayMongo Hosted Checkout Session.
    credentials = base64.b64encode(
        f"{settings.PAYMONGO_SECRET_KEY}:".encode("utf-8")
    ).decode("ascii")

    checkout_payload = {
        "data": {
            "attributes": {
                "line_items": line_items,
                "payment_method_types": list(dict.fromkeys([
                    payment_method, "card", "qrph"
                ])),
                "billing": {
                    "name": customer_name,
                    "email": buyer_email
                },
                "reference_number": order_id,
                "metadata": {
                    "order_id": order_id,
                    "student_id": str(student.student_id)
                },
                "description": "EduMart academic marketplace order",
                "send_email_receipt": bool(buyer_email),
                "show_description": True,
                "success_url": (
                    f"{settings.RECEIPT_PUBLIC_URL}"
                    f"/receipt/preview/{order_id}"
                ),
                "cancel_url": (
                    f"{settings.FRONTEND_URL}/?payment=cancelled"
                )
            }
        }
    }

    try:
        paymongo_request = urllib.request.Request(
            "https://api.paymongo.com/v2/checkout_sessions",
            data=json.dumps(checkout_payload).encode("utf-8"),
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(
            paymongo_request,
            timeout=30
        ) as paymongo_response:
            paymongo_data = json.loads(
                paymongo_response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        logger.error("PayMongo returned HTTP %s: %s", exc.code, error_body)

        return JsonResponse({
            "success": False,
            "message": "PayMongo could not create the checkout session."
        }, status=502)

    except (urllib.error.URLError, TimeoutError) as exc:
        logger.error("PayMongo connection failed: %s", exc)

        return JsonResponse({
            "success": False,
            "message": "Cannot connect to PayMongo."
        }, status=502)

    checkout_url = (
        paymongo_data.get("data", {})
        .get("attributes", {})
        .get("checkout_url")
    )

    if not checkout_url:
        logger.error("PayMongo returned no checkout URL.")
        return JsonResponse({
            "success": False,
            "message": "PayMongo did not return a checkout URL."
        }, status=502)

    return JsonResponse({
        "success": True,
        "checkoutUrl": checkout_url,
        "orderId": order_id
    })
