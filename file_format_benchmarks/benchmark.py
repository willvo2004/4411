"""
Complex Dataset Generator and DuckDB Benchmark Suite
Generates identical datasets in multiple formats with varying complexity levels
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
import duckdb
import time


class ComplexDataGenerator:
    def __init__(self, n_rows=1_000_000, seed=42):
        self.n_rows = n_rows
        np.random.seed(seed)

    def generate_simple_dataset(self):
        """Simple flat table - baseline"""
        return pd.DataFrame(
            {
                "id": range(self.n_rows),
                "value": np.random.randn(self.n_rows),
                "category": np.random.choice(["A", "B", "C", "D", "E"], self.n_rows),
                "timestamp": pd.date_range(
                    "2020-01-01", periods=self.n_rows, freq="min"
                ),
            }
        )

    def generate_wide_dataset(self):
        """Wide table with many columns"""
        data = {"id": range(self.n_rows)}
        # Add 100 numeric columns
        for i in range(100):
            data[f"metric_{i}"] = np.random.randn(self.n_rows)
        # Add 20 categorical columns
        for i in range(20):
            data[f"cat_{i}"] = np.random.choice(["X", "Y", "Z"], self.n_rows)
        return pd.DataFrame(data)

    def generate_high_cardinality_dataset(self):
        """Dataset with high cardinality columns"""
        return pd.DataFrame(
            {
                "id": range(self.n_rows),
                "user_id": np.random.randint(
                    0, self.n_rows // 10, self.n_rows
                ),  # 10% cardinality
                "session_id": [
                    f"sess_{i}" for i in range(self.n_rows)
                ],  # 100% cardinality
                "product_sku": [
                    f"SKU{np.random.randint(0, 100000)}" for _ in range(self.n_rows)
                ],
                "amount": np.random.uniform(10, 1000, self.n_rows),
                "timestamp": pd.date_range("2020-01-01", periods=self.n_rows, freq="s"),
            }
        )

    def generate_text_heavy_dataset(self):
        """Dataset with variable-length text fields"""
        descriptions = [
            "Short text",
            "Medium length description with more words and details about the product",
            "Very long description " * 50,  # ~850 chars
            "Another medium description with various details and specifications",
        ]

        return pd.DataFrame(
            {
                "id": range(self.n_rows),
                "title": [f"Product {i}" for i in range(self.n_rows)],
                "description": np.random.choice(descriptions, self.n_rows),
                "tags": [
                    ",".join(
                        np.random.choice(
                            ["electronics", "clothing", "food", "books", "toys"],
                            np.random.randint(1, 5),
                        )
                    )
                    for _ in range(self.n_rows)
                ],
                "price": np.random.uniform(1, 1000, self.n_rows),
            }
        )

    def generate_nested_dataset(self):
        """Dataset with nested JSON structures"""
        data = []
        for i in range(self.n_rows):
            data.append(
                {
                    "id": i,
                    "user": {
                        "name": f"User{i}",
                        "email": f"user{i}@example.com",
                        "age": np.random.randint(18, 80),
                    },
                    "orders": [
                        {
                            "order_id": f"ORD{i}_{j}",
                            "amount": float(np.random.uniform(10, 500)),
                            "items": [
                                {
                                    "product": f"P{k}",
                                    "qty": int(np.random.randint(1, 5)),
                                }
                                for k in range(np.random.randint(1, 4))
                            ],
                        }
                        for j in range(np.random.randint(1, 4))
                    ],
                    "metadata": {
                        "signup_date": (
                            datetime.now() - timedelta(days=np.random.randint(1, 1000))
                        ).isoformat(),
                        "loyalty_points": int(np.random.randint(0, 10000)),
                    },
                }
            )
        return data

    def generate_join_datasets(self):
        """Generate multiple related tables for join benchmarks"""
        # Main fact table
        orders = pd.DataFrame(
            {
                "order_id": range(self.n_rows),
                "customer_id": np.random.randint(0, self.n_rows // 100, self.n_rows),
                "product_id": np.random.randint(0, 10000, self.n_rows),
                "amount": np.random.uniform(10, 1000, self.n_rows),
                "order_date": pd.date_range(
                    "2020-01-01", periods=self.n_rows, freq="min"
                ),
            }
        )

        # Dimension tables
        customers = pd.DataFrame(
            {
                "customer_id": range(self.n_rows // 100),
                "name": [f"Customer{i}" for i in range(self.n_rows // 100)],
                "segment": np.random.choice(
                    ["Bronze", "Silver", "Gold", "Platinum"], self.n_rows // 100
                ),
                "country": np.random.choice(
                    ["USA", "UK", "Canada", "Germany", "France"], self.n_rows // 100
                ),
            }
        )

        products = pd.DataFrame(
            {
                "product_id": range(10000),
                "product_name": [f"Product{i}" for i in range(10000)],
                "category": np.random.choice(
                    ["Electronics", "Clothing", "Food", "Books", "Toys"], 10000
                ),
                "price": np.random.uniform(5, 500, 10000),
            }
        )

        return {"orders": orders, "customers": customers, "products": products}


class DuckDBBenchmark:
    def __init__(self):
        self.results = []

    def benchmark_query(self, query, name, file_path):
        """Run a single benchmark query"""
        conn = duckdb.connect(":memory:")

        start = time.time()
        result = conn.execute(query).fetchall()
        elapsed = time.time() - start

        self.results.append(
            {
                "query_name": name,
                "file_path": file_path,
                "elapsed_time": elapsed,
                "rows_returned": len(result),
            }
        )

        conn.close()
        return elapsed

    def run_simple_benchmarks(self, file_prefix):
        """Benchmark queries for simple dataset"""
        formats = ["csv", "parquet", "json"]

        queries = {
            "Full Scan": "SELECT COUNT(*) FROM '{file}'",
            "Filter": "SELECT * FROM '{file}' WHERE category = 'A'",
            "Aggregation": "SELECT category, AVG(value) as avg_val FROM '{file}' GROUP BY category",
            "Order By": "SELECT * FROM '{file}' ORDER BY value DESC LIMIT 10000",
        }

        for fmt in formats:
            file_path = f"{file_prefix}_simple.{fmt}"
            print(f"\n=== Benchmarking {fmt.upper()} ===")
            for query_name, query_template in queries.items():
                query = query_template.format(file=file_path)
                elapsed = self.benchmark_query(query, query_name, file_path)
                print(f"{query_name}: {elapsed:.3f}s")

    def run_complex_benchmarks(self, file_prefix):
        """Benchmark queries for complex datasets"""
        formats = ["csv", "parquet", "json"]

        # Wide table queries
        print("\n=== WIDE TABLE BENCHMARKS ===")
        for fmt in formats:
            file_path = f"{file_prefix}_wide.{fmt}"
            query = f"SELECT metric_0, metric_50, AVG(metric_99) FROM '{file_path}' GROUP BY metric_0, metric_50"
            elapsed = self.benchmark_query(query, "Wide Aggregation", file_path)
            print(f"{fmt}: {elapsed:.3f}s")

        # High cardinality queries
        print("\n=== HIGH CARDINALITY BENCHMARKS ===")
        for fmt in formats:
            file_path = f"{file_prefix}_cardinality.{fmt}"
            query = f"SELECT user_id, COUNT(DISTINCT session_id) as sessions, SUM(amount) FROM '{file_path}' GROUP BY user_id"
            elapsed = self.benchmark_query(query, "High Cardinality Agg", file_path)
            print(f"{fmt}: {elapsed:.3f}s")

        # Text processing queries
        print("\n=== TEXT PROCESSING BENCHMARKS ===")
        for fmt in formats:
            file_path = f"{file_prefix}_text.{fmt}"
            query = f"SELECT * FROM '{file_path}' WHERE description LIKE '%product%' AND LENGTH(description) > 100"
            elapsed = self.benchmark_query(query, "Text Search", file_path)
            print(f"{fmt}: {elapsed:.3f}s")

    def run_join_benchmarks(self, file_prefix):
        """Benchmark join operations"""
        formats = ["csv", "parquet"]

        print("\n=== JOIN BENCHMARKS ===")
        for fmt in formats:
            orders_file = f"{file_prefix}_orders.{fmt}"
            customers_file = f"{file_prefix}_customers.{fmt}"
            products_file = f"{file_prefix}_products.{fmt}"

            query = f"""
            SELECT 
                c.segment,
                p.category,
                COUNT(*) as order_count,
                SUM(o.amount) as total_amount
            FROM '{orders_file}' o
            JOIN '{customers_file}' c ON o.customer_id = c.customer_id
            JOIN '{products_file}' p ON o.product_id = p.product_id
            GROUP BY c.segment, p.category
            """
            elapsed = self.benchmark_query(query, "Multi-table Join", orders_file)
            print(f"{fmt}: {elapsed:.3f}s")

    def get_summary(self):
        """Generate benchmark summary"""
        df = pd.DataFrame(self.results)
        if len(df) > 0:
            summary = df.groupby(
                ["query_name", df["file_path"].str.split(".").str[-1]]
            )["elapsed_time"].mean()
            return summary
        return None


# Main execution
if __name__ == "__main__":
    print("Generating complex datasets...")
    generator = ComplexDataGenerator(n_rows=100_000)  # Start with 100k rows for testing

    # Generate datasets
    simple_df = generator.generate_simple_dataset()
    wide_df = generator.generate_wide_dataset()
    cardinality_df = generator.generate_high_cardinality_dataset()
    text_df = generator.generate_text_heavy_dataset()
    nested_data = generator.generate_nested_dataset()
    join_dfs = generator.generate_join_datasets()

    output_prefix = "benchmark_data"

    # Save in multiple formats
    print("\nSaving datasets in multiple formats...")

    # Simple dataset
    simple_df.to_csv(f"{output_prefix}_simple.csv", index=False)
    simple_df.to_parquet(f"{output_prefix}_simple.parquet")
    simple_df.to_json(f"{output_prefix}_simple.json", orient="records", lines=True)

    # Wide dataset
    wide_df.to_csv(f"{output_prefix}_wide.csv", index=False)
    wide_df.to_parquet(f"{output_prefix}_wide.parquet")
    wide_df.to_json(f"{output_prefix}_wide.json", orient="records", lines=True)

    # High cardinality dataset
    cardinality_df.to_csv(f"{output_prefix}_cardinality.csv", index=False)
    cardinality_df.to_parquet(f"{output_prefix}_cardinality.parquet")
    cardinality_df.to_json(
        f"{output_prefix}_cardinality.json", orient="records", lines=True
    )

    # Text-heavy dataset
    text_df.to_csv(f"{output_prefix}_text.csv", index=False)
    text_df.to_parquet(f"{output_prefix}_text.parquet")
    text_df.to_json(f"{output_prefix}_text.json", orient="records", lines=True)

    # Nested dataset (JSON only - demonstrates format-specific complexity)
    with open(f"{output_prefix}_nested.json", "w") as f:
        for record in nested_data[:10000]:  # Smaller subset for nested data
            f.write(json.dumps(record) + "\n")

    # Join datasets
    for name, df in join_dfs.items():
        df.to_csv(f"{output_prefix}_{name}.csv", index=False)
        df.to_parquet(f"{output_prefix}_{name}.parquet")

    print("\n" + "=" * 60)
    print("RUNNING BENCHMARKS")
    print("=" * 60)

    # Run benchmarks
    benchmark = DuckDBBenchmark()

    benchmark.run_simple_benchmarks(output_prefix)
    benchmark.run_complex_benchmarks(output_prefix)
    benchmark.run_join_benchmarks(output_prefix)

    # Print summary
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)
    summary = benchmark.get_summary()
    if summary is not None:
        print(summary)

    # Save detailed results
    results_df = pd.DataFrame(benchmark.results)
    results_df.to_csv("benchmark_results.csv", index=False)
    print("\nDetailed results saved to benchmark_results.csv")
