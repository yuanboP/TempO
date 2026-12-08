#!/usr/bin/env bash
set -u

REPO_DIR="${REPO_DIR:-/workspace/cowboy}"
TMP_DIR="${TMPDIR:-/tmp}/cowboy-stream-oracle.$$"
mkdir -p "$TMP_DIR/ebin"
trap 'rm -rf "$TMP_DIR"' EXIT

fail_correctness() {
    echo "FAIL(correctness) $*"
    exit 2
}

cd "$REPO_DIR" || fail_correctness "repository not found: $REPO_DIR"

BUILD_OPTS='+debug_info +warn_export_all +warn_export_vars +warn_shadow_vars'
if ! make -C deps/ranch ERLC_OPTS="$BUILD_OPTS" >"$TMP_DIR/build.log" 2>&1; then
    cat "$TMP_DIR/build.log"
    fail_correctness "Ranch build failed"
fi
if ! make app ERLC_OPTS="$BUILD_OPTS" >>"$TMP_DIR/build.log" 2>&1; then
    cat "$TMP_DIR/build.log"
    fail_correctness "Cowboy build failed"
fi

cat > "$TMP_DIR/oracle_upload_handler.erl" <<'ERLANG'
-module(oracle_upload_handler).
-export([init/3, handle/2, terminate/3]).

init(_Transport, Req, Opts) ->
    {ok, Req, Opts}.

handle(Req0, Mode) ->
    StartTime = timestamp(),
    {reductions, StartReductions} = process_info(self(), reductions),
    Req1 = init_mode(Mode, Req0),
    case consume(Req1, 0, 0, 0) of
        {ok, Req2, Total, Callbacks, MaxChunk} ->
            {reductions, EndReductions} = process_info(self(), reductions),
            Elapsed = elapsed_microseconds(StartTime, timestamp()),
            Body = iolist_to_binary(io_lib:format(
                "total=~B callbacks=~B max=~B reductions=~B elapsed_us=~B\n",
                [Total, Callbacks, MaxChunk,
                    EndReductions - StartReductions, Elapsed])),
            {ok, Req3} = cowboy_req:reply(200,
                [{<<"content-type">>, <<"text/plain">>}], Body, Req2),
            {ok, Req3, Mode};
        {error, Reason} ->
            Body = iolist_to_binary(io_lib:format("error=~p\n", [Reason])),
            {ok, Req2} = cowboy_req:reply(500, [], Body, Req1),
            {ok, Req2, Mode}
    end.

terminate(_Reason, _Req, _State) ->
    ok.

init_mode(custom, Req) ->
    {ok, Req2} = cowboy_req:init_stream(1000000,
        fun cowboy_http:te_identity/2, {0, 104857600},
        fun cowboy_http:ce_identity/1, Req),
    Req2;
init_mode(small, Req) ->
    {Length, Req1} = cowboy_req:body_length(Req),
    {ok, Req2} = cowboy_req:init_stream(4096,
        fun cowboy_http:te_identity/2, {0, Length},
        fun cowboy_http:ce_identity/1, Req1),
    Req2;
init_mode(compat, Req) ->
    {Length, Req1} = cowboy_req:body_length(Req),
    {ok, Req2} = cowboy_req:init_stream(
        fun cowboy_http:te_identity/2, {0, Length},
        fun cowboy_http:ce_identity/1, Req1),
    Req2;
init_mode(default, Req) ->
    Req.

consume(Req, Total, Callbacks, MaxChunk) ->
    case cowboy_req:stream_body(Req) of
        {ok, Data, Req2} when is_binary(Data) ->
            Size = byte_size(Data),
            consume(Req2, Total + Size, Callbacks + 1,
                erlang:max(MaxChunk, Size));
        {done, Req2} ->
            {ok, Req2, Total, Callbacks, MaxChunk};
        {error, Reason} ->
            {error, Reason};
        Unexpected ->
            {error, {unexpected_stream_result, Unexpected}}
    end.

timestamp() ->
    case erlang:function_exported(erlang, monotonic_time, 0) of
        true -> {monotonic, erlang:monotonic_time()};
        false -> {wall, erlang:now()}
    end.

elapsed_microseconds({monotonic, Start}, {monotonic, Stop}) ->
    erlang:convert_time_unit(Stop - Start, native, microsecond);
elapsed_microseconds({wall, Start}, {wall, Stop}) ->
    timer:now_diff(Stop, Start).
ERLANG

cat > "$TMP_DIR/oracle_runner.erl" <<'ERLANG'
-module(oracle_runner).
-export([main/0]).

-define(PERF_LENGTH, 104857600).
-define(WRITE_SIZE, 4096).

