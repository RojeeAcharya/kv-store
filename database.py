import math
import time
from copy import deepcopy

from index import Index
from storage import Storage


class Database:
    def __init__(self, filename="data.db"):
        self.index = Index()
        self.expirations = Index()
        self.storage = Storage(filename)

        self.in_transaction = False
        self.pending_commands = []
        self.index_backup = None
        self.expirations_backup = None

        self.replay()

    def replay(self):
        # Restore saved data and expiration times
        for record in self.storage.load():
            for command in record:
                if command[0] == "SET":
                    self.index.set(command[1], command[2])
                    self.expirations.delete(command[1])

                elif command[0] == "DEL":
                    self.index.delete(command[1])
                    self.expirations.delete(command[1])

                elif command[0] == "EXPIRE":
                    self.expirations.set(command[1], command[2])

    def save_commands(self, commands):
        # Delay disk writes during an active transaction
        if self.in_transaction:
            self.pending_commands.extend(commands)
        else:
            self.storage.append(commands)

    def is_expired(self, key):
        expiration = self.expirations.get(key)

        if expiration is not None and time.time() >= expiration:
            self.index.delete(key)
            self.expirations.delete(key)
            return True

        return False

    def set(self, key, value):
        self.save_commands([["SET", key, value]])
        self.index.set(key, value)
        self.expirations.delete(key)
        return "OK"

    def get(self, key):
        self.is_expired(key)
        value = self.index.get(key)

        if value is None:
            return "NULL"

        return value

    def delete(self, key):
        self.is_expired(key)

        if not self.index.exists(key):
            return 0

        self.save_commands([["DEL", key]])
        self.index.delete(key)
        self.expirations.delete(key)
        return 1

    def exists(self, key):
        self.is_expired(key)
        return int(self.index.exists(key))

    def mset(self, pairs):
        commands = []

        for key, value in pairs:
            commands.append(["SET", key, value])

        self.save_commands(commands)

        for key, value in pairs:
            self.index.set(key, value)
            self.expirations.delete(key)

        return "OK"

    def mget(self, keys):
        values = []

        for key in keys:
            values.append(self.get(key))

        return " ".join(values)

    def range_query(self, start, end):
        keys = []

        for key in self.index.get_keys():
            if self.exists(key) and start <= key <= end:
                keys.append(key)

        return " ".join(sorted(keys))

    def expire(self, key, seconds):
        if not self.exists(key):
            return 0

        if seconds <= 0:
            return self.delete(key)

        expiration = time.time() + seconds

        self.save_commands([["EXPIRE", key, expiration]])
        self.expirations.set(key, expiration)
        return 1

    def ttl(self, key):
        if not self.exists(key):
            return -2

        expiration = self.expirations.get(key)

        if expiration is None:
            return -1

        return max(0, math.ceil(expiration - time.time()))

    def begin(self):
        if self.in_transaction:
            return "ERROR"

        # Save the current database state
        self.index_backup = deepcopy(self.index)
        self.expirations_backup = deepcopy(self.expirations)
        self.pending_commands = []
        self.in_transaction = True

        return "OK"

    def commit(self):
        if not self.in_transaction:
            return "ERROR"

        # Persist all transaction commands together
        if self.pending_commands:
            self.storage.append(self.pending_commands)

        self.pending_commands = []
        self.index_backup = None
        self.expirations_backup = None
        self.in_transaction = False

        return "OK"

    def abort(self):
        if not self.in_transaction:
            return "ERROR"

        # Restore the database to its previous state
        self.index = self.index_backup
        self.expirations = self.expirations_backup

        self.pending_commands = []
        self.index_backup = None
        self.expirations_backup = None
        self.in_transaction = False

        return "OK"
