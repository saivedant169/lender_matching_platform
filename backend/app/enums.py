"""Shared enumerations used across models and schemas."""
import enum


class ApplicationStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class RunStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class BusinessType(str, enum.Enum):
    corporation = "corporation"
    llc = "llc"
    sole_proprietor = "sole_proprietor"
    partnership = "partnership"


class EquipmentCondition(str, enum.Enum):
    new = "new"
    used = "used"
