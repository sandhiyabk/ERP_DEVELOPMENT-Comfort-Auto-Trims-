from __future__ import annotations

from copy import deepcopy
from datetime import timedelta
import random
from typing import Any

from django.db import models
from django.db.utils import OperationalError
from django.http import HttpRequest
from django.utils import timezone

from .models import MaterialDraft
from .schema import load_schema

SESSION_KEY = "material_wizard_values"
SESSION_DRAFT_ID_KEY = "material_current_draft_id"
SHOW_VALIDATION_ERRORS_KEY = "material_show_validation_errors"


def get_schema() -> dict[str, Any]:
    return load_schema()


def infer_control(field: dict[str, Any]) -> str:
    field_type = field["type"].lower()
    source = field["source"].lower()
    if "check box" in field_type:
        return "checkbox"
    if "auto generate" in source or "auto calculated" in source:
        return "readonly"
    if field.get("reference") or "configuration" in source:
        return "select"
    if "numeric" in field_type:
        return "number"
    return "text"


def get_options(field: dict[str, Any], option_map: dict[str, list[str]]) -> list[str]:
    field_id = field["id"]
    if field_id in option_map:
        return option_map[field_id]
    reference = field.get("reference")
    if not reference:
        return []
    return [item.strip() for item in str(reference).split(",") if item.strip()]


def build_initial_values() -> dict[str, Any]:
    schema = get_schema()
    values: dict[str, Any] = {}
    for field in schema["fields"]:
        field_type = field["type"].lower()
        source = field["source"].lower()
        if "check box" in field_type:
            values[field["id"]] = field.get("example1") == "X"
        elif "auto generate" in source or "auto calculated" in source:
            values[field["id"]] = field.get("example1") or ""
        elif field["id"] == "companyId":
            values[field["id"]] = "COAT"
        else:
            values[field["id"]] = ""
    return values


def duplicate_sample_values(request: HttpRequest) -> None:
    values = build_initial_values()
    for field in get_schema()["fields"]:
        example2 = field.get("example2")
        if example2 is None:
            continue
        if infer_control(field) == "checkbox":
            values[field["id"]] = example2 == "X"
        else:
            values[field["id"]] = example2
    request.session[SESSION_KEY] = values
    request.session[SESSION_DRAFT_ID_KEY] = None
    request.session.modified = True


def reset_values(request: HttpRequest) -> None:
    request.session[SESSION_KEY] = build_initial_values()
    request.session[SESSION_DRAFT_ID_KEY] = None
    request.session.modified = True


def get_values(request: HttpRequest) -> dict[str, Any]:
    values = request.session.get(SESSION_KEY)
    if not values:
        values = build_initial_values()
        request.session[SESSION_KEY] = values
    return deepcopy(values)


def apply_recommendations(values: dict[str, Any], changed_field_id: str) -> None:
    # Automatic value generation or recommendation from description is disabled.
    return


def apply_field_update(request: HttpRequest, field_id: str, raw_value: str) -> None:
    schema = get_schema()
    values = get_values(request)
    field = next((item for item in schema["fields"] if item["id"] == field_id), None)
    if not field:
        return
    control = infer_control(field)
    if control == "checkbox":
        values[field_id] = raw_value.lower() in {"true", "on", "1", "yes"}
    else:
        values[field_id] = raw_value
    apply_recommendations(values, field_id)
    request.session[SESSION_KEY] = values
    request.session.modified = True


def get_current_draft_id(request: HttpRequest) -> int | None:
    return request.session.get(SESSION_DRAFT_ID_KEY)


def set_current_draft(request: HttpRequest, draft: MaterialDraft | None) -> None:
    request.session[SESSION_DRAFT_ID_KEY] = draft.id if draft else None
    request.session.modified = True


def generate_material_number(values: dict[str, Any]) -> str:
    material_type = str(values.get("materialType", "")).upper()
    prefix_map = {
        "RAW": "R",
        "SEMI": "S",
        "FIN": "F",
        "PACK": "P",
        "STAT": "T",
    }
    prefix = prefix_map.get(material_type, "M")
    return f"{prefix}{random.randint(100000000, 999999999)}"


def generate_unique_material_number(values: dict[str, Any], exclude_id: int | None = None) -> str:
    for _ in range(20):
        number = generate_material_number(values)
        queryset = MaterialDraft.objects.filter(material_number=number)
        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)
        if not queryset.exists():
            return number
    return generate_material_number(values)


