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

                elif command[0] in ("LPUSH", "RPUSH"):
                    self.is_expired(command[1], command[3])
                    self.apply_push(command[1], command[2], command[0])

                elif command[0] in ("LPOP", "RPOP"):
                    self.is_expired(command[1], command[2])
                    self.apply_pop(command[1], command[0])
                elif command[0] == "COUNTER":
                    self.is_expired(command[1], command[3])
                    self.index.set(command[1], command[2])

                elif command[0] == "FLUSHDB":
                    self.index.clear()
                    self.expirations.clear()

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
            return ""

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

        return "\n".join(values)

    def range_query(self, start, end):
        keys = []

        if start == '""':
            start = ""

        if end == '""':
            end = ""

        for key in self.index.get_keys():
            if not self.exists(key):
                continue

            if start and key < start:
                continue

            if end and key > end:
                continue

            keys.append(key)

        keys.sort()
        keys.append("END")

        return "\n".join(keys)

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
            return "nil"

        if not isinstance(hash_index, Index):
            return "ERROR"

        value = hash_index.get(field)

        if value is None:
            return "nil"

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

    def apply_push(self, key, value, command):
        values = self.index.get(key)

        if values is None:
            values = []
            self.index.set(key, values)

        if command == "LPUSH":
            values.insert(0, value)
        else:
            values.append(value)

        return len(values)

    def push(self, key, value, command):
        current_time = time.time()
        self.is_expired(key, current_time)
        values = self.index.get(key)

        if values is not None and not isinstance(values, list):
            return "ERROR"

        self.save_commands([[command, key, value, current_time]])

        return self.apply_push(key, value, command)

    def lpush(self, key, value):
        return self.push(key, value, "LPUSH")

    def rpush(self, key, value):
        return self.push(key, value, "RPUSH")

    def lrange(self, key, start, stop):
        self.is_expired(key)
        values = self.index.get(key)

        if values is None:
            return ""

        if not isinstance(values, list):
            return "ERROR"

        length = len(values)

        if start < 0:
            start += length

        if stop < 0:
            stop += length

        start = max(0, start)
        stop = min(stop, length - 1)

        if start > stop or start >= length:
            return ""

        return "\n".join(values[start : stop + 1])

    def apply_pop(self, key, command):
        values = self.index.get(key)

        if not values:
            return "nil"

        if command == "LPOP":
            value = values.pop(0)
        else:
            value = values.pop()

        if not values:
            self.index.delete(key)
            self.expirations.delete(key)

        return value

    def pop(self, key, command):
        current_time = time.time()
        self.is_expired(key, current_time)
        values = self.index.get(key)

        if values is None:
            return "nil"

        if not isinstance(values, list):
            return "ERROR"

        if not values:
            return "nil"

        self.save_commands([[command, key, current_time]])

        return self.apply_pop(key, command)

    def lpop(self, key):
        return self.pop(key, "LPOP")

    def rpop(self, key):
        return self.pop(key, "RPOP")

    def change_counter(self, key, amount):
        current_time = time.time()
        self.is_expired(key, current_time)
        value = self.index.get(key)

        # Missing numeric keys start at zero
        if value is None:
            value = "0"

        if not isinstance(value, str):
            return "ERROR"

        try:
            number = int(value) + amount
        except ValueError:
            return "ERROR"

        self.save_commands([["COUNTER", key, str(number), current_time]])

        self.index.set(key, str(number))
        return number

    def incr(self, key):
        return self.change_counter(key, 1)

    def decr(self, key):
        return self.change_counter(key, -1)

    def flushdb(self):
        # Clear all keys and expiration records
        self.save_commands([["FLUSHDB"]])
        self.index.clear()
        self.expirations.clear()

        return "OK"
