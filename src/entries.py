"""Validation, parsing, and time-bucket rules for production entries."""

from dataclasses import replace
from datetime import date, datetime, time, timedelta
import uuid

from models import EntryDraft, PartEntry

QUALITY_OPTIONS = ("Good", "Bad", "Scrap", "Porosity")
SHIFT_STARTS = (7, 15, 23)


def validate_draft(draft: EntryDraft) -> dict[str, str]:
    errors: dict[str, str] = {}
    for field, label in (
        ("machine", "Machine"),
        ("operator_id", "Operator ID"),
        ("operation_number", "Operation number"),
        ("job_number", "Job number"),
        ("quantity", "Quantity"),
    ):
        value = getattr(draft, field).strip()
        if not value:
            errors[field] = f"Choose or enter {label.lower()}"
        elif not value.isdigit():
            errors[field] = f"{label} must be a whole number"
    if not draft.customer_name.strip():
        errors["customer_name"] = "Choose a customer"
    if not draft.part_name.strip():
        errors["part_name"] = "Choose or enter a part name"
    if draft.quantity.strip().isdigit() and int(draft.quantity) < 1:
        errors["quantity"] = "Quantity must be at least 1"
    for field, label in (
        ("customer_part_number", "Customer part number"),
        ("modern_part_number", "Modern part number"),
    ):
        value = getattr(draft, field).strip()
        if value and not value.isdigit():
            errors[field] = f"{label} must be a whole number"
    if draft.quality not in QUALITY_OPTIONS:
        errors["quality"] = "Choose a quality result"
    return errors


def make_entry(draft: EntryDraft) -> PartEntry:
    errors = validate_draft(draft)
    if errors:
        raise ValueError("Entry draft is invalid")

    def optional_int(value: str) -> int | None:
        return int(value) if value.strip() else None

    return PartEntry(
        id=uuid.uuid4().hex,
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        machine=int(draft.machine),
        operator_id=int(draft.operator_id),
        operation_number=int(draft.operation_number),
        quality=draft.quality,
        quantity=int(draft.quantity),
        customer_name=draft.customer_name.strip(),
        customer_part_number=optional_int(draft.customer_part_number),
        part_revision_number=draft.part_revision_number.strip(),
        part_name=draft.part_name.strip(),
        modern_part_number=optional_int(draft.modern_part_number),
        job_number=int(draft.job_number),
        extra_info=draft.extra_info.strip(),
    )


def entry_datetime(entry: PartEntry) -> datetime:
    value = datetime.fromisoformat(entry.timestamp)
    return value.astimezone().replace(tzinfo=None) if value.tzinfo else value


def shift_start_date(value: datetime) -> date:
    return value.date() - timedelta(days=1) if value.hour < 7 else value.date()


def shift_key(value: datetime) -> str:
    if 7 <= value.hour < 15:
        shift_number = 1
    elif 15 <= value.hour < 23:
        shift_number = 2
    else:
        shift_number = 3
    return f"{shift_start_date(value).isoformat()}-{shift_number}"


def entries_for_shift(entries: list[PartEntry], day: date, index: int) -> list[PartEntry]:
    starts = (time(7), time(15), time(23))
    start = datetime.combine(day, starts[index])
    end_day = day + timedelta(days=1) if index == 2 else day
    end = datetime.combine(end_day, starts[(index + 1) % 3])
    return [entry for entry in entries if start <= entry_datetime(entry) < end]


def copy_draft(draft: EntryDraft, **changes) -> EntryDraft:
    return replace(draft, **changes)
