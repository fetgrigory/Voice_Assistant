import logging
import datetime

from sqlalchemy import update

from src.db.database import session_factory
from src.db.models import Event, ApiKey


logger = logging.getLogger(__name__)


# Inserts a new event into the database
def add_event(
    description: str,
    event_at: datetime.datetime,
    reminder_minutes: int = 0,
) -> bool:
    try:
        with session_factory() as session:
            event = Event(
                description=description,
                event_at=event_at,
                remind_before_minutes=reminder_minutes,
                is_sent=False,
            )

            session.add(event)
            session.commit()

        logger.info("Создано напоминание: '%s' на %s", description, event_at.strftime("%d.%m.%Y %H:%M"))
        return True

    except Exception as e:
        logger.error("Ошибка при добавлении события: %s", e)
        return False


# Returns all events from the database, ordered by time
def get_all_events() -> list[dict] | None:
    try:
        with session_factory() as session:
            events = (
                session.query(Event)
                .order_by(Event.event_at)
                .all()
            )

            return [
                {
                    "id": event.id,
                    "description": event.description,
                    "event_at": event.event_at,
                    "remind_before_minutes": event.remind_before_minutes,
                    "is_sent": event.is_sent,
                }
                for event in events
            ]

    except Exception as e:
        logger.error("Ошибка при получении событий: %s", e)
        return None


# Returns events ready for reminder
def check_reminders() -> list[dict] | None:
    try:
        now = datetime.datetime.now()

        with session_factory() as session:
            events = (
                session.query(Event)
                .filter(Event.is_sent.is_(False))
                .order_by(Event.event_at)
                .all()
            )

            return [
                {
                    "id": event.id,
                    "description": event.description,
                    "event_at": event.event_at,
                    "remind_before_minutes": event.remind_before_minutes,
                    "is_sent": event.is_sent,
                }
                for event in events
                if (
                    event.event_at
                    - datetime.timedelta(
                        minutes=event.remind_before_minutes
                    )
                ) <= now
            ]

    except Exception as e:
        logger.error("Ошибка при проверке напоминаний: %s", e)
        return None


# Sets the event status to sent
def set_event_sent(event_id: int) -> bool:
    try:
        with session_factory() as session:
            result = session.execute(
                update(Event)
                .where(
                    Event.id == event_id,
                    Event.is_sent.is_(False)
                )
                .values(is_sent=True)
            )

            session.commit()

            return result.rowcount == 1

    except Exception as e:
        logger.error("Ошибка изменения статуса события %s: %s", event_id, e)
        return False


# Resets the event status for retry
def reset_event_sent(event_id: int) -> bool:
    try:
        with session_factory() as session:
            result = session.execute(
                update(Event)
                .where(Event.id == event_id)
                .values(is_sent=False)
            )

            session.commit()

            return result.rowcount == 1

    except Exception as e:
        logger.error("Ошибка сброса статуса события: %s", e)
        return False


# Deletes an event by ID
def delete_event(event_id: int) -> bool:
    try:
        with session_factory() as session:
            event = session.get(Event, event_id)

            if event is None:
                return False

            session.delete(event)
            session.commit()

            return True

    except Exception as e:
        logger.error("Ошибка удаления события: %s", e)
        return False


# Saves API key to database
def save_api_key(provider: str, api_key: str) -> bool:
    try:
        with session_factory() as session:
            existing = session.query(ApiKey).filter_by(provider=provider).first()

            if existing:
                existing.api_key = api_key
            else:
                new_key = ApiKey(
                    provider=provider,
                    api_key=api_key
                )
                session.add(new_key)
            session.commit()

        logger.info("API-ключ для провайдера '%s' успешно сохранен", provider)
        return True

    except Exception as e:
        logger.error("Ошибка при сохранении API-ключа: %s", e)
        return False


# Gets API key from database
def get_api_key(provider: str) -> str | None:
    try:
        with session_factory() as session:
            key_record = session.query(ApiKey).filter_by(provider=provider).first()
            if key_record and key_record.api_key:
                return str(key_record.api_key)
            return None

    except Exception as e:
        logger.error("Ошибка при получении API-ключа: %s", e)
        return None
