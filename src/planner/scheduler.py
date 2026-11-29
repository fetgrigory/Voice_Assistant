import logging
import threading

from apscheduler.schedulers.background import BackgroundScheduler

from src.db.crud import (
    check_reminders,
    set_event_sent,
    reset_event_sent,
)

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 10
POLLING_JOB_ID = "reminder_polling"


class ReminderScheduler:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.speak_lock = threading.Lock()

    # Checks for due reminders and passes their text to speak
    def check_due_reminders(self, speak):
        events = check_reminders()

        if events is None:
            return

        for event in events:
            event_id = event["id"]
            description = event["description"]

            if not set_event_sent(event_id):
                continue

            try:
                with self.speak_lock:
                    speak(f"Напоминаю. {description}")

                logger.info("Напоминание озвучено: %s", description)

            except Exception as e:
                logger.error("Ошибка озвучивания напоминания (%s): %s", description, e, exc_info=True)
                reset_event_sent(event_id)

    # Starts the background check of the database for due reminders
    def start_reminder_polling(self, speak, interval_seconds=CHECK_INTERVAL_SECONDS):
        if self.scheduler.running:
            return

        self.scheduler.add_job(
            self.check_due_reminders,
            trigger="interval",
            seconds=interval_seconds,
            args=[speak],
            id=POLLING_JOB_ID,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        self.scheduler.start()

        logger.info("Планировщик запущен. Интервал: %d секунд", interval_seconds)

    # Stops the background check of the database
    def stop_reminder_polling(self):
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Планировщик остановлен")