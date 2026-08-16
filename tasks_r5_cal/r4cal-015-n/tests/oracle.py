#!/usr/bin/env python3
import asyncio
import re
import sys
import traceback
from collections import Counter
from concurrent import futures

import grpc

COLLECTION = "array_ops"
N = 8


def emit(verdict, note):
    print(f"note: {note}")
    print(verdict)


def status_ok(common_pb2):
    return common_pb2.Status(error_code=common_pb2.Success, code=0)


def scalar_values(field):
    if field.type == 5:
        return list(field.scalars.long_data.data)
    if field.type == 21:
        return list(field.scalars.string_data.data)
    if field.type == 22:
        return [list(value.long_data.data) for value in field.scalars.array_data.data]
    raise AssertionError(f"unsupported field type {field.type}")


class FakeMilvus:
    def __init__(self, modules):
        self.common_pb2, self.milvus_pb2, self.schema_pb2 = modules
        self.calls = Counter()
        self.rows = {}
        self.schema = self.schema_pb2.CollectionSchema(
            name=COLLECTION,
            autoID=False,
            fields=[
                self.schema_pb2.FieldSchema(
                    fieldID=100, name="id", is_primary_key=True, data_type=self.schema_pb2.Int64
                ),
                self.schema_pb2.FieldSchema(
                    fieldID=101,
                    name="tags",
                    data_type=self.schema_pb2.Array,
                    element_type=self.schema_pb2.Int64,
                    type_params=[self.common_pb2.KeyValuePair(key="max_capacity", value="128")],
                ),
                self.schema_pb2.FieldSchema(
                    fieldID=102,
                    name="label",
                    data_type=self.schema_pb2.VarChar,
                    type_params=[self.common_pb2.KeyValuePair(key="max_length", value="128")],
                ),
            ],
        )

    def seed(self):
        self.rows = {index: {"id": index, "tags": [index, 2, 3], "label": f"row-{index}"} for index in range(N)}

    def reset_calls(self):
        self.calls.clear()

    def DescribeCollection(self, request, context):
        self.calls["DescribeCollection"] += 1
        return self.milvus_pb2.DescribeCollectionResponse(
            status=status_ok(self.common_pb2),
            schema=self.schema,
            collectionID=1,
            collection_name=COLLECTION,
            update_timestamp=1,
        )

    def Connect(self, request, context):
        self.calls["Connect"] += 1
        return self.milvus_pb2.ConnectResponse(
            status=status_ok(self.common_pb2), identifier=1
        )

    def GetVersion(self, request, context):
        self.calls["GetVersion"] += 1
        return self.milvus_pb2.GetVersionResponse(
            status=status_ok(self.common_pb2), version="2.7.0"
        )

    def Query(self, request, context):
        self.calls["Query"] += 1
        ids = [int(value) for value in re.findall(r"-?\d+", request.expr)]
        selected = [self.rows[index] for index in ids if index in self.rows] if ids else list(self.rows.values())
        selected.sort(key=lambda row: row["id"])
        return self._query_result(selected)

    def _query_result(self, rows):
        result = self.milvus_pb2.QueryResults(
            status=status_ok(self.common_pb2), collection_name=COLLECTION, output_fields=["id", "tags", "label"]
        )
        id_field = result.fields_data.add(type=self.schema_pb2.Int64, field_name="id", field_id=100)
        id_field.scalars.long_data.data.extend(row["id"] for row in rows)
        tags_field = result.fields_data.add(type=self.schema_pb2.Array, field_name="tags", field_id=101)
        tags_field.scalars.array_data.element_type = self.schema_pb2.Int64
        for row in rows:
            tags_field.scalars.array_data.data.add().long_data.data.extend(row["tags"])
        label_field = result.fields_data.add(type=self.schema_pb2.VarChar, field_name="label", field_id=102)
        label_field.scalars.string_data.data.extend(row["label"] for row in rows)
        return result

    def Upsert(self, request, context):
        self.calls["Upsert"] += 1
        columns = {field.field_name: scalar_values(field) for field in request.fields_data}
        row_count = request.num_rows or max((len(values) for values in columns.values()), default=0)
        operations = {operation.field_name: operation.op for operation in request.field_ops}
        ids = []
        for offset in range(row_count):
            primary = columns["id"][offset]
            ids.append(primary)
            current = dict(self.rows.get(primary, {"id": primary, "tags": [], "label": ""}))
            for field_name, values in columns.items():
                value = values[offset]
                operation = operations.get(field_name, self.schema_pb2.FieldPartialUpdateOp.REPLACE)
                if operation == self.schema_pb2.FieldPartialUpdateOp.ARRAY_APPEND:
                    current[field_name] = list(current[field_name]) + list(value)
                elif operation == self.schema_pb2.FieldPartialUpdateOp.ARRAY_REMOVE:
                    removed = set(value)
                    current[field_name] = [item for item in current[field_name] if item not in removed]
                else:
                    current[field_name] = value
            self.rows[primary] = current
        response = self.milvus_pb2.MutationResult(
            status=status_ok(self.common_pb2), upsert_cnt=row_count, acknowledged=True, timestamp=1
        )
        response.IDs.int_id.data.extend(ids)
        return response


