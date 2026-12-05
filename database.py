from index import Index
from storage import Storage


class Database:
    def __init__(self, filename="data.db"):
        self.index = Index()
        self.storage = Storage(filename)
        self.replay()

    def replay(self):
        # Restore saved data when the database starts
        for record in self.storage.load():
            for command in record:
                if command[0] == "SET":
                    self.index.set(command[1], command[2])

    def set(self, key, value):
        # Save the command to disk and update the index
        self.storage.append([["SET", key, value]])
        self.index.set(key, value)
        return "OK"

    def get(self, key):
        value = self.index.get(key)

        if value is None:
            return "NULL"

        return value
