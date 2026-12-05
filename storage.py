import json
import os


class Storage:
    def __init__(self, filename="data.db"):
        self.filename = filename

        # Create the database file if it does not exist
        with open(self.filename, "a", encoding="utf-8"):
            pass

        self.recover()

    def recover(self):
        # Remove an incomplete record left by an interrupted write
        with open(self.filename, "rb+") as file:
            valid_end = 0

            while True:
                line = file.readline()

                if not line:
                    break

                if not line.endswith(b"\n"):
                    file.truncate(valid_end)
                    file.flush()
                    os.fsync(file.fileno())
                    break

                json.loads(line)
                valid_end = file.tell()

    def append(self, commands):
        # Append records without overwriting previous data
        with open(self.filename, "a", encoding="utf-8") as file:
            file.write(json.dumps(commands) + "\n")
            file.flush()
            os.fsync(file.fileno())

    def load(self):
        records = []

        # Read saved commands for database recovery
        with open(self.filename, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    records.append(json.loads(line))

        return records