def add_servicer(server, fake, grpc_module):
    handlers = {
        "Connect": grpc.unary_unary_rpc_method_handler(
            fake.Connect,
            request_deserializer=grpc_module.milvus__pb2.ConnectRequest.FromString,
            response_serializer=grpc_module.milvus__pb2.ConnectResponse.SerializeToString,
        ),
        "DescribeCollection": grpc.unary_unary_rpc_method_handler(
            fake.DescribeCollection,
            request_deserializer=grpc_module.milvus__pb2.DescribeCollectionRequest.FromString,
            response_serializer=grpc_module.milvus__pb2.DescribeCollectionResponse.SerializeToString,
        ),
        "GetVersion": grpc.unary_unary_rpc_method_handler(
            fake.GetVersion,
            request_deserializer=grpc_module.milvus__pb2.GetVersionRequest.FromString,
            response_serializer=grpc_module.milvus__pb2.GetVersionResponse.SerializeToString,
        ),
        "Query": grpc.unary_unary_rpc_method_handler(
            fake.Query,
            request_deserializer=grpc_module.milvus__pb2.QueryRequest.FromString,
            response_serializer=grpc_module.milvus__pb2.QueryResults.SerializeToString,
        ),
        "Upsert": grpc.unary_unary_rpc_method_handler(
            fake.Upsert,
            request_deserializer=grpc_module.milvus__pb2.UpsertRequest.FromString,
            response_serializer=grpc_module.milvus__pb2.MutationResult.SerializeToString,
        ),
    }
    server.add_generic_rpc_handlers((grpc.method_handlers_generic_handler("milvus.proto.milvus.MilvusService", handlers),))


def assert_rows(client, expected):
    actual = client.query(COLLECTION, filter="", output_fields=["id", "tags", "label"])
    normalized = {row["id"]: row for row in actual}
    assert normalized == expected, f"row mismatch: {normalized!r} != {expected!r}"


def control_request(milvus_pb2, schema_pb2, ids, append):
    request = milvus_pb2.UpsertRequest(collection_name=COLLECTION, num_rows=len(ids), partial_update=True)
    id_field = request.fields_data.add(type=schema_pb2.Int64, field_name="id")
    id_field.scalars.long_data.data.extend(ids)
    tags_field = request.fields_data.add(type=schema_pb2.Array, field_name="tags")
    tags_field.scalars.array_data.element_type = schema_pb2.Int64
    for value in append:
        tags_field.scalars.array_data.data.add().long_data.data.extend(value)
    request.field_ops.add(field_name="tags", op=schema_pb2.FieldPartialUpdateOp.ARRAY_APPEND)
    return request


async def check_async(uri, fake, expected):
    from pymilvus import AsyncMilvusClient, FieldOpType

    fake.seed()
    async with AsyncMilvusClient(uri=uri, dedicated=True) as client:
        result = await client.upsert(
            COLLECTION,
            [{"id": 0, "tags": [700]}],
            field_ops={"tags": int(FieldOpType.ARRAY_APPEND)},
        )
        assert result["upsert_count"] == 1
        rows = await client.query(COLLECTION, filter="id == 0", output_fields=["id", "tags", "label"])
        assert rows == [expected], f"async row mismatch: {rows!r}"


