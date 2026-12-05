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

        elif command == "EXIT" and len(parts) == 1:
            break

        else:
            print("ERROR", flush=True)


if __name__ == "__main__":
    main()
