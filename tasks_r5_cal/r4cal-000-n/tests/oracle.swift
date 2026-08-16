import Apollo
import ApolloAPI
import Dispatch
import Foundation

private let readableUpdateCount = 40
private let efficientLimit = 5

private enum OracleFailure: Error, CustomStringConvertible {
  case check(String)
  case timeout(String)

  var description: String {
    switch self {
    case .check(let message): return message
    case .timeout(let label): return "timeout while waiting for \(label)"
    }
  }
}

enum OracleSchemaConfiguration: SchemaConfiguration {
  static func cacheKeyInfo(for type: Object, object: ObjectData) -> CacheKeyInfo? { nil }
}

enum OracleSchema: SchemaMetadata {
  static var configuration: SchemaConfiguration.Type { OracleSchemaConfiguration.self }

  static func objectType(forTypename typename: String) -> Object? {
    guard typename == "Query" else { return nil }
    return Object(typename: "Query", implementedInterfaces: [])
  }
}

final class WatchedValueQuery: GraphQLQuery {
  static let operationName = "WatchedValue"
  static let operationDocument = OperationDocument(
    definition: OperationDefinition("query WatchedValue { value }")
  )

  struct Data: RootSelectionSet {
    typealias Schema = OracleSchema

    static let __parentType: ParentType = Object(
      typename: "Query",
      implementedInterfaces: []
    )
    static let __selections: [Selection] = [
      .field("value", Int.self),
    ]

    let __data: DataDict

    init(_dataDict: DataDict) {
      self.__data = _dataDict
    }

    init(value: Int) {
      self.__data = DataDict(
        data: ["value": AnyHashable(value)],
        fulfilledFragments: [ObjectIdentifier(Self.self)]
      )
    }

    var value: Int { __data["value"] }
  }
}

final class CountingTransport: NetworkTransport {
  private let lock = NSLock()
  private var count = 0
  private var responseValue = 0

  var sendCount: Int {
    lock.withLock { count }
  }

  func setResponseValue(_ value: Int) {
    lock.withLock { responseValue = value }
  }

  func send<Operation: GraphQLOperation>(
    operation: Operation,
    cachePolicy: CachePolicy,
    contextIdentifier: UUID?,
    context: RequestContext?,
    callbackQueue: DispatchQueue,
    completionHandler: @escaping (Result<GraphQLResult<Operation.Data>, Error>) -> Void
  ) -> Cancellable {
    let value = lock.withLock {
      count += 1
      return responseValue
    }
    let data = WatchedValueQuery.Data(value: value) as? Operation.Data
    let result = GraphQLResult<Operation.Data>(
      data: data,
      extensions: nil,
      errors: nil,
      source: .server,
      dependentKeys: ["QUERY_ROOT.value"]
    )
    callbackQueue.async {
      completionHandler(.success(result))
    }
    return EmptyCancellable()
  }
}

private final class ResultCollector {
  private let condition = NSCondition()
  private var storedValues: [Int] = []
  private var storedErrors: [String] = []

  func receive(_ result: Result<GraphQLResult<WatchedValueQuery.Data>, Error>) {
    condition.lock()
    defer {
      condition.broadcast()
      condition.unlock()
    }
    switch result {
    case .success(let graphQLResult):
      if let value = graphQLResult.data?.value {
        storedValues.append(value)
      } else {
        storedErrors.append("callback returned no data")
      }
    case .failure(let error):
      storedErrors.append(String(describing: error))
    }
  }

  func waitForValues(_ count: Int, label: String) throws {
    let deadline = Date().addingTimeInterval(5)
    condition.lock()
    defer { condition.unlock() }
    while storedValues.count < count && storedErrors.isEmpty {
      if !condition.wait(until: deadline) {
        throw OracleFailure.timeout(label)
      }
    }
    if let error = storedErrors.first {
      throw OracleFailure.check("unexpected callback failure: \(error)")
    }
  }

  var values: [Int] {
    condition.lock()
    defer { condition.unlock() }
    return storedValues
  }
}

private extension NSLock {
  func withLock<T>(_ body: () -> T) -> T {
    lock()
    defer { unlock() }
    return body()
  }
}

