import duckdb
import sqlite3
import time
from typing import Callable, Any

# --- CONFIGURATION ---
NUM_INSERTS = 1000  # Number of times to run the INSERT statement
DUCKDB_FILE = "tpch.db"
SQLITE_FILE = "tpch.sqlite"

# Fixes the smart quotes from the user's prompt
INSERT_QUERY = """
INSERT INTO orders (
    o_orderkey, o_custkey, o_orderstatus, o_totalprice,
    o_orderdate, o_orderpriority, o_clerk, o_shippriority, o_comment
) VALUES ( ?, ?, 'O', 0.0, '1998-12-01', '5-LOW', 'Clerk#000000001', 0, 'inserted row');
"""
# Use parameters (?, ?) for safety and performance
INSERT_PARAMS = [(i, i) for i in range(NUM_INSERTS)]


def measure_performance(func: Callable, *args: Any) -> float:
    """Utility function to measure the execution time of a callable."""
    start = time.perf_counter()
    func(*args)
    return time.perf_counter() - start


# ----------------------------------------------------------------------
#                             TEST SCENARIOS
# ----------------------------------------------------------------------


def test_single_commits(con: Any, db_name: str) -> float:
    """Scenario 1: Insert one row and commit immediately (highest overhead)."""

    # SQLite default is no autocommit, so we enforce commit after each execute
    # DuckDB default is autocommit ON, but we commit explicitly for fairness

    start_time = time.perf_counter()
    for o_key, c_key in INSERT_PARAMS:
        con.execute(INSERT_QUERY, (o_key, c_key))
        con.commit()
    end_time = time.perf_counter()

    # Print the last few inserted rows to confirm data integrity
    print(f"\n[{db_name}] Single Commit Test finished. Last 3 rows (check O_ORDERKEY):")
    for row in con.execute(
        "SELECT o_orderkey FROM orders ORDER BY o_orderkey DESC LIMIT 3;"
    ).fetchall():
        print(f"  - {row}")

    return end_time - start_time


def test_batch_transaction(con: Any, db_name: str) -> float:
    """Scenario 2: Insert all rows within a single BEGIN/COMMIT block (lowest overhead)."""

    # DuckDB and SQLite both benefit greatly from wrapping multiple writes in a single transaction

    start_time = time.perf_counter()

    con.execute("BEGIN TRANSACTION;")
    try:
        for o_key, c_key in INSERT_PARAMS:
            con.execute(INSERT_QUERY, (o_key, c_key))
        con.commit()
    except Exception as e:
        con.rollback()
        print(f"\n[{db_name}] Batch Transaction Failed: {e}")
        return float("inf")

    return time.perf_counter() - start_time


# ----------------------------------------------------------------------
#                             MAIN EXECUTION
# ----------------------------------------------------------------------

if __name__ == "__main__":
    # 1. Connect to both databases
    # DuckDB:
    duck_con = duckdb.connect(database=DUCKDB_FILE)
    duck_con.execute("PRAGMA threads=1;")  # Use a single thread for fair comparison

    # SQLite:
    # isolation_level=None sets autocommit mode, but we use explicit commit, so we disable it
    sqlite_con = sqlite3.connect(database=SQLITE_FILE, isolation_level="DEFERRED")

    print(f"--- OLTP INSERT COMPARISON: {NUM_INSERTS} Iterations ---\n")

    # --- TEST 1: SINGLE COMMITS ---
    print("--- 1. SINGLE COMMIT TEST (High Transaction Overhead) ---")

    time_duck_single = test_single_commits(duck_con, "DuckDB")
    time_sqlite_single = test_single_commits(sqlite_con, "SQLite")

    print("\n--- RESULTS: SINGLE COMMITS ---")
    print(f"DuckDB Time: {time_duck_single:.4f}s")
    print(f"SQLite Time: {time_sqlite_single:.4f}s")

    print("\n" + "=" * 50 + "\n")

    # --- TEST 2: BATCH TRANSACTIONS ---
    print("--- 2. BATCH TRANSACTION TEST (Low Transaction Overhead) ---")

    time_duck_batch = test_batch_transaction(duck_con, "DuckDB")
    time_sqlite_batch = test_batch_transaction(sqlite_con, "SQLite")

    print("\n--- RESULTS: BATCH TRANSACTIONS ---")
    print(f"DuckDB Time: {time_duck_batch:.4f}s")
    print(f"SQLite Time: {time_sqlite_batch:.4f}s")

    # 3. Cleanup
    duck_con.close()
    sqlite_con.close()