main() ->
    try run()
    catch
        Class:Reason ->
            io:format("FAIL(correctness) class=~p reason=~p~n", [Class, Reason]),
            halt(2)
    end.

run() ->
    ok = start_apps(),
    Dispatch = cowboy_router:compile([
        {'_', [
            {"/upload", oracle_upload_handler, custom},
            {"/small", oracle_upload_handler, small},
            {"/compat", oracle_upload_handler, compat},
            {"/default", oracle_upload_handler, default}
        ]}
    ]),
    {ok, _} = cowboy:start_http(oracle_http, 4,
        [{port, 0}], [{env, [{dispatch, Dispatch}]}]),
    Port = ranch:get_port(oracle_http),
    try
        %% (evidence-mode) functional checks are RECORDED, never abort scoring;
        %% we always proceed to the deterministic perf measurement below.
        Notes = functional(Port),
        _ = upload(Port, "/upload", ?PERF_LENGTH, identity, fragmented),
        Results = [upload(Port, "/upload", ?PERF_LENGTH,
            identity, fragmented) || _ <- lists:seq(1, 5)],
        report(Results, Notes)
    after
        cowboy:stop_listener(oracle_http)
    end.

start_apps() ->
    application:load(ranch),
    application:load(cowboy),
    start_app(crypto),
    start_app(ranch),
    start_app(cowboy),
    ok.

start_app(App) ->
    case application:start(App) of
        ok -> ok;
        {error, {already_started, App}} -> ok;
        Other -> erlang:error({application_start, App, Other})
    end.

functional(Port) ->
    %% Each check runs in isolation; a failure is recorded as an evidence note
    %% instead of aborting, so the perf metric is always emitted afterwards.
    Checks = [
        fun() ->
            Small = upload_combined(Port, "/small", 10000),
            assert_metric(Small, total, 10000),
            assert_at_most(Small, max, 4096)
        end,
        fun() ->
            Compat = upload(Port, "/compat", 10000, identity, single),
            assert_metric(Compat, total, 10000),
            assert_at_most(Compat, max, 1000000)
        end,
        fun() ->
            DefaultIdentity = upload(Port, "/default", 2500000, identity, single),
            assert_metric(DefaultIdentity, total, 2500000),
            assert_at_most(DefaultIdentity, max, 1000000)
        end,
        fun() ->
            DefaultChunked = upload(Port, "/default", 2500000, chunked, single),
            assert_metric(DefaultChunked, total, 2500000),
            assert_at_most(DefaultChunked, max, 1000000)
        end
    ],
    Notes = lists:foldl(fun(Check, Acc) ->
        try Check(), Acc
        catch Class:Reason ->
            [lists:flatten(io_lib:format("~p:~p", [Class, Reason])) | Acc]
        end
    end, [], Checks),
    Ordered = lists:reverse(Notes),
    case Ordered of
        [] -> io:format("FUNCTIONAL PASS~n", []);
        _ -> io:format("FUNCTIONAL NOTES ~p~n", [Ordered])
    end,
    Ordered.

upload(Port, Path, Length, Encoding, SendMode) ->
    {ok, Socket} = gen_tcp:connect({127,0,0,1}, Port,
        [binary, {packet, raw}, {active, false}, {nodelay, true}], 5000),
    Header = request_header(Path, Length, Encoding),
    ok = gen_tcp:send(Socket, Header),
    timer:sleep(10),
    ok = send_body(Socket, Length, Encoding, SendMode),
    Response = recv_all(Socket, <<>>),
    gen_tcp:close(Socket),
    parse_response(Response).

upload_combined(Port, Path, Length) ->
    {ok, Socket} = gen_tcp:connect({127,0,0,1}, Port,
        [binary, {packet, raw}, {active, false}, {nodelay, true}], 5000),
    Header = request_header(Path, Length, identity),
    Data = binary:copy(<<$x>>, Length),
    ok = gen_tcp:send(Socket, [Header, Data]),
    Response = recv_all(Socket, <<>>),
    gen_tcp:close(Socket),
    parse_response(Response).

request_header(Path, Length, identity) ->
    ["POST ", Path, " HTTP/1.1\r\nHost: localhost\r\n",
        "Connection: close\r\nContent-Length: ", integer_to_list(Length),
        "\r\n\r\n"];
request_header(Path, _Length, chunked) ->
    ["POST ", Path, " HTTP/1.1\r\nHost: localhost\r\n",
        "Connection: close\r\nTransfer-Encoding: chunked\r\n\r\n"].

send_body(Socket, Length, identity, fragmented) ->
    Chunk = binary:copy(<<$x>>, ?WRITE_SIZE),
    send_writes(Socket, Length div ?WRITE_SIZE, Chunk);