def get_missing_required_fields(values: dict[str, Any]) -> list[dict[str, Any]]:
    missing = []
    for field in get_schema()["fields"]:
        if not is_required(field["id"]):
            continue
        value = values.get(field["id"])
        if isinstance(value, bool):
            empty = not value
        else:
            empty = not str(value or "").strip()
        if empty:
            missing.append(field)
    return missing


def validate_required_fields(values: dict[str, Any]) -> list[str]:
    return [field["label"] for field in get_missing_required_fields(values)]


def get_show_validation_errors(request: HttpRequest) -> bool:
    return bool(request.session.get(SHOW_VALIDATION_ERRORS_KEY, False))


def set_show_validation_errors(request: HttpRequest, show: bool) -> None:
    request.session[SHOW_VALIDATION_ERRORS_KEY] = show
    request.session.modified = True


def _is_numeric(value: Any) -> bool:
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _decimal_places(value: Any) -> int:
    text = str(value).strip()
    if "." not in text:
        return 0
    return len(text.rsplit(".", 1)[1])


def _total_digits(value: Any) -> int:
    return len(str(value).strip().lstrip("-").replace(".", ""))


def _integer_in_range(value: Any, low: int, high: int) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    if not text.isdigit():
        return "Must be a whole number."
    num = int(text)
    if not (low <= num <= high):
        return f"Must be between {low} and {high}."
    return None


def format_error_for(field: dict[str, Any], value: Any) -> str | None:
    field_id = field["id"]
    text = str(value or "").strip()
    if not text:
        return None
    if text in {"True", "False"}:
        return None

    if field_id == "materialDescription":
        if len(text) < 3:
            return "Material Description must contain at least 3 characters."
        if len(text) > 50:
            return "Maximum 50 characters."
        if not any(ch.isalnum() for ch in text):
            return "Material Description cannot contain only special characters."
        return None
    if field_id == "companyId":
        return "Maximum 4 characters." if len(text) > 4 else None
    if field_id == "oldMaterialNumber":
        return "Maximum 10 characters." if len(text) > 10 else None
    if field_id == "customerMaterialNumber":
        return "Maximum 16 characters." if len(text) > 16 else None
    if field_id == "materialHierarchy":
        return "Maximum 16 characters." if len(text) > 16 else None
    if field_id == "hsnSacCode":
        if not text.isdigit():
            return "HSN/SAC code must contain digits only."
        if len(text) > 10:
            return "HSN/SAC code must not exceed 10 digits."
        return None
    if field_id == "eanUpc":
        if not text.isdigit():
            return "EAN/UPC must contain digits only."
        return "Maximum 16 characters." if len(text) > 16 else None
    if field_id in {"grossWeight", "netWeight", "volume", "taxPrice", "totalValue"}:
        if not _is_numeric(text):
            return "Must be a valid number."
        if float(text) < 0:
            return "Must not be negative."
        if _decimal_places(text) > 2:
            return "Maximum 2 decimal places."
        if _total_digits(text) > 6:
            return "Maximum 6 digits."
        return None
    if field_id in {"purchasePriceUnit", "financePriceUnit"}:
        if not _is_numeric(text):
            return "Must be a valid number."
        if float(text) <= 0:
            return "Price unit must be greater than zero."
        if _decimal_places(text) > 2:
            return "Maximum 2 decimal places."
        return None
    if field_id in {"plannedDeliveryTime", "inHouseProductionTime", "totalReplenishmentLeadTime"}:
        return _integer_in_range(text, 0, 999)
    if field_id in {"grProcessingTime", "underDeliveryTolerance", "taxPercentIndicator"}:
        return _integer_in_range(text, 0, 99)
    if field_id == "overDeliveryTolerance":
        if not _is_numeric(text) or float(text) < 0 or _decimal_places(text) > 2:
            return "Must be a number between 0 and 999.99."
        return None
    if field_id in {"safetyStock", "totalStock"}:
        if not text.isdigit():
            return "Must be a whole number greater than or equal to zero."
        return None
    if field_id == "materialNumber":
        if len(text) != 10 or text[0] not in "RSFPT" or not text[1:].isdigit():
            return "Must be a type letter followed by 9 digits (10 characters)."
        return None
    return None


def configured_value_error(field: dict[str, Any], value: Any, option_map: dict[str, list[str]]) -> str | None:
    field_id = field["id"]
    text = str(value or "").strip()
    if not text:
        return None
    if text in {"True", "False"}:
        return None
    options = option_map.get(field_id)
    if options and text not in options:
        return "This value is not configured yet. Choose from the list."
    return None


