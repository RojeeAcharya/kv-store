
# Simple Key-Value Store

A persistent key-value database implemented in Python that supports
basic database operations, transactions, expiration, hashes, lists,
and numeric counters.

## Features

- Custom list-based in-memory index
- Append-only persistent storage using data.db
- Last-write-wins behavior
- Data recovery after restarting
- Recovery from incomplete log records
- Key expiration and TTL
- Transaction support
- Hash and list operations
- Numeric counters
- Automated testing using pytest
- GitHub Actions for continuous integration
- Code formatting and linting using Ruff

## Requirements

- Python 3.14
- pytest
- Ruff

## Installation

Clone the repository:

```bash
git clone https://github.com/RojeeAcharya/kv-store.git
cd kv-store
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Running the Program

Start the database:

```bash
python main.py
```

Enter commands through standard input.
Results are displayed through standard output.
Use EXIT to close the program.

## Supported Commands

| Command | Description |
|---|---|
| SET key value | Store or update a value |
| GET key | Retrieve a value |
| DEL key | Delete a key |
| EXISTS key | Check whether a key exists |
| MSET key value ... | Store multiple key-value pairs |
| MGET key ... | Retrieve multiple values |
| EXPIRE key seconds | Set an expiration time |
| TTL key | Get the remaining expiration time |
| RANGE start end | Retrieve keys in lexicographical order |
| BEGIN | Start a transaction |
| COMMIT | Commit transaction changes |
| ABORT | Roll back transaction changes |
| HSET hash field value | Set a hash field |
| HGET hash field | Retrieve a hash field |
| HGETALL hash | Retrieve all hash fields and values |
| LPUSH key value | Insert at the beginning of a list |
| RPUSH key value | Insert at the end of a list |
| LRANGE key start stop | Retrieve a range of list elements |
| LPOP key | Remove and return the first list element |
| RPOP key | Remove and return the last list element |
| INCR key | Increment a numeric value |
| DECR key | Decrement a numeric value |
| FLUSHDB | Clear the database |
| EXIT | Close the program |

## Command Output

- GET returns an empty response when a key does not exist.
- MGET returns each value on a separate line.
- RANGE returns sorted keys on separate lines followed by END.
- LRANGE returns each list element on a separate line.
- Empty range boundaries can be represented using "".

## Example

Input:

```text
SET name Alice
GET name
SET count 10
INCR count
GET count
EXIT
```

Output:

```text
OK
Alice
OK
11
11
```

## Project Structure

```text
kv-store/
├── .github/
│   └── workflows/
│       └── ci.yml
├── tests/
│   └── test_database.py
├── main.py
├── database.py
├── index.py
├── storage.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Database Design

The database uses a custom list-based index instead of
built-in dictionaries to store keys and values.

Database operations are saved to an append-only data.db file.
When the program restarts, the saved operations are replayed
to rebuild the in-memory index.

Transactions temporarily store pending operations.
Committed transactions are written to persistent storage,
while aborted transactions restore the previous state.

## Testing

The project includes 29 automated tests covering database
commands, persistence, transactions, expiration, list
operations, and crash recovery.

Run the tests:

```bash
python -m pytest -v
```

## Code Quality

Format the code:

```bash
ruff format .
```

Run lint checks:

```bash
ruff check .
```

## Continuous Integration

GitHub Actions automatically runs formatting checks,
lint checks, and automated tests when changes are pushed
or pull requests are created.
