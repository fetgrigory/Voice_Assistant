import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from dateparser import parse as dp_parse
from dateparser.search import search_dates

from src.db.crud import add_event, get_all_events

logger = logging.getLogger(__name__)

MSG_EMPTY_TEXT = "Текст напоминания пуст."
MSG_CREATED = 'Напоминание "{description}" создано {created_at}.'
MSG_SCHEDULED = "Хорошо, напомню {when}: {description}."
MSG_CREATE_FAILED = "Не удалось создать напоминание. Попробуйте ещё раз."
MSG_LIST_HEADER = "Вот твои напоминания:"
MSG_LIST_EMPTY = "У тебя пока нет напоминаний."
MSG_LIST_FAILED = "Не удалось получить список напоминаний. Попробуйте ещё раз."

DEFAULT_DESCRIPTION = "напоминание"
DEFAULT_REMINDER_MINUTES = 0
CREATED_AT_FORMAT = "%d.%m.%Y %H:%M:%S"
SHORT_DATE_FORMAT = "%d.%m"

DATEPARSER_LANGUAGES = ["ru"]
DATEPARSER_SETTINGS = {
    "PREFER_DATES_FROM": "future",
    "RETURN_AS_TIMEZONE_AWARE": False,
}

TRIGGER_RE = re.compile(
    r"^\s*(?:пожалуйста[,\s]+)?"
    r"(?:напомн(?:и(?:ть)?|им)(?:\s+мне)?|поставь\s+напоминание)\b[\s,:]*"
)
DESCRIPTION_PREFIX_RE = re.compile(r"^(?:о том,? что|что|чтобы|мне)\s+")
STRIP_CHARS = " ,.:;-"

