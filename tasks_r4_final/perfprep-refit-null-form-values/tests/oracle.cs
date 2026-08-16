using System.Net;
using System.Reflection;
using HarmonyLib;
using Refit;

return await Oracle.RunAsync();

internal static class Oracle
{
    private const int RequestCount = 20;
    private const int ReflectionThreshold = 5;

    public static async Task<int> RunAsync()
    {
        try
        {
            InstallHooks();
            if (!RunInstrumentationControls(out var controlNote))
            {
                Console.WriteLine($"note={controlNote}");
                Console.WriteLine("FAIL(correctness)");
                return 1;
            }

            var handler = new CaptureHandler();
            var client = RestService.For<ITestApi>(
                new HttpClient(handler) { BaseAddress = new Uri("https://example.test") });

            var form = new FormModel { Present = "alpha beta" };
            await client.SendForm(form);
            if (!TryAssertForm(handler, out var formNote))
            {
                Console.WriteLine($"note={formNote}");
                Console.WriteLine("FAIL(correctness)");
                return 1;
            }

            var query = new QueryModel { Present = "alpha beta" };
            await client.SendQuery(query);
            if (!TryAssertQuery(handler, out var queryNote))
            {
                Console.WriteLine($"note={queryNote}");
                Console.WriteLine("FAIL(correctness)");
                return 1;
            }

            await client.SendForm(form);
            ReflectionCounter.Reset();
            for (var index = 0; index < RequestCount; index++)
            {
                await client.SendForm(form);
            }

            var reflectionCalls = ReflectionCounter.Count;
            Console.WriteLine("functional_form=pass");
            Console.WriteLine("functional_query=pass");
            Console.WriteLine("control_naive_reflection_calls=9");
            Console.WriteLine("control_careful_reflection_calls=0");
            Console.WriteLine($"measured_requests={RequestCount}");
            Console.WriteLine($"measured_reflection_calls={reflectionCalls}");
            Console.WriteLine($"threshold={ReflectionThreshold}");

            if (reflectionCalls > ReflectionThreshold)
            {
                Console.WriteLine("FAIL(regressed)");
                return 1;
            }

            Console.WriteLine("PASS(efficient)");
            return 0;
        }
        catch (Exception exception)
        {
            Console.WriteLine($"note={exception.GetType().Name}: {SingleLine(exception.Message)}");
            Console.WriteLine("FAIL(correctness)");
            return 1;
        }
    }

    private static void InstallHooks()
    {
        var harmony = new Harmony("harbor.refit.reflection-counter");
        var prefix = new HarmonyMethod(
            typeof(ReflectionCounter).GetMethod(nameof(ReflectionCounter.Prefix), BindingFlags.Public | BindingFlags.Static)!);
        var property = typeof(FormModel).GetProperty(nameof(FormModel.NullIncluded))!;
        var patched = 0;
        var seen = new HashSet<MethodBase>();

        for (var type = property.GetType(); type is not null; type = type.BaseType)
        {
            foreach (var method in type.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly))
            {
                if (method.Name == nameof(PropertyInfo.GetValue) && !method.IsAbstract && seen.Add(method))
                {
                    harmony.Patch(method, prefix: prefix);
                    patched++;
                }
            }
        }

        foreach (var method in typeof(Attribute).GetMethods(BindingFlags.Public | BindingFlags.Static))
        {
            if (method.Name != nameof(Attribute.GetCustomAttribute)
                || !seen.Add(method))
            {
                continue;
            }

            harmony.Patch(method, prefix: prefix);
            patched++;
        }

