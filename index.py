class Index:
    def __init__(self):
        self.entries = []

    def set(self, key, value):
        # Update the value if the key already exists
        for i in range(len(self.entries)):
            if self.entries[i][0] == key:
                self.entries[i] = (key, value)
                return

        # Add a new entry
        self.entries.append((key, value))

    def get(self, key):
        for entry in self.entries:
            if entry[0] == key:
                return entry[1]
        return None

    def delete(self, key):
        for i in range(len(self.entries)):
            if self.entries[i][0] == key:
                self.entries.pop(i)
                return True
        return False

    def exists(self, key):
        for entry in self.entries:
            if entry[0] == key:
                return True
        return False

    def get_keys(self):
        return [entry[0] for entry in self.entries]

    def clear(self):
        self.entries.clear()
