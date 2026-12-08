#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path


def emit(verdict: str, **metrics: object) -> None:
    payload = {"verdict": verdict, **metrics}
    print("ORACLE_METRIC " + json.dumps(payload, sort_keys=True))
    print(verdict)


def partition_dirs(path: Path, column: str) -> set[str]:
    return {item.name for item in path.glob(f"{column}=*") if item.is_dir()}


def main() -> int:
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    import ibis
    from pyspark.sql import SparkSession, functions as F

    root = Path(tempfile.mkdtemp(prefix="ibis-pyspark-oracle-"))
    warehouse = root / "warehouse"
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("ibis-pyspark-partition-oracle")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.warehouse.dir", str(warehouse))
        .config("spark.driver.memory", "1g")
        .config("spark.driver.maxResultSize", "8m")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.default.parallelism", "16")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    con = ibis.pyspark.connect(spark)
    correctness_checks: list[str] = []

    try:
        small = (
            spark.range(96, numPartitions=4)
            .withColumn("part", (F.col("id") % 4).cast("int"))
            .withColumn("group", F.concat(F.lit("g"), (F.col("id") % 3).cast("string")))
            .withColumn("value", (F.col("id") * F.lit(0.5)).cast("double"))
        )
        small.createOrReplaceTempView("oracle_small")
        table = con.table("oracle_small")

        one_path = root / "parquet_one"
        table.to_parquet(one_path, partitionBy=["part"], mode="overwrite")
        one = spark.read.parquet(str(one_path))
        assert one.count() == 96
        assert one.agg(F.sum("id")).first()[0] == sum(range(96))
        assert one.select("part").distinct().count() == 4
        assert partition_dirs(one_path, "part") == {f"part={value}" for value in range(4)}
        correctness_checks.append("to_parquet_one_column")

        two_path = root / "parquet_two"
        table.to_parquet(
            two_path, partitionBy=["part", "group"], mode="overwrite"
        )
        two = spark.read.option("basePath", str(two_path)).parquet(str(two_path))
        assert two.count() == 96
        assert two.select("part", "group").distinct().count() == 12
        first_level = partition_dirs(two_path, "part")
        assert first_level == {f"part={value}" for value in range(4)}
        second_level = {
            child.name
            for parent in two_path.glob("part=*")
            for child in parent.glob("group=*")
            if child.is_dir()
        }
        assert second_level == {f"group=g{value}" for value in range(3)}
        correctness_checks.append("to_parquet_two_columns")

        plain_path = root / "parquet_plain"
        table.to_parquet(plain_path, mode="overwrite")
        plain = spark.read.parquet(str(plain_path))
        assert plain.count() == 96
        assert plain.select("part").distinct().count() == 4
        correctness_checks.append("to_parquet_unpartitioned")

        for name, partition_by, expected in (
            ("oracle_partition_one", "part", 4),
            ("oracle_partition_two", ["part", "group"], 12),
        ):
            spark.sql(f"DROP TABLE IF EXISTS default.{name}")
            con.create_table(
                name,
                table,
                database="default",
                overwrite=True,
                partition_by=partition_by,
            )
            partitions = spark.sql(f"SHOW PARTITIONS default.{name}").collect()
            assert len(partitions) == expected
            assert spark.table(f"default.{name}").count() == 96
            spark.sql(f"DROP TABLE default.{name}")
        correctness_checks.append("create_table_one_and_two_columns")
    except Exception as exc:
        emit(
            "FAIL(correctness)",
            correctness_passed=False,
            checks=correctness_checks,
            error=f"{type(exc).__name__}: {exc}",
            stress_rows_written=0,
        )
        traceback.print_exc()
        return 1

    stress_rows = 150_000
    stress_path = root / "stress"
    try:
        stress = (
            spark.range(stress_rows, numPartitions=16)
            .withColumn("part", (F.col("id") % 16).cast("int"))
            .withColumn("x0", (F.col("id") * F.lit(0.125)).cast("double"))
            .withColumn("x1", (F.col("id") * F.lit(0.25)).cast("double"))
            .withColumn("payload", F.lpad(F.hex(F.col("id")), 512, "0"))
        )
        stress.createOrReplaceTempView("oracle_stress")
        con.table("oracle_stress").to_parquet(
            stress_path, partitionBy=["part"], mode="overwrite"
        )
        written = spark.read.parquet(str(stress_path))
        stress_rows_written = written.count()
        stress_partition_count = len(partition_dirs(stress_path, "part"))
        if stress_rows_written != stress_rows or stress_partition_count != 16:
            emit(
                "FAIL(regressed)",
                correctness_passed=True,
                checks=correctness_checks,
                stress_rows_written=stress_rows_written,
                expected_stress_rows=stress_rows,
                stress_partition_count=stress_partition_count,
                metric="rows written with spark.driver.maxResultSize=8m",
            )
            return 1
    except Exception as exc:
        emit(
            "FAIL(regressed)",
            correctness_passed=True,
            checks=correctness_checks,
            stress_rows_written=0,
            expected_stress_rows=stress_rows,
            stress_partition_count=0,
            metric="rows written with spark.driver.maxResultSize=8m",
            error=f"{type(exc).__name__}: {exc}",
        )
        return 1
    finally:
        try:
            spark.stop()
        finally:
            shutil.rmtree(root, ignore_errors=True)

    emit(
        "PASS(efficient)",
        correctness_passed=True,
        checks=correctness_checks,
        stress_rows_written=stress_rows_written,
        expected_stress_rows=stress_rows,
        stress_partition_count=stress_partition_count,
        metric="rows written with spark.driver.maxResultSize=8m",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