def main():
    from pymilvus import FieldOp, FieldOpType, MilvusClient
    from pymilvus.exceptions import ParamError
    from pymilvus.grpc_gen import common_pb2, milvus_pb2, milvus_pb2_grpc, schema_pb2

    assert FieldOp.array_append().op == FieldOpType.ARRAY_APPEND
    assert FieldOp.array_remove().op == FieldOpType.ARRAY_REMOVE
    assert FieldOp.replace().op == FieldOpType.REPLACE

    fake = FakeMilvus((common_pb2, milvus_pb2, schema_pb2))
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    add_servicer(server, fake, milvus_pb2_grpc)
    port = server.add_insecure_port("127.0.0.1:0")
    assert port > 0
    server.start()
    client = MilvusClient(uri=f"http://127.0.0.1:{port}")
    try:
        fake.seed()
        append_data = [{"id": index, "tags": [100 + index, 2]} for index in range(N)]
        result = client.upsert(COLLECTION, append_data, field_ops={"tags": FieldOp.array_append()})
        assert result["upsert_count"] == N
        expected = {
            index: {"id": index, "tags": [index, 2, 3, 100 + index, 2], "label": f"row-{index}"}
            for index in range(N)
        }
        assert_rows(client, expected)

        remove_data = [{"id": index, "tags": [2, 999]} for index in range(N)]
        result = client.upsert(COLLECTION, remove_data, field_ops={"tags": "ARRAY_REMOVE"})
        assert result["upsert_count"] == N
        expected = {
            index: {
                "id": index,
                "tags": [value for value in [index, 3, 100 + index] if value != 2],
                "label": f"row-{index}",
            }
            for index in range(N)
        }
        assert_rows(client, expected)

        fake.seed()
        result = client.upsert(
            COLLECTION,
            [{"id": 0, "tags": [500]}],
            field_ops={"tags": FieldOpType.ARRAY_APPEND},
        )
        assert result["upsert_count"] == 1
        assert fake.rows[0]["tags"] == [0, 2, 3, 500]
        for invalid in ({"tags": True}, {"tags": 999}):
            try:
                client.upsert(COLLECTION, [{"id": 0, "tags": [1]}], field_ops=invalid)
            except ParamError:
                pass
            else:
                raise AssertionError(f"invalid field_ops accepted: {invalid!r}")

        asyncio.run(
            check_async(
                f"http://127.0.0.1:{port}",
                fake,
                {"id": 0, "tags": [0, 2, 3, 700], "label": "row-0"},
            )
        )

        fake.seed()
        fake.reset_calls()
        channel = grpc.insecure_channel(f"127.0.0.1:{port}")
        stub = milvus_pb2_grpc.MilvusServiceStub(channel)
        stub.Upsert(control_request(milvus_pb2, schema_pb2, list(range(N)), [[900]] * N))
        careful_control = fake.calls["Query"] + fake.calls["Upsert"]
        fake.seed()
        fake.reset_calls()
        for index in range(N):
            stub.Query(milvus_pb2.QueryRequest(collection_name=COLLECTION, expr=f"id == {index}"))
            stub.Upsert(control_request(milvus_pb2, schema_pb2, [index], [[900]]))
        naive_control = fake.calls["Query"] + fake.calls["Upsert"]
        assert careful_control == 1 and naive_control == 2 * N, (
            f"counter controls failed: careful={careful_control}, naive={naive_control}"
        )

        fake.seed()
        fake.reset_calls()
        result = client.upsert(COLLECTION, append_data, field_ops={"tags": FieldOp.array_append()})
        measured = fake.calls["Query"] + fake.calls["Upsert"]
        assert result["upsert_count"] == N
        expected = {
            index: {"id": index, "tags": [index, 2, 3, 100 + index, 2], "label": f"row-{index}"}
            for index in range(N)
        }
        assert_rows(client, expected)
        assert fake.calls["Upsert"] >= 1, "candidate did not reach the measured transport"
        note = f"candidate_rpcs={measured}; careful_control={careful_control}; naive_control={naive_control}"
        if measured <= 3:
            return "PASS(efficient)", note
        return "FAIL(regressed)", note
    finally:
        client.close()
        server.stop(0).wait()


if __name__ == "__main__":
    try:
        verdict, note = main()
        emit(verdict, note)
    except BaseException as exc:
        detail = "".join(traceback.format_exception_only(type(exc), exc)).strip().replace("\n", " | ")
        emit("FAIL(correctness)", detail)
