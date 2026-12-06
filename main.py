import sys

from database import Database


def main():
    db = Database()

    for line in sys.stdin:
        parts = line.strip().split()

        if not parts:
            continue

        command = parts[0].upper()

        if command == "SET" and len(parts) == 3:
            print(db.set(parts[1], parts[2]), flush=True)

        elif command == "GET" and len(parts) == 2:
            print(db.get(parts[1]), flush=True)

        elif command == "DEL" and len(parts) == 2:
            print(db.delete(parts[1]), flush=True)

        elif command == "EXISTS" and len(parts) == 2:
            print(db.exists(parts[1]), flush=True)

        elif command == "MSET" and len(parts) >= 3 and len(parts) % 2 == 1:
            pairs = list(zip(parts[1::2], parts[2::2]))
            print(db.mset(pairs), flush=True)

        elif command == "MGET" and len(parts) >= 2:
            print(db.mget(parts[1:]), flush=True)

        elif command == "RANGE" and len(parts) == 3:
            print(db.range_query(parts[1], parts[2]), flush=True)

        elif command == "EXPIRE" and len(parts) == 3:
            try:
                seconds = int(parts[2])
                print(db.expire(parts[1], seconds), flush=True)
            except ValueError:
                print("ERROR", flush=True)

        elif command == "TTL" and len(parts) == 2:
            print(db.ttl(parts[1]), flush=True)

        elif command == "BEGIN" and len(parts) == 1:
            print(db.begin(), flush=True)

        elif command == "COMMIT" and len(parts) == 1:
            print(db.commit(), flush=True)

        elif command == "ABORT" and len(parts) == 1:
            print(db.abort(), flush=True)

        elif command == "HSET" and len(parts) == 4:
            print(
                db.hset(parts[1], parts[2], parts[3]),
                flush=True,
            )

        elif command == "HGET" and len(parts) == 3:
            print(db.hget(parts[1], parts[2]), flush=True)

        elif command == "HGETALL" and len(parts) == 2:
            print(db.hgetall(parts[1]), flush=True)

        elif command == "LPUSH" and len(parts) == 3:
            print(db.lpush(parts[1], parts[2]), flush=True)

        elif command == "RPUSH" and len(parts) == 3:
            print(db.rpush(parts[1], parts[2]), flush=True)

        elif command == "LPOP" and len(parts) == 2:
            print(db.lpop(parts[1]), flush=True)

        elif command == "RPOP" and len(parts) == 2:
            print(db.rpop(parts[1]), flush=True)
        elif command == "LRANGE" and len(parts) == 4:
            try:
                start = int(parts[2])
                stop = int(parts[3])
                print(db.lrange(parts[1], start, stop), flush=True)
            except ValueError:
                print("ERROR", flush=True)

        elif command == "INCR" and len(parts) == 2:
            print(db.incr(parts[1]), flush=True)

        elif command == "DECR" and len(parts) == 2:
            print(db.decr(parts[1]), flush=True)

        elif command == "FLUSHDB" and len(parts) == 1:
            print(db.flushdb(), flush=True)

        elif command == "EXIT" and len(parts) == 1:
            break

        else:
            print("ERROR", flush=True)


if __name__ == "__main__":
    main()