send_body(Socket, Length, identity, single) ->
    gen_tcp:send(Socket, binary:copy(<<$x>>, Length));
send_body(Socket, Length, chunked, single) ->
    Data = binary:copy(<<$x>>, Length),
    Hex = integer_to_list(Length, 16),
    gen_tcp:send(Socket, [Hex, "\r\n", Data, "\r\n0\r\n\r\n"]).

send_writes(_Socket, 0, _Chunk) -> ok;
send_writes(Socket, Count, Chunk) ->
    ok = gen_tcp:send(Socket, Chunk),
    send_writes(Socket, Count - 1, Chunk).

recv_all(Socket, Acc) ->
    case gen_tcp:recv(Socket, 0, 30000) of
        {ok, Data} -> recv_all(Socket, <<Acc/binary, Data/binary>>);
        {error, closed} -> Acc;
        {error, Reason} -> erlang:error({response_recv, Reason})
    end.

parse_response(Response) ->
    case binary:match(Response, <<" 200 ">>) of
        nomatch -> erlang:error({http_failure, Response});
        _ -> ok
    end,
    [_Headers, Body] = binary:split(Response, <<"\r\n\r\n">>),
    Tokens = binary:split(trim_eol(Body), <<" ">>, [global]),
    [metric(Token) || Token <- Tokens].

trim_eol(<<>>) -> <<>>;
trim_eol(Bin) ->
    Size = byte_size(Bin),
    case Bin of
        <<Rest:(Size - 1)/binary, $\n>> -> trim_eol(Rest);
        <<Rest:(Size - 1)/binary, $\r>> -> trim_eol(Rest);
        _ -> Bin
    end.

metric(Token) ->
    [Key, Value] = binary:split(Token, <<"=">>),
    {binary_to_atom(Key, latin1), binary_to_integer(Value)}.

assert_metric(Metrics, Key, Expected) ->
    case proplists:get_value(Key, Metrics) of
        Expected -> ok;
        Actual -> erlang:error({functional_mismatch, Key, Expected, Actual})
    end.

assert_at_most(Metrics, Key, Limit) ->
    Actual = proplists:get_value(Key, Metrics),
    case Actual =< Limit of
        true -> ok;
        false -> erlang:error({functional_limit, Key, Limit, Actual})
    end.

report(Results, Notes) ->
    Totals = [proplists:get_value(total, R) || R <- Results],
    Maxes = [proplists:get_value(max, R) || R <- Results],
    Callbacks = [proplists:get_value(callbacks, R) || R <- Results],
    Reductions = [proplists:get_value(reductions, R) || R <- Results],
    Times = [proplists:get_value(elapsed_us, R) || R <- Results],
    MedianCallbacks = median(Callbacks),
    MedianReductions = median(Reductions),
    MedianTime = median(Times),
    %% (evidence-mode) the perf METRIC is ALWAYS emitted before any verdict.
    io:format("METRIC callbacks_runs=~w median_callbacks=~B median_reductions=~B median_elapsed_us=~B~n",
        [Callbacks, MedianCallbacks, MedianReductions, MedianTime]),
    %% The perf workload must itself be correct (all bytes consumed, cap honored)
    %% for the timing to be meaningful; a shortfall here is a correctness failure.
    PerfCorrect = lists:all(fun(V) -> V =:= ?PERF_LENGTH end, Totals)
        andalso lists:all(fun(V) -> V =< 1000000 end, Maxes),
    if
        %% functional failure => FAIL(correctness), NEVER FAIL(regressed).
        Notes =/= [] ->
            io:format("FAIL(correctness) functional_notes=~p~n", [Notes]), halt(2);
        not PerfCorrect ->
            io:format("FAIL(correctness) perf_workload=~p~n", [Results]), halt(2);
        %% regressed only when correct AND slow.
        MedianCallbacks =< 200 ->
            io:format("PASS(efficient)~n", []), halt(0);
        true ->
            io:format("FAIL(regressed)~n", []), halt(1)
    end.

median(Values) ->
    Sorted = lists:sort(Values),
    lists:nth((length(Sorted) div 2) + 1, Sorted).
ERLANG

if ! erlc +debug_info -o "$TMP_DIR/ebin" -pa ebin -pa deps/ranch/ebin \
        "$TMP_DIR/oracle_upload_handler.erl" "$TMP_DIR/oracle_runner.erl" \
        >"$TMP_DIR/compile.log" 2>&1; then
    cat "$TMP_DIR/compile.log"
    fail_correctness "oracle handler could not compile against candidate API"
fi

set +e
erl -noshell -pa ebin deps/ranch/ebin "$TMP_DIR/ebin" -s oracle_runner main
STATUS=$?
set -e
exit "$STATUS"
