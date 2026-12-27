import logging
import math
import re

from rapidfuzz import fuzz

from src.planner.reminder.parsing import parse_reminder


logger = logging.getLogger(__name__)

COMMAND_MATCH_THRESHOLD = 75
COMMAND_MATCH_MARGIN = 5

# Match reminder word forms so inflection does not prevent intent detection
REMINDER_INTENT_RE = re.compile(
    r"(?<!\w)напомн\w*",
    re.IGNORECASE,
)


class CommandMatcher:
    def __init__(
        self,
        commands,
        match_threshold=COMMAND_MATCH_THRESHOLD,
        match_margin=COMMAND_MATCH_MARGIN,
    ):
        if not isinstance(commands, list):
            raise TypeError("Commands must be provided as a list.")

        if (
            isinstance(match_threshold, bool)
            or not isinstance(match_threshold, (int, float))
            or not math.isfinite(match_threshold)
        ):
            raise TypeError("Match threshold must be a finite number.")

        if (
            isinstance(match_margin, bool)
            or not isinstance(match_margin, (int, float))
            or not math.isfinite(match_margin)
        ):
            raise TypeError("Match margin must be a finite number.")

        if not 0 <= match_threshold <= 100:
            raise ValueError("Match threshold must be between 0 and 100.")

        if not 0 <= match_margin <= 100:
            raise ValueError("Match margin must be between 0 and 100.")

        self.commands = commands
        self.match_threshold = match_threshold
        self.match_margin = match_margin

        # Normalize triggers once to avoid repeating preprocessing for every query
        self._normalized_commands = self._prepare_commands(commands)

    @staticmethod
    def _normalize_text(text):
        if not isinstance(text, str):
            return ""

        # Normalize text so punctuation and formatting differences do not affect matching
        text = text.casefold().strip()
        text = re.sub(r"[^\w\s]", " ", text)

        return re.sub(r"\s+", " ", text).strip()

    def _prepare_commands(self, commands):
        normalized_commands = []

        for command in commands:
            if not isinstance(command, dict):
                logger.warning("Skipping invalid command configuration.")
                continue

            triggers = command.get("triggers")

            if not isinstance(triggers, list):
                logger.warning("Skipping command with invalid triggers.")
                continue

            normalized_triggers = [
                self._normalize_text(trigger)
                for trigger in triggers
                if isinstance(trigger, str) and trigger.strip()
            ]

            normalized_triggers = [
                trigger
                for trigger in normalized_triggers
                if trigger
            ]

            if normalized_triggers:
                normalized_commands.append(
                    (command, normalized_triggers)
                )

        return normalized_commands

    def find_best_command(self, query):
        normalized_query = self._normalize_text(query)

        if not normalized_query:
            return None, 0

        command_scores = []

        for command, triggers in self._normalized_commands:
            # Use one maximum score per command to avoid duplicate-trigger bias
            best_score = max(
                fuzz.ratio(normalized_query, trigger)
                for trigger in triggers
            )

            command_scores.append((command, best_score))

        if not command_scores:
            return None, 0

        command_scores.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        best_match, best_score = command_scores[0]

        if best_score < self.match_threshold:
            return None, best_score

        if (
            len(command_scores) > 1
            and command_scores[1][1] >= self.match_threshold
        ):
            second_score = command_scores[1][1]

            # Reject close scores because the intended command is ambiguous
            if best_score - second_score < self.match_margin:
                logger.info(
                    "Ambiguous command match: %.2f and %.2f",
                    best_score,
                    second_score,
                )
                return None, best_score

        return best_match, best_score

    def parse_full_reminder(self, query):
        if not isinstance(query, str) or not query.strip():
            return None

        return parse_reminder(query.strip())

    def is_reminder_intent(self, query):
        if not isinstance(query, str):
            return False

        return bool(REMINDER_INTENT_RE.search(query))