UNITS = {
    "ноль": 0, "один": 1, "одну": 1, "два": 2, "две": 2, "три": 3,
    "четыре": 4, "пять": 5, "шесть": 6, "семь": 7, "восемь": 8,
    "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
    "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15,
    "шестнадцать": 16, "семнадцать": 17, "восемнадцать": 18,
    "девятнадцать": 19,
}
TENS = {"двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50}
SINGLE_DIGITS = [word for word, value in UNITS.items() if 1 <= value <= 9]

UNITS_ALT = "|".join(sorted(UNITS, key=len, reverse=True))
TENS_ALT = "|".join(sorted(TENS, key=len, reverse=True))
SINGLE_ALT = "|".join(sorted(SINGLE_DIGITS, key=len, reverse=True))
NUMBER_PATTERN = rf"(?:\d{{1,2}}|(?:{TENS_ALT})(?:\s+(?:{SINGLE_ALT}))?|(?:{UNITS_ALT}))"

TIME_RE = re.compile(
    rf"(?<!\w)(?P<prep>(?:в|к)\s+)?(?P<h>{NUMBER_PATTERN})(?![а-я\d])"
    rf"(?:(?::(?P<md>\d{{2}}))|\s+(?P<m>{NUMBER_PATTERN})(?![а-я\d]))?"
    rf"(?P<hour_word>\s+час(?:а|ов)?(?![а-я]))?"
    rf"(?:\s+(?P<period>утра|дня|вечера|ночи))?"
)
DAY_RE = re.compile(r"(?<!\w)(сегодня|послезавтра|завтра)(?![а-я])")
DAY_OFFSETS = {"сегодня": 0, "завтра": 1, "послезавтра": 2}


@dataclass
class ParsedReminder:
    when: datetime
    text: str


# Converts digits or Russian number words like "двадцать пять" to int
def words_to_int(text: str) -> int:
    total = 0
    for token in text.split():
        total += int(token) if token.isdigit() else {**UNITS, **TENS}[token]
    return total


# Returns possible 24-hour variants of an hour for the given day period
def apply_period(hour: int, period: str | None) -> list[int]:
    if period == "утра":
        return [0 if hour == 12 else hour]
    if period == "дня":
        return [hour + 12] if hour < 12 else [hour]
    if period == "вечера":
        return [hour + 12] if hour < 12 else [hour]
    if period == "ночи":
        if hour == 12:
            return [0]
        return [hour + 12] if 10 <= hour < 12 else [hour]
    # No period given, so "в восемь" can mean both 08:00 and 20:00
    if 1 <= hour < 12:
        return [hour, hour + 12]
    return [hour]


# Parses spoken time like "восемь вечера" or "завтра в девять тридцать"
def find_spoken_datetime(
    text: str, now: datetime
) -> tuple[list[tuple[int, int]], datetime] | None:
    for match in TIME_RE.finditer(text):
        period = match.group("period")
        has_marker = (
            period or match.group("prep") or match.group("md") or match.group("hour_word")
        )
        # A bare number without a marker is not a time, e.g. "купить 3 яблока"
        if not has_marker:
            continue

        hour = words_to_int(match.group("h"))
        if match.group("md"):
            minute = int(match.group("md"))
        elif match.group("m"):
            minute = words_to_int(match.group("m"))
        else:
            minute = 0
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            continue

        spans = [match.span()]
        day_match = DAY_RE.search(text)
        day_offset = DAY_OFFSETS[day_match.group(1)] if day_match else None
        if day_match:
            spans.append(day_match.span())

        base_date = (now + timedelta(days=day_offset or 0)).date()
        candidates = []
        for candidate_hour in apply_period(hour, period):
            if candidate_hour > 23:
                continue
            candidate = datetime.combine(base_date, datetime.min.time()).replace(
                hour=candidate_hour, minute=minute
            )
            if day_offset is None and candidate <= now:
                candidate += timedelta(days=1)
            candidates.append(candidate)
        if not candidates:
            continue

        future = [c for c in candidates if c > now]
        return spans, min(future or candidates)
    return None


# Finds the date/time fragment in the text and returns (start, end, datetime)
def find_datetime(text: str, now: datetime) -> tuple[int, int, datetime] | None:
    settings = {**DATEPARSER_SETTINGS, "RELATIVE_BASE": now}
    found = search_dates(text, languages=DATEPARSER_LANGUAGES, settings=settings)
    if not found:
        return None

    first_fragment, first_when = found[0]
    start = text.find(first_fragment)
    if start == -1:
        return None
    end = start + len(first_fragment)

    # Merge neighbouring fragments separated only by whitespace
    for fragment, _ in found[1:]:
        next_start = text.find(fragment, end)
        if next_start == -1 or text[end:next_start].strip():
            break
        end = next_start + len(fragment)

    merged = dp_parse(
        text[start:end], languages=DATEPARSER_LANGUAGES, settings=settings
    )
    when = merged or first_when
    return (start, end, when) if when > now else None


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


# Parses a voice command like "напомни через час позвонить маме"
def parse_reminder(text: str, now: datetime | None = None) -> ParsedReminder | None:
    now = now or datetime.now()
    lowered = text.lower().replace("ё", "е")

    trigger = TRIGGER_RE.match(lowered)
    if not trigger:
        return None

    rest = lowered[trigger.end():]

    spoken = find_spoken_datetime(rest, now)
    if spoken is not None:
        spans, when = spoken
    else:
        match = find_datetime(rest, now)
        if match is None:
            return None
        start, end, when = match
        spans = [(start, end)]

    # Cut the time fragments from the end so earlier offsets stay valid
    for start, end in sorted(spans, reverse=True):
        rest = rest[:start] + " " + rest[end:]
    description = re.sub(r"\s+", " ", rest).strip(STRIP_CHARS)
    description = DESCRIPTION_PREFIX_RE.sub("", description)

    return ParsedReminder(when=when, text=description or DEFAULT_DESCRIPTION)


class ReminderManager:
    # Creates a new note and saves it to the database
    def create_reminder(self, description: str, when: datetime | None = None) -> dict:
        description = (description or "").strip()
        if not description:
            return {"success": False, "message": MSG_EMPTY_TEXT}

        try:
            now = datetime.now()
            created_at = now.strftime(CREATED_AT_FORMAT)
            target = when or now

            # An explicit time means no early warning, so remind exactly at that time
            saved = add_event(
                description=description,
                event_at=target,
                reminder_minutes=0 if when else DEFAULT_REMINDER_MINUTES,
            )
            if not saved:
                return {"success": False, "message": MSG_CREATE_FAILED}

            logger.info("Напоминание создано: '%s' (%s)", description, created_at)

            if when:
                message = MSG_SCHEDULED.format(
                    when=format_when(when, now), description=description
                )
            else:
                message = MSG_CREATED.format(description=description, created_at=created_at)

            return {
                "success": True,
                "description": description,
                "created_at": created_at,
                "message": message,
            }

        except Exception as e:
            logger.error("Ошибка при создании напоминания: %s", e, exc_info=True)
            return {"success": False, "message": MSG_CREATE_FAILED}

    # Gets all reminders from the database
    def get_all_reminders(self) -> dict:
        try:
            events = get_all_events()
            if events is None:
                raise ValueError("get_all_events() вернул None")

            logger.info("Успешно получено %d напоминаний.", len(events))

            lines = [f"{i}. {event['description']}" for i, event in enumerate(events, start=1)]
            message = "\n".join([MSG_LIST_HEADER, *lines]) if lines else MSG_LIST_EMPTY

            return {
                "success": True,
                "data": events,
                "count": len(events),
                "message": message,
            }

        except Exception as e:
            logger.error("Ошибка при получении напоминаний: %s", e, exc_info=True)
            return {"success": False, "message": MSG_LIST_FAILED}