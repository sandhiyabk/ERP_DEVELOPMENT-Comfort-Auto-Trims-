import json

from django.db.utils import OperationalError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import MaterialDraft
from .services import (
    apply_field_update,
    build_page_context,
    build_validation_errors,
    duplicate_sample_values,
    format_relative_time,
    generate_unique_material_number,
    get_values,
    load_draft_into_session,
    persist_current_draft,
    reset_values,
    set_show_validation_errors,
    weight_cross_error,
)


@ensure_csrf_cookie
def dashboard(request: HttpRequest) -> HttpResponse:
    active_step = int(request.GET.get("step", "0"))
    context = build_page_context(request, active_step=active_step)
    return render(request, "materials/index.html", context)


def step_partial(request: HttpRequest, step: int) -> HttpResponse:
    context = build_page_context(request, active_step=step)
    template_name = "materials/partials/_wizard_shell.html" if request.headers.get("HX-Request") else "materials/index.html"
    return render(request, template_name, context)


def update_field(request: HttpRequest) -> HttpResponse:
    field_id = request.POST.get("field_id", "")
    raw_value = request.POST.get("value", "")
    active_step = int(request.POST.get("active_step", "0"))
    apply_field_update(request, field_id, raw_value)
    context = build_page_context(request, active_step=active_step)
    return render(request, "materials/partials/_wizard_shell.html", context)


def reset_draft(request: HttpRequest) -> HttpResponse:
    active_step = int(request.POST.get("active_step", "0"))
    reset_values(request)
    set_show_validation_errors(request, False)
    context = build_page_context(request, active_step=active_step)
    return render(request, "materials/partials/_wizard_shell.html", context)


def duplicate_draft(request: HttpRequest) -> HttpResponse:
    active_step = int(request.POST.get("active_step", "0"))
    duplicate_sample_values(request)
    set_show_validation_errors(request, False)
    context = build_page_context(request, active_step=active_step)
    return render(request, "materials/partials/_wizard_shell.html", context)


def save_draft(request: HttpRequest) -> HttpResponse:
    active_step = int(request.POST.get("active_step", "0"))
    _, weight_message = weight_cross_error(get_values(request))
    if weight_message:
        context = build_page_context(request, active_step=active_step)
        context["flash_error"] = weight_message
        return render(request, "materials/partials/_wizard_shell.html", context)
    persist_current_draft(request, status="draft")
    context = build_page_context(request, active_step=active_step)
    context["flash_message"] = "Draft saved to Supabase PostgreSQL."
    return render(request, "materials/partials/_wizard_shell.html", context)


def submit_draft(request: HttpRequest) -> HttpResponse:
    active_step = int(request.POST.get("active_step", "0"))
    values = get_values(request)
    if not str(values.get("materialNumber") or "").strip():
        values["materialNumber"] = generate_unique_material_number(values)
    field_errors, _ = build_validation_errors(values)
    if field_errors:
        set_show_validation_errors(request, True)
        context = build_page_context(request, active_step=active_step)
        context["flash_error"] = "Cannot submit yet. Review the highlighted fields."
        return render(request, "materials/partials/_wizard_shell.html", context)
    draft, _, _ = persist_current_draft(request, status="pending")
    set_show_validation_errors(request, False)
    context = build_page_context(request, active_step=active_step)
    context["flash_message"] = f"{draft.material_number} submitted for approval."
    return render(request, "materials/partials/_wizard_shell.html", context)

def load_draft(request: HttpRequest, draft_id: int) -> HttpResponse:
    active_step = int(request.GET.get("step", "0"))
    draft = load_draft_into_session(request, draft_id)
    set_show_validation_errors(request, False)
    context = build_page_context(request, active_step=active_step)
    context["flash_message"] = f"Loaded {draft.material_number}." if draft else "Draft not found."
    return render(request, "materials/partials/_wizard_shell.html", context)


# ---------------------------------------------------------------------------
# JSON API used by the dashboard UI (templates/materials/index.html).
# All reads/writes go through the Django ORM into the configured PostgreSQL DB.
# ---------------------------------------------------------------------------

def _is_empty(value) -> bool:
    if isinstance(value, bool):
        return not value
    return not str(value or "").strip()


def _pick_payload(payload: dict, *keys: str) -> str:
    for key in keys:
        value = payload.get(key)
        if not _is_empty(value):
            return str(value)
    return ""


def _record_summary(payload: dict) -> dict:
    return {
        "materialDesc": _pick_payload(payload, "materialDesc", "materialDescription") or "Untitled material",
        "materialType": _pick_payload(payload, "materialType"),
        "baseUnit": _pick_payload(payload, "baseUnit", "baseUnitOfMeasure") or "PCE",
        "plant": _pick_payload(payload, "plant") or "1100",
        "submittedBy": _pick_payload(payload, "submittedBy") or "Sreekanth K",
    }


