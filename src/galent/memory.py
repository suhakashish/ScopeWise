
"""Conversation memory: structured slots plus recent turns."""

import re
from . import config


class Conversation:
    def __init__(self, conv_id):
        self.id = conv_id
        self.turns = []
        self.slots = {}
        self.category = None
        self.cfg = config.load("slots")

    def update_slots(self, msg):
        low = msg.lower()

        # Extract structured information such as grade and city tier.
        for name, spec in self.cfg["slots"].items():
            for pat in spec["patterns"]:
                match = re.search(pat, low)
                if match:
                    self.slots[name] = match.group(1)

        # Detect the category of the employee's question.
        for cat, spec in self.cfg["categories"].items():
            if any(k in low for k in spec["keywords"]):
                self.category = cat
                break

    def required(self):
        if not self.category:
            return []
        return self.cfg["categories"][self.category]["requires"]

    def missing(self):
        return [
            slot for slot in self.required()
            if slot not in self.slots
        ]

    def clarify_text(self):
        return " ".join(
            self.cfg["slots"][slot]["ask"]
            for slot in self.missing()
        )

    def signature(self):
        """Cache key: category and all answer-changing slot values."""
        return (self.category,) + tuple(
            self.slots.get(slot) for slot in self.required()
        )

    def known_facts(self):
        return ", ".join(
            f"{key}={value}"
            for key, value in self.slots.items()
        )

    def add(self, role, content):
        self.turns.append({
            "role": role,
            "content": content
        })

    def history(self, compress, last_pairs=2):
        if compress:
            return list(self.turns[-2 * last_pairs:])
        return list(self.turns)

"""Conversation memory: structured slots plus recent turns."""

import re
from . import config


class Conversation:
    def __init__(self, conv_id):
        self.id = conv_id
        self.turns = []
        self.slots = {}
        self.category = None
        self.cfg = config.load("slots")

    def update_slots(self, msg):
        low = msg.lower()

        # Extract structured information such as grade and city tier.
        for name, spec in self.cfg["slots"].items():
            for pat in spec["patterns"]:
                match = re.search(pat, low)
                if match:
                    self.slots[name] = match.group(1)

        # Detect the category of the employee's question.
        for cat, spec in self.cfg["categories"].items():
            if any(k in low for k in spec["keywords"]):
                self.category = cat
                break

    def required(self):
        if not self.category:
            return []
        return self.cfg["categories"][self.category]["requires"]

    def missing(self):
        return [
            slot for slot in self.required()
            if slot not in self.slots
        ]

    def clarify_text(self):
        return " ".join(
            self.cfg["slots"][slot]["ask"]
            for slot in self.missing()
        )

    def signature(self):
        """Cache key: category and all answer-changing slot values."""
        return (self.category,) + tuple(
            self.slots.get(slot) for slot in self.required()
        )

    def known_facts(self):
        return ", ".join(
            f"{key}={value}"
            for key, value in self.slots.items()
        )

    def add(self, role, content):
        self.turns.append({
            "role": role,
            "content": content
        })

    def history(self, compress, last_pairs=2):
        if compress:
            return list(self.turns[-2 * last_pairs:])
        return list(self.turns)