private func require(_ condition: @autoclosure () -> Bool, _ message: String) throws {
  if !condition() {
    throw OracleFailure.check(message)
  }
}

private func wait(
  _ semaphore: DispatchSemaphore,
  label: String,
  timeout: TimeInterval = 5
) throws {
  if semaphore.wait(timeout: .now() + timeout) == .timedOut {
    throw OracleFailure.timeout(label)
  }
}

private func publish(
  _ records: RecordSet,
  to store: ApolloStore,
  callbackQueue: DispatchQueue
) throws {
  let semaphore = DispatchSemaphore(value: 0)
  var publishError: Error?
  store.publish(records: records, callbackQueue: callbackQueue) { result in
    if case .failure(let error) = result {
      publishError = error
    }
    semaphore.signal()
  }
  try wait(semaphore, label: "store publish")
  if let publishError {
    throw publishError
  }
}

private func drain(_ store: ApolloStore, callbackQueue: DispatchQueue) throws {
  let semaphore = DispatchSemaphore(value: 0)
  store.withinReadWriteTransaction(
    { _ in () },
    callbackQueue: callbackQueue
  ) { _ in
    semaphore.signal()
  }
  try wait(semaphore, label: "store drain")
  callbackQueue.sync {}
}

private func makeClient() -> (ApolloClient, ApolloStore, CountingTransport) {
  let store = ApolloStore(cache: InMemoryNormalizedCache())
  let transport = CountingTransport()
  return (ApolloClient(networkTransport: transport, store: store), store, transport)
}

private func validatePublicAPI() throws {
  let (client, _, _) = makeClient()
  let callbackQueue = DispatchQueue(label: "oracle.api")
  let explicit = GraphQLQueryWatcher(
    client: client,
    query: WatchedValueQuery(),
    refetchOnFailedUpdates: false,
    callbackQueue: callbackQueue,
    resultHandler: { _ in }
  )
  try require(!explicit.refetchOnFailedUpdates, "watcher does not expose the disabled option")
  explicit.cancel()

  let defaulted = GraphQLQueryWatcher(
    client: client,
    query: WatchedValueQuery(),
    callbackQueue: callbackQueue,
    resultHandler: { _ in }
  )
  try require(defaulted.refetchOnFailedUpdates, "watcher option does not default to true")
  defaulted.cancel()
}

private func validateEnabledBehavior() throws {
  let (client, store, transport) = makeClient()
  let callbackQueue = DispatchQueue(label: "oracle.enabled")
  let collector = ResultCollector()
  transport.setResponseValue(0)
  let watcher = client.watch(
    query: WatchedValueQuery(),
    refetchOnFailedUpdates: true,
    callbackQueue: callbackQueue,
    resultHandler: collector.receive
  )
  defer { watcher.cancel() }

  try collector.waitForValues(1, label: "enabled initial result")
  try require(transport.sendCount == 1, "enabled watcher initial fetch count was not one")

  transport.setResponseValue(1)
  try publish(
    ["QUERY_ROOT": ["value": AnyHashable(1)]],
    to: store,
    callbackQueue: callbackQueue
  )
  try collector.waitForValues(2, label: "enabled readable update")
  try require(collector.values == [0, 1], "enabled watcher returned incorrect readable data")

  let sendsBeforeIrrelevant = transport.sendCount
  try publish(
    ["UNRELATED": ["noise": AnyHashable(1)]],
    to: store,
    callbackQueue: callbackQueue
  )
  try drain(store, callbackQueue: callbackQueue)
  try require(collector.values == [0, 1], "irrelevant store update produced a callback")
  try require(transport.sendCount == sendsBeforeIrrelevant, "irrelevant store update produced a fetch")

  transport.setResponseValue(99)
  try publish(
    ["QUERY_ROOT": ["value": AnyHashable(CacheReference("MISSING"))]],
    to: store,
    callbackQueue: callbackQueue
  )
  try collector.waitForValues(3, label: "enabled failed-update fallback")
  try require(collector.values == [0, 1, 99], "enabled fallback returned incorrect data")
  try require(transport.sendCount >= 2, "enabled failed update did not fetch")
}