def serialize_material(draft: MaterialDraft) -> dict:
    payload = draft.payload or {}
    summary = _record_summary(payload)
    return {
        "id": draft.id,
        "materialNumber": draft.material_number,
        "materialDesc": summary["materialDesc"],
        "materialType": summary["materialType"],
        "baseUnit": summary["baseUnit"],
        "plant": summary["plant"],
        "status": draft.status,
        "updated": format_relative_time(draft.updated_at),
        "dateISO": draft.updated_at.date().isoformat(),
        "submittedBy": summary["submittedBy"],
        "allFields": payload,
    }


def _read_json_body(request: HttpRequest) -> dict:
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = dict(request.POST.items())
    return data if isinstance(data, dict) else {}


def _resolve_draft(data: dict) -> tuple[MaterialDraft, str]:
    draft_id = data.get("id")
    material_number = str(data.get("materialNumber", "")).strip()
    payload = _extract_payload(data)
    draft = MaterialDraft.objects.filter(id=draft_id).first() if draft_id else None
    if draft is None and material_number:
        draft = MaterialDraft.objects.filter(material_number=material_number).first()
    if draft is None:
        if not material_number:
            material_number = str(payload.get("materialNumber") or "").strip() or generate_unique_material_number(payload or {})
        payload["materialNumber"] = material_number
        draft = MaterialDraft(material_number=material_number)
    return draft, material_number


def _apply_and_save(draft: MaterialDraft, payload: dict, status: str) -> MaterialDraft:
    summary = _record_summary(payload)
    draft.material_description = summary["materialDesc"]
    draft.material_type = summary["materialType"]
    draft.status = status
    draft.payload = payload
    draft.save()
    return draft


def _extract_payload(data: dict) -> dict:
    payload = data.get("payload") or data.get("fields") or {}
    if not isinstance(payload, dict):
        payload = {}
    return payload


def _ensure_material_number(payload: dict, data: dict) -> dict:
    if str(payload.get("materialNumber") or "").strip():
        return payload
    material_number = str(data.get("materialNumber") or "").strip()
    if not material_number:
        draft_id = data.get("id")
        draft = MaterialDraft.objects.filter(id=draft_id).first() if draft_id else None
        if draft:
            material_number = draft.material_number
        else:
            material_number = generate_unique_material_number(payload or {})
    payload["materialNumber"] = material_number
    return payload


def material_list(request: HttpRequest) -> JsonResponse:
    try:
        drafts = MaterialDraft.objects.all()
    except OperationalError:
        return JsonResponse({"materials": []})
    return JsonResponse({"materials": [serialize_material(draft) for draft in drafts]})


def material_save(request: HttpRequest) -> JsonResponse:
    data = _read_json_body(request)
    payload = _extract_payload(data)
    weight_field, weight_message = weight_cross_error(payload)
    if weight_field:
        return JsonResponse({"ok": False, "errors": {weight_field: weight_message}}, status=400)
    try:
        draft, _ = _resolve_draft(data)
        draft = _apply_and_save(draft, payload, "draft")
    except OperationalError:
        return JsonResponse({"ok": False, "error": "Database unavailable. Please try again."}, status=503)
    return JsonResponse({"ok": True, "material": serialize_material(draft)})


def material_submit(request: HttpRequest) -> JsonResponse:
    data = _read_json_body(request)
    payload = _extract_payload(data)
    payload = _ensure_material_number(payload, data)
    field_errors, missing_tab_counts = build_validation_errors(payload)
    if field_errors:
        return JsonResponse(
            {"ok": False, "errors": field_errors, "missing_tab_counts": missing_tab_counts},
            status=400,
        )
    try:
        draft, _ = _resolve_draft(data)
        draft = _apply_and_save(draft, payload, "pending")
    except OperationalError:
        return JsonResponse({"ok": False, "error": "Database unavailable. Please try again."}, status=503)
    return JsonResponse({"ok": True, "material": serialize_material(draft)})


def material_status(request: HttpRequest) -> JsonResponse:
    data = _read_json_body(request)
    status = str(data.get("status", "")).strip()
    if status not in {"draft", "pending", "approved", "changes"}:
        return JsonResponse({"ok": False, "error": "Invalid status."}, status=400)
    items = data.get("materials") or []
    try:
        for item in items:
            draft, _ = _resolve_draft(item)
            draft.status = status
            draft.save()
    except OperationalError:
        return JsonResponse({"ok": False, "error": "Database unavailable. Please try again."}, status=503)
    return JsonResponse({"ok": True})


def material_delete(request: HttpRequest) -> JsonResponse:
    data = _read_json_body(request)
    try:
        draft, _ = _resolve_draft(data)
        if draft.id:
            draft.delete()
    except OperationalError:
        return JsonResponse({"ok": False, "error": "Database unavailable. Please try again."}, status=503)
    return JsonResponse({"ok": True})


def material_import(request: HttpRequest) -> JsonResponse:
    data = _read_json_body(request)
    items = data.get("materials") or []
    created = []
    try:
        for item in items:
            if not isinstance(item, dict):
                continue
            payload = _extract_payload(item)
            draft, _ = _resolve_draft(item)
            created.append(serialize_material(_apply_and_save(draft, payload, "draft")))
    except OperationalError:
        return JsonResponse({"ok": False, "error": "Database unavailable. Please try again."}, status=503)
    return JsonResponse({"ok": True, "materials": created})