def weight_cross_error(values: dict[str, Any]) -> tuple[str | None, str | None]:
    gross = str(values.get("grossWeight") or "").strip()
    net = str(values.get("netWeight") or "").strip()
    if _is_numeric(gross) and _is_numeric(net) and float(net) > float(gross):
        return "netWeight", "Net weight must not exceed gross weight."
    return None, None


def build_validation_errors(values: dict[str, Any]) -> tuple[dict[str, str], dict[str, int]]:
    schema = get_schema()
    option_map = schema["option_map"]
    fields_by_id = {field["id"]: field for field in schema["fields"]}
    field_errors: dict[str, str] = {}
    tab_counts: dict[str, int] = {}

    def _add(field_id: str, message: str) -> None:
        field = fields_by_id.get(field_id)
        field_errors[field_id] = message
        group = field["group"] if field else "Purchase"
        tab_counts[group] = tab_counts.get(group, 0) + 1

    for field in get_missing_required_fields(values):
        _add(field["id"], "This field is required.")

    for field_id, value in values.items():
        field = fields_by_id.get(field_id)
        if not field:
            continue
        if infer_control(field) == "readonly" and field["id"] not in {"materialNumber"}:
            continue
        message = format_error_for(field, value)
        if message:
            _add(field_id, message)
            continue
        message = configured_value_error(field, value, option_map)
        if message:
            _add(field_id, message)

    weight_field, weight_message = weight_cross_error(values)
    if weight_field:
        _add(weight_field, weight_message)

    return field_errors, tab_counts


def persist_current_draft(request: HttpRequest, status: str = "draft") -> tuple[MaterialDraft | None, bool, list[str]]:
    values = get_values(request)
    missing_required = validate_required_fields(values) if status == "pending" else []
    if status == "pending" and missing_required:
        return None, False, missing_required

    draft_id = get_current_draft_id(request)
    draft = MaterialDraft.objects.filter(id=draft_id).first() if draft_id else None

    material_number = str(values.get("materialNumber", "")).strip()
    if not material_number:
        material_number = generate_unique_material_number(values, exclude_id=draft.id if draft else None)
        values["materialNumber"] = material_number

    if draft is None:
        draft = MaterialDraft()

    draft.material_number = material_number
    draft.material_description = str(values.get("materialDescription", "")).strip()
    draft.material_type = str(values.get("materialType", "")).strip()
    draft.status = status
    draft.payload = values
    draft.save()

    request.session[SESSION_KEY] = values
    set_current_draft(request, draft)
    return draft, draft_id is None, []


def load_draft_into_session(request: HttpRequest, draft_id: int) -> MaterialDraft | None:
    draft = MaterialDraft.objects.filter(id=draft_id).first()
    if not draft:
        return None
    request.session[SESSION_KEY] = draft.payload
    set_current_draft(request, draft)
    return draft


