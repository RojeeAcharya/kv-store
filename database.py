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
        # Restore saved database operations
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

                elif command[0] == "HSET":
                    self.is_expired(command[1], command[4])
                    self.apply_hset(command[1], command[2], command[3])

    def save_commands(self, commands):
        if self.in_transaction:
            self.pending_commands.extend(commands)
        else:
            self.storage.append(commands)

    def is_expired(self, key, current_time=None):
        expiration = self.expirations.get(key)

        if current_time is None:
            current_time = time.time()

        if expiration is not None and current_time >= expiration:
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

        if not isinstance(value, str):
            return "ERROR"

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

        self.index_backup = deepcopy(self.index)
        self.expirations_backup = deepcopy(self.expirations)
        self.pending_commands = []
        self.in_transaction = True

        return "OK"

    def commit(self):
        if not self.in_transaction:
            return "ERROR"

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

        self.index = self.index_backup
        self.expirations = self.expirations_backup

        self.pending_commands = []
        self.index_backup = None
        self.expirations_backup = None
        self.in_transaction = False

        return "OK"

    def apply_hset(self, hash_key, field, value):
        # Create a custom index for a new hash
        hash_index = self.index.get(hash_key)

        if hash_index is None:
            hash_index = Index()
            self.index.set(hash_key, hash_index)

        is_new = not hash_index.exists(field)
        hash_index.set(field, value)

        return int(is_new)

    def hset(self, hash_key, field, value):
        current_time = time.time()
        self.is_expired(hash_key, current_time)
        hash_index = self.index.get(hash_key)

        if hash_index is not None and not isinstance(hash_index, Index):
            return "ERROR"

        self.save_commands([["HSET", hash_key, field, value, current_time]])

        return self.apply_hset(hash_key, field, value)

    def hget(self, hash_key, field):
        self.is_expired(hash_key)
        hash_index = self.index.get(hash_key)

        if hash_index is None:
            return "NULL"

        if not isinstance(hash_index, Index):
            return "ERROR"

        value = hash_index.get(field)

        if value is None:
            return "NULL"

        return value

    def hgetall(self, hash_key):
        self.is_expired(hash_key)
        hash_index = self.index.get(hash_key)

        if hash_index is None:
            return ""

        if not isinstance(hash_index, Index):
            return "ERROR"

        result = []

        for field in hash_index.get_keys():
            result.append(field)
            result.append(hash_index.get(field))

        return " ".join(result)
