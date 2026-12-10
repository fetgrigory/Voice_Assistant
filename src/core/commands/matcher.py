import re
from rapidfuzz import fuzz
from src.planner.reminder.parsing import parse_reminder

COMMAND_MATCH_THRESHOLD = 75
REMINDER_INTENT_RE = re.compile(r"напомн|напомин")


class CommandMatcher:
    def __init__(self, commands):
        self.commands = commands

    # Finds the command whose trigger is closest to the query
    def find_best_command(self, query):
        best_match, best_score = None, 0
        for cmd in self.commands:
            for trigger in cmd['triggers']:
                score = fuzz.ratio(query, trigger)
                if score > best_score:
                    best_match, best_score = cmd, score
        return best_match, best_score

    def parse_full_reminder(self, query):
        return parse_reminder(query)

    def is_reminder_intent(self, query):
        return bool(REMINDER_INTENT_RE.search(query.lower()))
