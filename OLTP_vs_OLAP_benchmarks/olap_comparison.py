import duckdb
import sqlite3
import time
from typing import Any

# --- CONFIGURATION ---
NUM_RUNS = 3
DUCKDB_FILE = "tpch.db"
SQLITE_FILE = "tpch.sqlite"

OLAP_QUERY = """
SELECT
    brand,
    p_partkey,
    revenue
FROM (
    SELECT
        p.p_brand AS brand,
        l.l_partkey AS p_partkey,
        SUM(l.l_extendedprice * (1 - l.l_discount)) AS revenue,
        ROW_NUMBER() OVER (
            PARTITION BY p.p_brand
            ORDER BY SUM(l.l_extendedprice * (1 - l.l_discount)) DESC
        ) AS rn
    FROM lineitem l
    JOIN part p ON p.p_partkey = l.l_partkey
    GROUP BY p.p_brand, l.l_partkey
)
WHERE rn <= 10;
"""


def run_olap_benchmark(con: Any, db_name: str):
    """Runs the OLAP query multiple times and measures performance."""

    print(f"\n--- Starting {db_name} Benchmark ({NUM_RUNS} Runs) ---")

    # Store results (we only need the last result to verify correctness)
    results = None
    all_times = []

    for i in range(1, NUM_RUNS + 1):
        try:
            start = time.perf_counter()
            # Execute and fetch all to ensure the whole query is processed
            results = con.execute(OLAP_QUERY).fetchall()
            duration = time.perf_counter() - start
            all_times.append(duration)

            run_type = "Cold " if i == 1 else "Hot  "
            print(f"Run {i} ({run_type}): {duration:.4f}s")

        except Exception as e:
            print(f"Run {i} Failed on {db_name}: {e}")
            break

    # Final check and summary
    if results:
        print(f"Last Run Result Rows: {len(results)}")
        # Print a few rows of the final result for verification
        print("Last Run Sample Rows:")
        for row in results[:3]:
            print(f"  - {row}")

    print(
        f"\n{db_name} Average Time (Hot Runs): {sum(all_times[1:]) / (NUM_RUNS - 1):.4f}s"
    )

    return all_times


# ----------------------------------------------------------------------
#                             MAIN EXECUTION
# ----------------------------------------------------------------------

if __name__ == "__main__":
    # --- DUCKDB SETUP ---
    duck_con = duckdb.connect(database=DUCKDB_FILE)
    # Set to single thread for a more direct comparison to SQLite (which is single-threaded)
    duck_con.execute("PRAGMA threads=1;")
    print("DuckDB set to PRAGMA threads=1;")

    # --- SQLITE SETUP ---
    sqlite_con = sqlite3.connect(database=SQLITE_FILE)

    print("\n" + "=" * 50)
    print("OLAP TPC-H QUERY COMPARISON (JOIN, GROUP BY, WINDOW FUNCTION)")
    print("=" * 50)

    # Run DuckDB Test
    duck_times = run_olap_benchmark(duck_con, "DuckDB")

    print("\n" + "-" * 40)

    # Run SQLite Test
    sqlite_times = run_olap_benchmark(sqlite_con, "SQLite")

    print("\n" + "=" * 50)
    print("FINAL SUMMARY (All times in seconds)")
    print("=" * 50)

    if len(duck_times) >= 3 and len(sqlite_times) >= 3:
        print(f"{'Metric':<25} {'DuckDB':<15} {'SQLite':<15}")
        print("-" * 55)
        print(f"{'Cold Run (1st)':<25} {duck_times[0]:<15.4f} {sqlite_times[0]:<15.4f}")
        print(
            f"{'Hot Run Average (2 & 3)':<25} {(duck_times[1] + duck_times[2]) / 2:<15.4f} {(sqlite_times[1] + sqlite_times[2]) / 2:<15.4f}"
        )

    # Cleanup
    duck_con.close()
    sqlite_con.close()
