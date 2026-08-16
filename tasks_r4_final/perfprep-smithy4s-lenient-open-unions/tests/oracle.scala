package harbor

import java.util.concurrent.atomic.AtomicLong
import alloy.JsonUnknown
import smithy.api.JsonName
import com.github.plokhotnyuk.jsoniter_scala.core.readFromArray
import smithy4s.{Blob, Document, HintMask, Hints, ShapeId, ShapeTag}
import smithy4s.Hints.Binding
import smithy4s.json.Json
import smithy4s.schema.{Alt, Schema}

object FieldVisitCounter {
  private val value = new AtomicLong(0L)
  def increment(): Unit = { value.incrementAndGet(); () }
  def reset(): Unit = value.set(0L)
  def get(): Long = value.get()
}

object LenientOpenUnionOracle {
  private val AlternativeCount = 128
  private val Threshold = 1500L

  sealed trait WideUnion
  final case class Known(index: Int, value: String) extends WideUnion
  final case class Unknown(value: Document) extends WideUnion

  final class CountingHints(delegate: Hints, counter: AtomicLong) extends Hints {
    def isEmpty: Boolean = delegate.isEmpty
    def all: Iterable[Binding] = delegate.all
    def memberHintsMap: Map[ShapeId, Binding] = delegate.memberHintsMap
    def targetHintsMap: Map[ShapeId, Binding] = delegate.targetHintsMap
    def toMap: Map[ShapeId, Binding] = delegate.toMap
    def get[A](implicit key: ShapeTag[A]): Option[A] = {
      if (key.id == JsonName.id) counter.incrementAndGet()
      delegate.get[A]
    }
    def ++(other: Hints): Hints = new CountingHints(delegate ++ other, counter)
    def addMemberHints(hints: Hints): Hints = new CountingHints(delegate.addMemberHints(hints), counter)
    def addTargetHints(hints: Hints): Hints = new CountingHints(delegate.addTargetHints(hints), counter)
    def memberHints: Hints = new CountingHints(delegate.memberHints, counter)
    def targetHints: Hints = new CountingHints(delegate.targetHints, counter)
  }

  private def schema(counter: AtomicLong): Schema[WideUnion] = {
    val known = Vector.tabulate(AlternativeCount) { index =>
      val hints = new CountingHints(Hints(JsonName(s"tag$index")), counter)
      Alt[WideUnion, String](
        s"member$index",
        Schema.string.transformHintsLocally(_ => hints),
        value => Known(index, value),
        { case Known(`index`, value) => value }
      )
    }
    val unknown = Alt[WideUnion, Document](
      "unknown",
      Schema.document.addMemberHints(JsonUnknown()),
      Unknown(_),
      { case Unknown(value) => value }
    )
    Schema.UnionSchema(
      ShapeId("harbor", "WideUnion"),
      Hints.empty,
      known :+ unknown,
      {
        case Known(index, _) => index
        case Unknown(_)      => AlternativeCount
      }
    )
  }

  private def requireCondition(condition: Boolean, message: String): Unit =
    if (!condition) throw new AssertionError(message)

  private def decode(codec: com.github.plokhotnyuk.jsoniter_scala.core.JsonCodec[WideUnion], json: String): WideUnion =
    readFromArray(json.getBytes("UTF-8"))(codec)

  private def expectFailure(body: => Any, clue: String): Unit = {
    val failed = try { body; false } catch { case _: Throwable => true }
    requireCondition(failed, clue)
  }

  private def metricJson: String = {
    val fields = Vector.tabulate(AlternativeCount) { index =>
      val value = if (index == AlternativeCount - 1) "\"selected\"" else "null"
      s"\"tag$index\":$value"
    }
    fields.mkString("{", ",", "}")
  }

