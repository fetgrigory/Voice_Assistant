from enum import Enum


# Error codes returned by ReminderManager
class ReminderError(str, Enum):
    EMPTY_TEXT = "empty_text"
    CREATE_FAILED = "create_failed"
    LIST_FAILED = "list_failed"
