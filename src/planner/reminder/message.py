from datetime import datetime, timedelta

from src.planner.reminder.errors import ReminderError

MSG_EMPTY_TEXT = "Текст напоминания пуст."
MSG_CREATED = 'Напоминание "{description}" создано {created_at}.'
MSG_SCHEDULED = "Хорошо, напомню {when}: {description}."
MSG_CREATE_FAILED = "Не удалось создать напоминание. Попробуйте ещё раз."
MSG_LIST_HEADER = "Вот твои напоминания:"
MSG_LIST_EMPTY = "У тебя пока нет напоминаний."
MSG_LIST_FAILED = "Не удалось получить список напоминаний. Попробуйте ещё раз."

CREATED_AT_FORMAT = "%d.%m.%Y %H:%M:%S"
SHORT_DATE_FORMAT = "%d.%m"

ERROR_MESSAGES = {
    ReminderError.EMPTY_TEXT: MSG_EMPTY_TEXT,
    ReminderError.CREATE_FAILED: MSG_CREATE_FAILED,
    ReminderError.LIST_FAILED: MSG_LIST_FAILED,
}


# Formats the reminder time for the spoken confirmation
def format_when(when: datetime, now: datetime | None = None) -> str:
    now = now or datetime.now()
    today = now.date()
    if when.date() == today:
        prefix = "сегодня"
    elif when.date() == today + timedelta(days=1):
        prefix = "завтра"
    else:
        prefix = when.strftime(SHORT_DATE_FORMAT)
    return f"{prefix} в {when:%H:%M}"


# Builds the user-facing text for the result of create_reminder
def build_create_message(result: dict) -> str:
    if not result["success"]:
        return ERROR_MESSAGES[result["error"]]

    if result["when"]:
        return MSG_SCHEDULED.format(
            when=format_when(result["when"], result["created_at"]),
            description=result["description"],
        )
    return MSG_CREATED.format(
        description=result["description"],
        created_at=result["created_at"].strftime(CREATED_AT_FORMAT),
    )


# Builds the user-facing text for the result of get_all_reminders
def build_list_message(result: dict) -> str:
    if not result["success"]:
        return ERROR_MESSAGES[result["error"]]

    lines = [
        f"{i}. {event['description']}"
        for i, event in enumerate(result["data"], start=1)
    ]
    return "\n".join([MSG_LIST_HEADER, *lines]) if lines else MSG_LIST_EMPTY