def format_relative_time(value) -> str:
    delta = timezone.now() - value
    if delta < timedelta(minutes=1):
        return "Just now"
    if delta < timedelta(hours=1):
        minutes = max(1, int(delta.total_seconds() // 60))
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    if delta < timedelta(days=1):
        hours = max(1, int(delta.total_seconds() // 3600))
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    days = delta.days
    return f"{days} day{'s' if days != 1 else ''} ago"


def get_recent_drafts(limit: int = 6) -> list[dict[str, Any]]:
    drafts = []
    try:
        for draft in MaterialDraft.objects.all()[:limit]:
            drafts.append(
                {
                    "id": draft.id,
                    "material_number": draft.material_number,
                    "material_description": draft.material_description or "Untitled material",
                    "material_type": draft.material_type or "N/A",
                    "status": draft.status,
                    "updated_label": format_relative_time(draft.updated_at),
                }
            )
    except OperationalError:
        return []
    return drafts


def get_status_summary() -> list[dict[str, Any]]:
    statuses = [
        ("draft", "Drafts", "bg-slate-100 text-slate-700"),
        ("pending", "Pending Approval", "bg-amber-50 text-amber-900"),
        ("approved", "Approved", "bg-emerald-50 text-emerald-800"),
        ("changes", "Changes Requested", "bg-rose-50 text-rose-700"),
    ]
    try:
        counts = {
            row["status"]: row["count"]
            for row in MaterialDraft.objects.values("status").order_by().annotate(count=models.Count("id"))
        }
    except OperationalError:
        counts = {}
    return [
        {
            "status": status,
            "label": label,
            "count": counts.get(status, 0),
            "class_name": class_name,
        }
        for status, label, class_name in statuses
    ]


def is_required(field_id: str) -> bool:
    return field_id in set(get_schema()["assumed_required_field_ids"])


def build_ai_insight(values: dict[str, Any]) -> dict[str, Any]:
    description = str(values.get("materialDescription", "")).lower()
    duplicates = [
        item
        for item in get_schema()["duplicate_candidates"]
        if description and item["description"].lower().find(description.split(" ")[0]) >= 0
    ]
    gross = float(values.get("grossWeight") or 0)
    net = float(values.get("netWeight") or 0)
    validation_message = (
        "Gross Weight should always be greater than Net Weight."
        if gross > 0 and net > gross
        else "Numeric precision and configuration-backed fields are aligned for the current step."
    )
    return {
        "recommendations": [],
        "duplicates": duplicates,
        "validation_message": validation_message,
        "validation_status": "Warning" if "should always" in validation_message else "Healthy",
    }


def build_review_issues(values: dict[str, Any]) -> list[dict[str, Any]]:
    issues = []
    for field in get_schema()["fields"]:
        if is_required(field["id"]) and not str(values.get(field["id"], "")).strip():
            issues.append(
                {
                    "field": field,
                    "reason": f'{field["label"]} is assumed mandatory because the workbook does not define required flags explicitly.',
                }
            )
    return issues


def build_section_stats(values: dict[str, Any]) -> list[dict[str, Any]]:
    schema = get_schema()
    stats = []
    for section in schema["sections"]:
        section_fields = [field for field in schema["fields"] if field["group"] == section["id"]]
        completed = sum(
            1
            for field in section_fields
            if (isinstance(values.get(field["id"]), bool) and values.get(field["id"]))
            or str(values.get(field["id"], "")).strip()
        )
        required_fields = [field for field in section_fields if is_required(field["id"])]
        required_complete = sum(1 for field in required_fields if str(values.get(field["id"], "")).strip())
        stats.append(
            {
                "id": section["id"],
                "field_count": len(section_fields),
                "completion": round((completed / len(section_fields)) * 100) if section_fields else 0,
                "valid": not required_fields or required_complete == len(required_fields),
            }
        )
    return stats


def build_page_context(request: HttpRequest, active_step: int = 0) -> dict[str, Any]:
    schema = get_schema()
    values = get_values(request)
    sections = schema["sections"]
    active_step = max(0, min(active_step, len(sections)))
    current_section = sections[active_step] if active_step < len(sections) else None
    current_fields = []
    if current_section:
        for field in schema["fields"]:
            if field["group"] != current_section["id"]:
                continue
            current_fields.append(
                {
                    **field,
                    "control": infer_control(field),
                    "options": get_options(field, schema["option_map"]),
                    "required": is_required(field["id"]),
                }
            )
    section_stats = build_section_stats(values)
    completed_fields = sum(
        1
        for field in schema["fields"]
        if (isinstance(values.get(field["id"]), bool) and values.get(field["id"])) or str(values.get(field["id"], "")).strip()
    )
    total_completion = round((completed_fields / len(schema["fields"])) * 100) if schema["fields"] else 0
    review_issues = build_review_issues(values)
    field_errors, tab_counts = build_validation_errors(values) if get_show_validation_errors(request) else ({}, {})
    return {
        "sections": sections,
        "step_labels": [section["id"] for section in sections] + ["Review & Submit"],
        "section_stats": section_stats,
        "active_step": active_step,
        "current_section": current_section,
        "current_fields": current_fields,
        "values": values,
        "current_draft_id": get_current_draft_id(request),
        "total_completion": total_completion,
        "review_issues": review_issues,
        "assumptions": schema["assumptions"],
        "ai_insight": build_ai_insight(values),
        "recent_drafts": get_recent_drafts(),
        "status_summary": get_status_summary(),
        "validation_errors": field_errors,
        "missing_tab_counts": tab_counts,
    }


REQUIRED_FIELDS = [
    "material_description",
    "material_type",
    "base_uom",
    "plant",
]


def validate_material_for_submission(values):
    errors = {}

    for field in REQUIRED_FIELDS:
        value = values.get(field, "")

        if not str(value).strip():
            errors[field] = "This field is required."

    return errors