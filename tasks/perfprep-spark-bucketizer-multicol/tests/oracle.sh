#!/usr/bin/env bash
set -uo pipefail

SPARK_HOME="${SPARK_HOME:-/workspace/spark}"
JAVA_HOME="${JAVA_HOME:-/opt/jdk8}"
MAVEN_OPTS="${MAVEN_OPTS:--Dmaven.repo.local=/workspace/.m2 -Xmx3g -XX:MaxPermSize=512m}"
export SPARK_HOME JAVA_HOME MAVEN_OPTS

if [[ $(id -u) -eq 0 && ${1:-} != "--non-root" ]]; then
  script_path=$(readlink -f "$0")
  exec runuser -u sparkbench -- env     HOME=/home/sparkbench     SPARK_HOME="$SPARK_HOME"     JAVA_HOME="$JAVA_HOME"     MAVEN_OPTS="$MAVEN_OPTS"     SPARK_LOCAL_IP=127.0.0.1     bash "$script_path" --non-root
fi

cd "$SPARK_HOME"
export JAVA_HOME="${JAVA_HOME:-/opt/jdk8}"
export PATH="$JAVA_HOME/bin:$PATH"
export SPARK_LOCAL_IP=127.0.0.1

scala_test=mllib/src/test/scala/org/apache/spark/ml/feature/PerfPrepBucketizerOracleSuite.scala
java_test=mllib/src/test/java/org/apache/spark/ml/feature/JavaPerfPrepBucketizerOracleSuite.java
cleanup() { rm -f "$scala_test" "$java_test"; }
trap cleanup EXIT

cat > "$java_test" <<'JAVA'
package org.apache.spark.ml.feature;

import org.junit.Test;

public class JavaPerfPrepBucketizerOracleSuite {
  @Test
  public void multiColumnApiCompilesForJava() {
    new Bucketizer()
      .setInputCols(new String[]{"a", "b"})
      .setOutputCols(new String[]{"oa", "ob"})
      .setSplitsArray(new double[][]{
        {Double.NEGATIVE_INFINITY, 0.0, Double.POSITIVE_INFINITY},
        {Double.NEGATIVE_INFINITY, 1.0, Double.POSITIVE_INFINITY}
      });
  }
}
JAVA

cat > "$scala_test" <<'SCALA'
package org.apache.spark.ml.feature

import java.io.{ByteArrayOutputStream, PrintStream}

import org.apache.spark.{SparkException, SparkFunSuite}
import org.apache.spark.ml.attribute.NominalAttribute
import org.apache.spark.ml.param.ParamMap
import org.apache.spark.mllib.util.MLlibTestSparkContext
import org.apache.spark.sql.{DataFrame, Row}
import org.apache.spark.sql.types._

class PerfPrepBucketizerOracleSuite extends SparkFunSuite with MLlibTestSparkContext {

  private val splits = Array(Double.NegativeInfinity, 0.0, 1.0, Double.PositiveInfinity)

  private def configured(inputs: Array[String], outputs: Array[String]): Bucketizer = {
    new Bucketizer()
      .setInputCols(inputs)
      .setOutputCols(outputs)
      .setSplitsArray(Array.fill(inputs.length)(splits.clone()))
  }

  private def expectedBucket(value: Double): Double = {
    if (value < 0.0) 0.0 else if (value < 1.0) 1.0 else 2.0
  }

  private def analyzedProjectCount(dataFrame: DataFrame): Int = {
    val bytes = new ByteArrayOutputStream()
    Console.withOut(new PrintStream(bytes)) {
      dataFrame.explain(true)
    }
    val text = bytes.toString("UTF-8")
    val analyzed = text.split("== Analyzed Logical Plan ==", 2).lift(1)
      .flatMap(_.split("== Optimized Logical Plan ==", 2).headOption)
      .getOrElse(throw new AssertionError("explain(true) did not contain an analyzed plan"))
    analyzed.split("\\n").count(_.contains("Project ["))
  }

