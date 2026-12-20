"""Saved production records and shop-floor catalogs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PartEntry:
    id: str
    timestamp: str
    machine: int
    operator_id: int
    operation_number: int
    quality: str
    quantity: int
    customer_name: str
    customer_part_number: str | None
    part_revision_number: str
    part_name: str
    modern_part_number: int | None
    job_number: int | None
    extra_info: str
    customer_id: str = ""


@dataclass(frozen=True)
class EntryDraft:
    machine: str = ""
    operator_id: str = ""
    operation_number: str = ""
    quality: str = "Good"
    quantity: str = "1"
    customer_name: str = ""
    customer_part_number: str = ""
    part_revision_number: str = ""
    part_name: str = ""
    modern_part_number: str = ""
    job_number: str = ""
    extra_info: str = ""


@dataclass(frozen=True)
class Machine:
    machine_id: int
    name: str = ""


@dataclass(frozen=True)
class Operator:
    operator_id: int
    name: str = ""


@dataclass(frozen=True)
class Customer:
    name: str
    customer_id: str = ""


@dataclass(frozen=True)
class Part:
    name: str
    customer_part_number: str | None = None
    revision: str = ""
    modern_part_number: int | None = None
    default_quantity: int = 1


@dataclass(frozen=True)
class Job:
    job_number: int
    customer_name: str


@dataclass(frozen=True)
class Operation:
    job_number: int
    operation_number: int
    machine_ids: tuple[int, ...]


@dataclass(frozen=True)
class WorkSetup:
    setup_id: str
    customer_name: str
    job_number: int
    operation_number: int
    machine: int
    part_name: str
    customer_part_number: str | None
    part_revision_number: str
    modern_part_number: int | None
    shift_key: str = ""