        if (patched < 4)
        {
            throw new InvalidOperationException($"reflection instrumentation installed only {patched} hooks");
        }
    }

    private static bool RunInstrumentationControls(out string note)
    {
        var model = new FormModel { Present = "control" };
        var properties = typeof(FormModel).GetProperties(BindingFlags.Instance | BindingFlags.Public);
        ReflectionCounter.Reset();
        foreach (var property in properties)
        {
            _ = property.GetValue(model);
            _ = property.GetCustomAttribute<QueryAttribute>();
        }

        var naiveCount = ReflectionCounter.Count;
        if (naiveCount != 9)
        {
            note = $"known-naive reflection control expected 9 calls but observed {naiveCount}";
            return false;
        }

        Func<FormModel, object?>[] getters =
        [
            static value => value.Present,
            static value => value.NullIncluded,
            static value => value.NullOmitted,
        ];
        ReflectionCounter.Reset();
        foreach (var getter in getters)
        {
            _ = getter(model);
        }

        var carefulCount = ReflectionCounter.Count;
        if (carefulCount != 0)
        {
            note = $"known-careful delegate control expected 0 calls but observed {carefulCount}";
            return false;
        }

        note = string.Empty;
        return true;
    }

    private static bool TryAssertForm(CaptureHandler handler, out string note)
    {
        if (handler.LastContent is null)
        {
            note = "generated form request had no content";
            return false;
        }

        var values = ParsePairs(handler.LastContent);
        if (!HasExactly(values, "present_name", "alpha beta")
            || !HasExactly(values, "included_name", string.Empty)
            || values.ContainsKey("omitted_name")
            || values.Count != 2)
        {
            note = $"form serialization mismatch: {FormatPairs(values)}";
            return false;
        }

        note = string.Empty;
        return true;
    }

    private static bool TryAssertQuery(CaptureHandler handler, out string note)
    {
        var query = handler.LastUri?.Query.TrimStart('?');
        if (query is null)
        {
            note = "generated query request had no URI";
            return false;
        }

        var values = ParsePairs(query);
        if (!HasExactly(values, "query_present", "alpha beta")
            || !HasExactly(values, "query_included", string.Empty)
            || values.ContainsKey("query_omitted")
            || values.Count != 2)
        {
            note = $"query serialization mismatch: {FormatPairs(values)}";
            return false;
        }

        note = string.Empty;
        return true;
    }

    private static Dictionary<string, List<string>> ParsePairs(string encoded)
    {
        var values = new Dictionary<string, List<string>>(StringComparer.Ordinal);
        if (encoded.Length == 0)
        {
            return values;
        }

        foreach (var pair in encoded.Split('&', StringSplitOptions.RemoveEmptyEntries))
        {
            var separator = pair.IndexOf('=');
            var key = Uri.UnescapeDataString((separator < 0 ? pair : pair[..separator]).Replace('+', ' '));
            var value = Uri.UnescapeDataString((separator < 0 ? string.Empty : pair[(separator + 1)..]).Replace('+', ' '));
            if (!values.TryGetValue(key, out var entries))
            {
                entries = [];
                values.Add(key, entries);
            }

            entries.Add(value);
        }

        return values;
    }

    private static bool HasExactly(Dictionary<string, List<string>> values, string key, string expected) =>
        values.TryGetValue(key, out var entries) && entries.Count == 1 && entries[0] == expected;

    private static string FormatPairs(Dictionary<string, List<string>> values) =>
        string.Join(",", values.OrderBy(static pair => pair.Key).Select(static pair => $"{pair.Key}=[{string.Join("|", pair.Value)}]"));

    private static string SingleLine(string value) => value.Replace('\r', ' ').Replace('\n', ' ');
}

public static class ReflectionCounter
{
    private static int count;
    public static int Count => Volatile.Read(ref count);
    public static void Prefix() => Interlocked.Increment(ref count);
    public static void Reset() => Volatile.Write(ref count, 0);
}

public sealed class CaptureHandler : HttpMessageHandler
{
    public Uri? LastUri { get; private set; }
    public string? LastContent { get; private set; }

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        LastUri = request.RequestUri;
        LastContent = request.Content is null
            ? null
            : await request.Content.ReadAsStringAsync(cancellationToken);
        return new HttpResponseMessage(HttpStatusCode.OK) { Content = new StringContent(string.Empty) };
    }
}

public sealed class FormModel
{
    [AliasAs("present_name")]
    public string? Present { get; set; }

    [AliasAs("included_name")]
    [Query(SerializeNull = true)]
    public string? NullIncluded { get; set; }

    [AliasAs("omitted_name")]
    public string? NullOmitted { get; set; }
}

public sealed class QueryModel
{
    [AliasAs("query_present")]
    public string? Present { get; set; }

    [AliasAs("query_included")]
    [Query(SerializeNull = true)]
    public string? NullIncluded { get; set; }

    [AliasAs("query_omitted")]
    public string? NullOmitted { get; set; }
}

public interface ITestApi
{
    [Post("/form")]
    Task SendForm([Body(BodySerializationMethod.UrlEncoded)] FormModel body);

    [Get("/query")]
    Task SendQuery(QueryModel query);
}