private func validateDisabledBehavior() throws {
  let (client, store, transport) = makeClient()
  let callbackQueue = DispatchQueue(label: "oracle.disabled")
  let collector = ResultCollector()
  let watcher = client.watch(
    query: WatchedValueQuery(),
    refetchOnFailedUpdates: false,
    callbackQueue: callbackQueue,
    resultHandler: collector.receive
  )
  defer { watcher.cancel() }

  try collector.waitForValues(1, label: "disabled initial result")
  try require(!watcher.refetchOnFailedUpdates, "client watch did not forward the disabled option")

  try publish(
    ["QUERY_ROOT": ["value": AnyHashable(7)]],
    to: store,
    callbackQueue: callbackQueue
  )
  try collector.waitForValues(2, label: "disabled readable update")
  try require(collector.values == [0, 7], "disabled watcher returned incorrect readable data")

  let sendsBeforeFailure = transport.sendCount
  try publish(
    ["QUERY_ROOT": ["value": AnyHashable(CacheReference("MISSING"))]],
    to: store,
    callbackQueue: callbackQueue
  )
  try drain(store, callbackQueue: callbackQueue)
  try require(collector.values == [0, 7], "disabled failed update produced a callback")
  try require(
    transport.sendCount == sendsBeforeFailure,
    "disabled failed update produced a network fallback"
  )
}

private func runCounterControl(sendCount: Int) throws -> Int {
  let (client, _, transport) = makeClient()
  let callbackQueue = DispatchQueue(label: "oracle.control.\(sendCount)")
  let semaphore = DispatchSemaphore(value: 0)
  for _ in 0..<sendCount {
    client.fetch(
      query: WatchedValueQuery(),
      cachePolicy: .fetchIgnoringCacheData,
      queue: callbackQueue
    ) { _ in
      semaphore.signal()
    }
  }
  for _ in 0..<sendCount {
    try wait(semaphore, label: "counter control")
  }
  return transport.sendCount
}

private func validateCounterControls() throws {
  let carefulControl = try runCounterControl(sendCount: 1)
  let naiveControl = try runCounterControl(sendCount: readableUpdateCount + 1)
  try require(carefulControl == 1, "network counter careful control failed")
  try require(
    naiveControl == readableUpdateCount + 1,
    "network counter naive positive control failed"
  )
  try require(naiveControl > efficientLimit, "naive positive control did not cross threshold")
}

private func measureCandidate() throws -> Int {
  let (client, store, transport) = makeClient()
  let callbackQueue = DispatchQueue(label: "oracle.metric")
  let collector = ResultCollector()
  let watcher = client.watch(
    query: WatchedValueQuery(),
    refetchOnFailedUpdates: true,
    callbackQueue: callbackQueue,
    resultHandler: collector.receive
  )
  defer { watcher.cancel() }

  try collector.waitForValues(1, label: "metric initial result")
  let baselineSends = transport.sendCount

  for value in 1...readableUpdateCount {
    transport.setResponseValue(value)
    try publish(
      ["QUERY_ROOT": ["value": AnyHashable(value)]],
      to: store,
      callbackQueue: callbackQueue
    )
    try collector.waitForValues(value + 1, label: "metric readable update \(value)")
    try require(
      collector.values.last == value,
      "metric scenario returned incorrect value for readable update \(value)"
    )
  }

  transport.setResponseValue(10_000)
  try publish(
    ["QUERY_ROOT": ["value": AnyHashable(CacheReference("MISSING"))]],
    to: store,
    callbackQueue: callbackQueue
  )
  try collector.waitForValues(readableUpdateCount + 2, label: "metric failed update")
  try require(collector.values.last == 10_000, "metric failed-update fallback returned wrong data")

  return transport.sendCount - baselineSends
}

private func run() throws -> Int {
  try validatePublicAPI()
  try validateEnabledBehavior()
  try validateDisabledBehavior()
  try validateCounterControls()
  return try measureCandidate()
}

do {
  let measuredSends = try run()
  print(
    "note: metric_sends=\(measuredSends) efficient_limit=\(efficientLimit) " +
    "readable_updates=\(readableUpdateCount) failed_updates=1"
  )
  if measuredSends <= efficientLimit {
    print("PASS(efficient)")
  } else {
    print("FAIL(regressed)")
  }
} catch {
  print("note: verifier_error=\(error)")
  print("FAIL(correctness)")
}
