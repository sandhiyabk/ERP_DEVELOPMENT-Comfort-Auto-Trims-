from django.db import transaction, IntegrityError
from .models import Material


PREFIX_MAP = {
    'RM': 'RM',  # Raw Material
    'FG': 'FG',  # Finished Good
    'SF': 'SF',  # Semi-Finished
    'PK': 'PK',  # Packaging
    'TG': 'TG',  # Trading
}


def _max_suffix_for_prefix(prefix: str) -> int:
    """Scan existing material_numbers with the given prefix and return max numeric suffix.

    Fallback helper when the latest record's suffix cannot be parsed.
    """
    max_suffix = 0
    qs = Material.objects.filter(material_number__startswith=f"{prefix}-")
    for m in qs.values_list('material_number', flat=True):
        try:
            suffix = int(m.split('-', 1)[1])
            if suffix > max_suffix:
                max_suffix = suffix
        except Exception:
            continue
    return max_suffix


def generate_material_number(material_type: str, start: int = 10001, retries: int = 5) -> str:
    """Generate a unique material number for given material_type.

    Logic:
    - Map `material_type` to a short prefix (RM/FG/SF/PK/TG).
    - Find the highest numeric suffix used so far for that prefix and increment it.
    - Use a small retry loop and transaction to reduce race conditions.

    Note: SQLite has limited row-level locking; to be robust we check existence
    and retry if a uniqueness collision occurs.
    """
    if not material_type or material_type not in PREFIX_MAP:
        material_type = 'RM'
    prefix = PREFIX_MAP.get(material_type)

    for attempt in range(retries):
        try:
            with transaction.atomic():
                last = (
                    Material.objects
                    .filter(material_number__startswith=f"{prefix}-")
                    .order_by('-id')
                    .first()
                )

                if last:
                    try:
                        suffix = int(last.material_number.split('-', 1)[1])
                    except Exception:
                        suffix = _max_suffix_for_prefix(prefix)
                    next_num = suffix + 1
                else:
                    next_num = start

                candidate = f"{prefix}-{next_num:05d}"

                # Double-check uniqueness before returning
                if not Material.objects.filter(material_number=candidate).exists():
                    return candidate

        except IntegrityError:
            # Unique constraint collision, retry
            continue

    raise IntegrityError('Unable to generate a unique material number after retries')
