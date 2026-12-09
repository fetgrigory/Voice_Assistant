import logging
from datetime import datetime

from src.db.crud import add_event, get_all_events
from src.planner.reminder.errors import ReminderError

logger = logging.getLogger(__name__)

DEFAULT_REMINDER_MINUTES = 0


class ReminderManager:
    # Creates a new note and saves it to the database
    def create_reminder(self, description: str, when: datetime | None = None) -> dict:
        description = (description or "").strip()
        if not description:
            return {"success": False, "error": ReminderError.EMPTY_TEXT}

        try:
            now = datetime.now()
            target = when or now

            # An explicit time means no early warning, so remind exactly at that time
            saved = add_event(
                description=description,
                event_at=target,
                reminder_minutes=0 if when else DEFAULT_REMINDER_MINUTES,
            )
            if not saved:
                return {"success": False, "error": ReminderError.CREATE_FAILED}

            logger.info("Напоминание создано: '%s' (%s)", description, now)

            return {
                "success": True,
                "description": description,
                "created_at": now,
                "when": when,
            }

        except Exception as e:
            logger.error("Ошибка при создании напоминания: %s", e, exc_info=True)
            return {"success": False, "error": ReminderError.CREATE_FAILED}

    # Gets all reminders from the database
    def get_all_reminders(self) -> dict:
        try:
            events = get_all_events()
            if events is None:
                raise ValueError("get_all_events() вернул None")

            logger.info("Успешно получено %d напоминаний.", len(events))

            return {
                "success": True,
                "data": events,
                "count": len(events),
            }

        except Exception as e:
            logger.error("Ошибка при получении напоминаний: %s", e, exc_info=True)
            return {"success": False, "error": ReminderError.LIST_FAILED}
