from index import Index
from storage import Storage


class Database:
    def __init__(self, filename="data.db"):
        self.index = Index()
        self.storage = Storage(filename)
        self.replay()

    def replay(self):
        # Restore saved data
        for record in self.storage.load():
            for command in record:
                if command[0] == "SET":
                    self.index.set(command[1], command[2])
                elif command[0] == "DEL":
                    self.index.delete(command[1])

    def set(self, key, value):
        self.storage.append([["SET", key, value]])
        self.index.set(key, value)
        return "OK"

    def get(self, key):
        value = self.index.get(key)

        if value is None:
            return "NULL"

        return value

    def delete(self, key):
        if not self.index.exists(key):
            return 0

        self.storage.append([["DEL", key]])
        self.index.delete(key)
        return 1

    def exists(self, key):
        return int(self.index.exists(key))

    def mset(self, pairs):
        commands = []

        for key, value in pairs:
            commands.append(["SET", key, value])

        self.storage.append(commands)

        for key, value in pairs:
            self.index.set(key, value)

        return "OK"

    def mget(self, keys):
        values = []

        for key in keys:
            values.append(self.get(key))

        return " ".join(values)

    def range_query(self, start, end):
        keys = []

        for key in self.index.get_keys():
            if start <= key <= end:
                keys.append(key)

        return " ".join(sorted(keys))
