
import json
import os


class Storage:
    def __init__(self, filename="data.db"):
        self.filename = filename

        # Create the database file if it does not exist
        with open(self.filename, "a", encoding="utf-8"):
            pass

    def append(self, commands):
        # Append commands without overwriting existing data
        with open(self.filename, "a", encoding="utf-8") as file:
            file.write(json.dumps(commands) + "\n")
            file.flush()
            os.fsync(file.fileno())

    def load(self):
        records = []

        # Read saved commands from the database file
        with open(self.filename, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    records.append(json.loads(line))

        return records
