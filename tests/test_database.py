import time

import pytest

from database import Database
from index import Index


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "data.db")


def test_custom_index():
    index = Index()
    index.set("name", "Alice")
    assert index.get("name") == "Alice"

    index.set("name", "Bob")
    assert index.get("name") == "Bob"
    assert len(index.get_keys()) == 1


def test_data_file_created(tmp_path):
    filename = tmp_path / "data.db"
    Database(filename)
    assert filename.exists()


def test_set_get(db):
    assert db.set("name", "Alice") == "OK"
    assert db.get("name") == "Alice"


def test_overwrite(db):
    db.set("name", "Alice")
    db.set("name", "Bob")
    assert db.get("name") == "Bob"


def test_nonexistent_get(db):
    assert db.get("missing") == ""


def test_persistence(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("name", "Alice")

    second = Database(filename)
    assert second.get("name") == "Alice"


def test_delete_exists(db):
    db.set("name", "Alice")

    assert db.exists("name") == 1
    assert db.delete("name") == 1
    assert db.exists("name") == 0
    assert db.get("name") == ""
    assert db.delete("name") == 0


def test_delete_persistence(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("name", "Alice")
    first.delete("name")

    second = Database(filename)
    assert second.get("name") == ""


def test_mset_mget(db):
    assert db.mset([("a", "10"), ("b", "20")]) == "OK"
    assert db.mget(["a", "b"]) == "10\n20"
    assert db.mget(["a", "missing"]) == "10\n"


def test_ttl(db):
    db.set("temp", "hello")

    assert db.ttl("temp") == -1
    assert db.expire("temp", 10) == 1
    assert 0 < db.ttl("temp") <= 10
    assert db.ttl("missing") == -2


def test_expiration(db):
    db.set("temp", "hello")
    db.expire("temp", 1)

    time.sleep(1.1)

    assert db.get("temp") == ""
    assert db.exists("temp") == 0
    assert db.ttl("temp") == -2


def test_expiration_after_restart(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("temp", "hello")
    first.expire("temp", 1)

    time.sleep(1.1)

    second = Database(filename)
    assert second.get("temp") == ""


def test_range(db):
    db.set("c", "30")
    db.set("a", "10")
    db.set("b", "20")

    assert db.range_query("a", "c") == "a\nb\nc\nEND"
    assert db.range_query("a", "b") == "a\nb\nEND"


def test_transaction_commit(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("balance", "100")

    assert first.begin() == "OK"
    first.set("balance", "200")
    assert first.commit() == "OK"

    second = Database(filename)
    assert second.get("balance") == "200"


def test_transaction_abort(db):
    db.set("balance", "100")
    db.begin()
    db.set("balance", "500")

    assert db.get("balance") == "500"
    assert db.abort() == "OK"
    assert db.get("balance") == "100"


def test_uncommitted_transaction(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("balance", "100")
    first.begin()
    first.set("balance", "999")

    second = Database(filename)
    assert second.get("balance") == "100"


def test_invalid_transactions(db):
    assert db.commit() == "ERROR"
    assert db.abort() == "ERROR"
    assert db.begin() == "OK"
    assert db.begin() == "ERROR"
    assert db.abort() == "OK"


def test_hash_commands(db):
    assert db.hset("student", "name", "Alice") == 1
    assert db.hset("student", "major", "CS") == 1
    assert db.hget("student", "name") == "Alice"
    assert db.hgetall("student") == "name Alice major CS"

    assert db.hset("student", "name", "Bob") == 0
    assert db.hget("student", "name") == "Bob"
    assert db.hget("student", "missing") == "nil"


def test_hash_persistence(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.hset("student", "name", "Alice")

    second = Database(filename)
    assert second.hget("student", "name") == "Alice"


def test_list_commands(db):
    assert db.rpush("fruits", "apple") == 1
    assert db.rpush("fruits", "banana") == 2
    assert db.lpush("fruits", "mango") == 3

    assert db.lrange("fruits", 0, -1) == "mango\napple\nbanana"
    assert db.lrange("fruits", 0, 1) == "mango\napple"
    assert db.lrange("fruits", 1, 2) == "apple\nbanana"


def test_list_persistence(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.rpush("fruits", "apple")
    first.lpush("fruits", "mango")

    second = Database(filename)
    assert second.lrange("fruits", 0, -1) == "mango\napple"


def test_counters(db):
    db.set("count", "10")

    assert db.incr("count") == 11
    assert db.decr("count") == 10
    assert db.get("count") == "10"
    assert db.incr("newcount") == 1


def test_invalid_counter(db):
    db.set("word", "hello")

    assert db.incr("word") == "ERROR"
    assert db.decr("word") == "ERROR"
    assert db.get("word") == "hello"


def test_flushdb(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("name", "Alice")
    first.hset("student", "major", "CS")
    first.rpush("fruits", "apple")

    assert first.flushdb() == "OK"
    assert first.exists("name") == 0
    assert first.exists("student") == 0
    assert first.exists("fruits") == 0

    second = Database(filename)
    assert second.get("name") == ""
    assert second.exists("student") == 0
    assert second.exists("fruits") == 0


def test_flushdb_abort(db):
    db.set("name", "Alice")
    db.begin()
    db.flushdb()
    db.abort()

    assert db.get("name") == "Alice"


def test_crash_recovery(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.set("name", "Alice")

    # Simulate an interrupted write
    with open(filename, "a", encoding="utf-8") as file:
        file.write('[["SET", "name", "Bob"')

    second = Database(filename)
    assert second.get("name") == "Alice"

    second.set("name", "Charlie")

    third = Database(filename)
    assert third.get("name") == "Charlie"


def test_list_pop(db):
    db.rpush("fruits", "apple")
    db.rpush("fruits", "banana")
    db.lpush("fruits", "mango")

    assert db.lpop("fruits") == "mango"
    assert db.rpop("fruits") == "banana"
    assert db.lrange("fruits", 0, -1) == "apple"


def test_list_pop_persistence(tmp_path):
    filename = tmp_path / "data.db"

    first = Database(filename)
    first.rpush("fruits", "apple")
    first.rpush("fruits", "banana")
    first.lpop("fruits")

    second = Database(filename)
    assert second.lrange("fruits", 0, -1) == "banana"


def test_open_ended_range(db):
    db.set("a", "10")
    db.set("b", "20")
    db.set("c", "30")

    assert db.range_query("b", '""') == "b\nc\nEND"