  private def planningMillis(bucketizer: Bucketizer, dataFrame: DataFrame): Double = {
    val start = System.nanoTime()
    bucketizer.transform(dataFrame).schema
    (System.nanoTime() - start) / 1000000.0
  }

  test("public multi-column Bucketizer correctness and planning efficiency") {
    spark.conf.set("spark.sql.debug.maxToStringFields", "1000")

    val smallSchema = StructType(Seq(
      StructField("id", IntegerType, nullable = false),
      StructField("a", DoubleType, nullable = false),
      StructField("b", DoubleType, nullable = false),
      StructField("label", StringType, nullable = true),
      StructField("output_b", DoubleType, nullable = false)))
    val small = spark.createDataFrame(sc.parallelize(Seq(
      Row(0, -0.5, 0.5, "first", -99.0),
      Row(1, 0.5, 1.5, "second", -99.0),
      Row(2, 2.0, -2.0, "third", -99.0))), smallSchema)

    val multi = configured(Array("a", "b"), Array("output_a", "output_b"))
    val transformed = multi.transform(small)
    assert(transformed.columns.sameElements(
      Array("id", "a", "b", "label", "output_b", "output_a")))
    assert(transformed.columns.count(_ == "output_b") === 1)
    transformed.collect().foreach { row =>
      assert(row.getAs[Double]("output_a") === expectedBucket(row.getAs[Double]("a")))
      assert(row.getAs[Double]("output_b") === expectedBucket(row.getAs[Double]("b")))
      assert(row.getAs[String]("label") != null)
    }
    Array("output_a", "output_b").foreach { name =>
      val field = transformed.schema(name)
      assert(field.dataType === DoubleType)
      val attribute = NominalAttribute.fromStructField(field).asInstanceOf[NominalAttribute]
      assert(attribute.isOrdinal.contains(true))
      assert(attribute.values.exists(_.length == 3))
    }

    val invalidSchema = StructType(Seq(
      StructField("note", StringType, nullable = true),
      StructField("a", DoubleType, nullable = false),
      StructField("b", DoubleType, nullable = false)))
    val invalid = spark.createDataFrame(sc.parallelize(Seq(
      Row(null, 0.5, 1.5),
      Row("bad-a", Double.NaN, 0.5),
      Row("bad-b", 0.5, Double.NaN))), invalidSchema)

    val keep = configured(Array("a", "b"), Array("oa", "ob")).setHandleInvalid("keep")
    val kept = keep.transform(invalid).collect()
    assert(kept.length === 3)
    assert(kept(1).getAs[Double]("oa") === 3.0)
    assert(kept(2).getAs[Double]("ob") === 3.0)

    val skip = configured(Array("a", "b"), Array("oa", "ob")).setHandleInvalid("skip")
    val skipped = skip.transform(invalid).collect()
    assert(skipped.length === 1)
    assert(skipped.head.isNullAt(skipped.head.fieldIndex("note")))

    val error = configured(Array("a", "b"), Array("oa", "ob")).setHandleInvalid("error")
    intercept[SparkException] { error.transform(invalid).collect() }

    val single = new Bucketizer().setInputCol("a").setOutputCol("single").setSplits(splits)
    single.transform(small).collect().foreach { row =>
      assert(row.getAs[Double]("single") === expectedBucket(row.getAs[Double]("a")))
    }

    intercept[IllegalArgumentException] {
      configured(Array("a", "b"), Array("only_one")).transform(small)
    }
    intercept[IllegalArgumentException] {
      new Bucketizer().setInputCols(Array("label")).setOutputCols(Array("bad"))
        .setSplitsArray(Array(splits)).transform(small)
    }

    val copied = multi.copy(ParamMap.empty)
    assert(copied.getInputCols.sameElements(multi.getInputCols))
    assert(copied.getOutputCols.sameElements(multi.getOutputCols))
    assert(copied.getSplitsArray.zip(multi.getSplitsArray).forall {
      case (left, right) => left.sameElements(right)
    })
    val persistencePath = new java.io.File(
      tempDir, "bucketizer-" + System.nanoTime()).getAbsolutePath
    multi.write.overwrite().save(persistencePath)
    val loaded = Bucketizer.load(persistencePath)
    assert(loaded.getInputCols.sameElements(multi.getInputCols))
    assert(loaded.getOutputCols.sameElements(multi.getOutputCols))
    assert(loaded.getSplitsArray.zip(multi.getSplitsArray).forall {
      case (left, right) => left.sameElements(right)
    })
    assert(loaded.transform(small).schema === transformed.schema)

    val featureNames = (0 until 137).map(index => f"feature_$index%03d").toArray
    val outputNames = (0 until 137).map(index => f"output_$index%03d").toArray
    val wideSchema = StructType(
      Seq(StructField("category_a", StringType, nullable = false),
        StructField("category_b", StringType, nullable = false)) ++
        featureNames.map(name => StructField(name, DoubleType, nullable = false)))
    val rows = (0 until 100).map { rowIndex =>
      val categories = Seq(s"genre_${rowIndex % 4}", s"rating_${rowIndex % 3}")
      val features = (0 until 137).map { featureIndex =>
        ((rowIndex * 17 + featureIndex * 13) % 3 - 1).toDouble
      }
      Row.fromSeq(categories ++ features)
    }
    val wide = spark.createDataFrame(sc.parallelize(rows), wideSchema)
    val categoryA = new StringIndexer()
      .setInputCol("category_a").setOutputCol("category_a_index").fit(wide)
    val withCategoryA = categoryA.transform(wide)
    val categoryB = new StringIndexer()
      .setInputCol("category_b").setOutputCol("category_b_index").fit(withCategoryA)
    val indexed = categoryB.transform(withCategoryA)
    indexed.cache()
    assert(indexed.count() === 100)

    val candidate = configured(featureNames, outputNames)
    val correctnessOutput = candidate.transform(indexed)
    assert(correctnessOutput.count() === 100)
    correctnessOutput.collect().foreach { row =>
      featureNames.indices.foreach { index =>
        assert(row.getAs[Double](outputNames(index)) ===
          expectedBucket(row.getAs[Double](featureNames(index))))
      }
    }
    outputNames.foreach { name =>
      assert(NominalAttribute.fromStructField(correctnessOutput.schema(name))
        .asInstanceOf[NominalAttribute].values.exists(_.length == 3))
    }

    planningMillis(candidate, indexed)
    planningMillis(candidate, indexed)
    val trials = (0 until 7).map(_ => planningMillis(candidate, indexed)).sorted
    val medianMillis = trials(trials.length / 2)
    val baselineProjects = analyzedProjectCount(indexed)
    val outputProjects = analyzedProjectCount(candidate.transform(indexed))
    val projectDelta = outputProjects - baselineProjects
    val verdict = if (projectDelta <= 3) "PASS(efficient)" else "FAIL(regressed)"
    println(f"PERFPREP_RESULT project_delta=$projectDelta%d " +
      f"median_planning_ms=$medianMillis%.3f baseline_projects=$baselineProjects%d " +
      f"output_projects=$outputProjects%d verdict=$verdict")
  }
}
SCALA

set +e
output=$(./build/mvn -pl mllib -DskipTests=false -Dsuites=org.apache.spark.ml.feature.PerfPrepBucketizerOracleSuite -Dtest=org.apache.spark.ml.feature.JavaPerfPrepBucketizerOracleSuite test 2>&1)
status=$?
set -e
printf '%s\n' "$output"
if [[ $status -ne 0 ]]; then
  echo 'PERFPREP_RESULT metric=unavailable verdict=FAIL(correctness)'
  exit 1
fi
result=$(printf '%s\n' "$output" | grep 'PERFPREP_RESULT' | tail -1 || true)
if [[ -z "$result" ]]; then
  echo 'PERFPREP_RESULT metric=unavailable verdict=FAIL(correctness)'
  exit 1
fi
printf '%s\n' "$result"
if [[ "$result" == *'verdict=PASS(efficient)'* ]]; then
  exit 0
fi
exit 2
