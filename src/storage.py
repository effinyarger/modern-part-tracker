"""Device persistence for production records, catalogs, and sync settings."""

import json
import logging
import uuid
from dataclasses import asdict

import flet as ft

from models import Customer, Job, Machine, Operation, Operator, Part, PartEntry, WorkSetup

log = logging.getLogger(f"app.{__name__}")
PREFIX = "parts_shift_log."
SCHEMA_VERSION = 6


class Storage:
    def __init__(self):
        self.prefs = ft.SharedPreferences()

    async def _load_collection(self, key: str) -> list[dict]:
        raw = await self.prefs.get(PREFIX + key)
        return json.loads(raw) if raw else []

    async def load_state(self) -> dict:
        version = await self.prefs.get(PREFIX + "version")
        if version is None:
            await self.prefs.set(PREFIX + "version", SCHEMA_VERSION)
        elif int(version) < SCHEMA_VERSION:
            await self._migrate(int(version))
        operations = await self._load_collection("operations")
        work_setups = await self._load_collection("work_setups")
        return {
            "entries": [PartEntry(**item) for item in await self._load_collection("entries")],
            "machines": [Machine(**item) for item in await self._load_collection("machines")],
            "operators": [Operator(**item) for item in await self._load_collection("operators")],
            "customers": [Customer(name=item["name"], customer_id=item.get("customer_id") or uuid.uuid5(uuid.NAMESPACE_URL, "parts-shift-log/customer/" + item["name"].casefold()).hex) for item in await self._load_collection("customers")],
            "parts": [Part(**item) for item in await self._load_collection("parts")],
            "jobs": [Job(**item) for item in await self._load_collection("jobs")],
            "operations": [Operation(**(item | {"machine_ids": tuple(item.get("machine_ids", []))})) for item in operations],
            "work_setups": [WorkSetup(**({key: value for key, value in item.items() if key not in ("shift_date", "operator_id")} | {"shift_key": item.get("shift_key", item.get("shift_date", ""))})) for item in work_setups],
            "active_work_id": await self.prefs.get(PREFIX + "active_work_id") or "",
            "active_operator_id": await self.prefs.get(PREFIX + "active_operator_id"),
            "sheets_token": await self.prefs.get(PREFIX + "sheets_token") or "",
        }

    async def save_active_operator(self, operator_id: int) -> None:
        await self.prefs.set(PREFIX + "active_operator_id", operator_id)

    async def save_entries(self, entries: list[PartEntry]) -> None:
        await self.prefs.set(PREFIX + "entries", json.dumps([asdict(item) for item in entries]))

    async def save_catalogs(self, machines, operators, customers, parts, jobs, operations) -> None:
        collections = (
            ("machines", machines), ("operators", operators), ("customers", customers),
            ("parts", parts), ("jobs", jobs), ("operations", operations),
        )
        for key, values in collections:
            await self.prefs.set(PREFIX + key, json.dumps([asdict(item) for item in values]))

    async def save_work_setups(self, work_setups, active_work_id: str) -> None:
        await self.prefs.set(PREFIX + "work_setups", json.dumps([asdict(item) for item in work_setups]))
        await self.prefs.set(PREFIX + "active_work_id", active_work_id)

    async def save_sheets_settings(self, token: str) -> None:
        await self.prefs.set(PREFIX + "sheets_token", token)

    async def _migrate(self, from_version: int) -> None:
        # v6 adds a global operator (unselected until explicitly chosen).
        # Customer IDs are backfilled deterministically at load; old setup-level
        # operator IDs are ignored. Historical entries retain their operator IDs.
        log.info("migrating store from v%s to v%s", from_version, SCHEMA_VERSION)
        await self.prefs.set(PREFIX + "version", SCHEMA_VERSION)