  private def runControls(): Unit = {
    val comparisonCounter = new AtomicLong(0L)
    val hints = Vector.tabulate(AlternativeCount) { index =>
      new CountingHints(Hints(JsonName(s"tag$index")), comparisonCounter)
    }
    val labels = Vector.tabulate(AlternativeCount)(index => s"tag$index")
    labels.foreach(label => hints.find(_.get[JsonName].exists(_.value == label)))
    val expectedComparisons = AlternativeCount.toLong * (AlternativeCount + 1L) / 2L
    requireCondition(comparisonCounter.get() == expectedComparisons,
      s"comparison counter dead: expected=$expectedComparisons actual=${comparisonCounter.get()}")
    comparisonCounter.set(0L)
    val dispatch = hints.flatMap(_.get[JsonName].map(_.value)).zipWithIndex.toMap
    comparisonCounter.set(0L)
    labels.foreach(dispatch.get)
    requireCondition(comparisonCounter.get() == 0L,
      s"careful comparison control exceeded zero: ${comparisonCounter.get()}")

    FieldVisitCounter.reset()
    Json.readDocument(Blob(metricJson)).fold(throw _, identity)
    Json.readDocument(Blob(metricJson)).fold(throw _, identity)
    val naiveVisits = FieldVisitCounter.get()
    requireCondition(naiveVisits == AlternativeCount.toLong * 2L,
      s"field-visit counter dead: expected=${AlternativeCount * 2} actual=$naiveVisits")
    FieldVisitCounter.reset()
    Json.readDocument(Blob(metricJson)).fold(throw _, identity)
    requireCondition(FieldVisitCounter.get() == AlternativeCount.toLong,
      s"careful visit control expected=$AlternativeCount actual=${FieldVisitCounter.get()}")
    println(s"control_naive_comparisons=$expectedComparisons control_naive_field_visits=$naiveVisits")
    println(s"control_careful_comparisons=0 control_careful_field_visits=$AlternativeCount")
  }

  private def runFunctional(codec: com.github.plokhotnyuk.jsoniter_scala.core.JsonCodec[WideUnion]): Unit = {
    requireCondition(
      decode(codec, "{\"tag0\":null,\"tag1\":\"ok\",\"tag2\":null}") == Known(1, "ok"),
      "known alternative with surrounding nulls did not decode")
    requireCondition(
      decode(codec, "{\"tag0\":null,\"mystery\":{\"x\":1},\"tag2\":null}") ==
        Unknown(Document.obj("mystery" -> Document.obj("x" -> Document.fromInt(1)))),
      "unknown alternative was not preserved as a tagged document")
    expectFailure(decode(codec, "{\"tag1\":\"one\",\"tag2\":\"two\"}"),
      "multiple non-null alternatives must fail")
    expectFailure(decode(codec, "{\"tag1\":null,\"tag2\":null}"),
      "all-null union must fail")
    val strict = Json.jsoniter.withHintMask(HintMask.allAllowed).fromSchema(schema(new AtomicLong(0L)))
    expectFailure(decode(strict, "{\"tag0\":null,\"tag1\":\"ok\"}"),
      "strict tagged-union behavior changed")
  }

  private def execute(): String = {
    runControls()
    val counter = new AtomicLong(0L)
    val codec = Json.jsoniter.withHintMask(HintMask.allAllowed).withLenientTaggedUnionDecoding.fromSchema(schema(counter))
    counter.set(0L)
    runFunctional(codec)
    counter.set(0L)
    FieldVisitCounter.reset()
    requireCondition(decode(codec, metricJson) == Known(AlternativeCount - 1, "selected"),
      "wide union decoded to the wrong alternative")
    val comparisons = counter.get()
    val visits = FieldVisitCounter.get()
    requireCondition(visits >= AlternativeCount, s"candidate field-visit count was impossible: $visits")
    val repeatedVisitPenalty = math.max(0L, visits - AlternativeCount.toLong) * AlternativeCount.toLong
    val score = comparisons + repeatedVisitPenalty
    println(s"candidate_comparisons=$comparisons candidate_field_visits=$visits score=$score threshold=$Threshold")
    if (score > Threshold) "FAIL(regressed)" else "PASS(efficient)"
  }

  def main(args: Array[String]): Unit = {
    val verdict = try execute() catch {
      case error: Throwable =>
        val message = Option(error.getMessage).getOrElse("").replaceAll("\\s+", " ").trim
        println(s"note=${error.getClass.getName}: $message")
        "FAIL(correctness)"
    }
    println(verdict)
  }
}
