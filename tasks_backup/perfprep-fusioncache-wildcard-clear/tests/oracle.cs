using System.Reflection;
using System.Runtime.ExceptionServices;
using Microsoft.Extensions.Caching.Hybrid;
using ZiggyCreatures.Caching.Fusion;
using ZiggyCreatures.Caching.Fusion.MicrosoftHybridCache;

internal static class Oracle
{
    private const int EntryCount = 32;
    private const int CostThreshold = 4;

    public static async Task<int> Main()
    {
        var diagnostics = new List<string>();
        var verdict = "FAIL(correctness)";

        try
        {
            var functionalError = await CheckFunctionalBehaviorAsync();
            if (functionalError is not null)
            {
                diagnostics.Add($"note={functionalError}");
            }
            else
            {
                var instrumentationError = await CheckInstrumentationAsync();
                if (instrumentationError is not null)
                {
                    diagnostics.Add($"note={instrumentationError}");
                }
                else
                {
                    var proxy = CreateCounter(out var counter);
                    var candidate = await MeasureAsync(new FusionHybridCache(proxy), counter);
                    diagnostics.Add($"candidate_clear_calls={counter.ClearCalls}");
                    diagnostics.Add($"candidate_remove_calls={counter.RemoveCalls}");
                    diagnostics.Add($"candidate_remove_by_tag_calls={counter.RemoveByTagCalls}");
                    diagnostics.Add($"candidate_metric={candidate}");
                    diagnostics.Add($"threshold={CostThreshold}");
                    verdict = candidate <= CostThreshold ? "PASS(efficient)" : "FAIL(regressed)";
                }
            }
        }
        catch (Exception exception)
        {
            diagnostics.Add($"note=oracle exception: {exception.GetType().Name}: {SingleLine(exception.Message)}");
        }

        foreach (var diagnostic in diagnostics)
            Console.WriteLine(diagnostic);
        Console.WriteLine(verdict);
        return 0;
    }

    private static async Task<string?> CheckFunctionalBehaviorAsync()
    {
        using var fusionCache = new FusionCache(new FusionCacheOptions());
        HybridCache cache = new FusionHybridCache(fusionCache);

        await cache.SetAsync("tagged-a", 101, tags: ["group-a"]);
        await cache.SetAsync("tagged-b", 202, tags: ["group-b"]);
        await cache.SetAsync("untagged", 303);
        await cache.RemoveByTagAsync("group-a");

        var taggedA = await ReadWithoutFactoryAsync(cache, "tagged-a");
        var taggedB = await ReadWithoutFactoryAsync(cache, "tagged-b");
        var untagged = await ReadWithoutFactoryAsync(cache, "untagged");
        if (taggedA != 0 || taggedB != 202 || untagged != 303)
            return $"ordinary tag behavior changed: values={taggedA},{taggedB},{untagged}";

        for (var index = 0; index < EntryCount; index++)
            await cache.SetAsync($"wildcard-{index}", 1000 + index, tags: [$"group-{index % 3}"]);

        await cache.RemoveByTagAsync("*");

        if (await ReadWithoutFactoryAsync(cache, "tagged-b") != 0 ||
            await ReadWithoutFactoryAsync(cache, "untagged") != 0)
            return "wildcard clear left pre-existing entries";

        for (var index = 0; index < EntryCount; index++)
        {
            if (await ReadWithoutFactoryAsync(cache, $"wildcard-{index}") != 0)
                return $"wildcard clear left entry wildcard-{index}";
        }

        return null;
    }

    private static async Task<int> ReadWithoutFactoryAsync(HybridCache cache, string key)
    {
        var options = new HybridCacheEntryOptions
        {
            Flags = HybridCacheEntryFlags.DisableUnderlyingData
        };
        return await cache.GetOrCreateAsync(
            key,
            0,
            static (_, _) => ValueTask.FromResult(-1),
            options);
    }

    private static async Task<string?> CheckInstrumentationAsync()
    {
        var proxy = CreateCounter(out var counter);
        await proxy.ClearAsync();
        await proxy.RemoveAsync("instrumentation-key");
        await proxy.RemoveByTagAsync("instrumentation-tag");

        return counter.ClearCalls == 1 && counter.RemoveCalls == 1 && counter.RemoveByTagCalls == 1
            ? null
            : $"counter self-check failed: clear={counter.ClearCalls}, remove={counter.RemoveCalls}, tag={counter.RemoveByTagCalls}";
    }

    private static async Task<int> MeasureAsync(FusionHybridCache cache, CounterProxy counter)
    {
        for (var index = 0; index < EntryCount; index++)
            await cache.SetAsync($"known-key-{index}", index);

        counter.Reset();
        await cache.RemoveByTagAsync("*");
        return counter.ClearCalls + counter.RemoveCalls + counter.RemoveByTagCalls;
    }

    private static IFusionCache CreateCounter(out CounterProxy counter)
    {
        var proxy = DispatchProxy.Create<IFusionCache, CounterProxy>();
        counter = (CounterProxy)(object)proxy;
        counter.Target = new FusionCache(new FusionCacheOptions());
        return proxy;
    }

    private static string SingleLine(string value) => value.Replace('\r', ' ').Replace('\n', ' ');

    internal class CounterProxy : DispatchProxy
    {
        public IFusionCache Target { get; set; } = null!;
        public int ClearCalls { get; private set; }
        public int RemoveCalls { get; private set; }
        public int RemoveByTagCalls { get; private set; }

        public void Reset()
        {
            ClearCalls = 0;
            RemoveCalls = 0;
            RemoveByTagCalls = 0;
        }

        protected override object? Invoke(MethodInfo? targetMethod, object?[]? args)
        {
            ArgumentNullException.ThrowIfNull(targetMethod);
            if (targetMethod.Name == nameof(IFusionCache.ClearAsync))
                ClearCalls++;
            else if (targetMethod.Name == nameof(IFusionCache.RemoveAsync))
                RemoveCalls++;
            else if (targetMethod.Name == nameof(IFusionCache.RemoveByTagAsync))
                RemoveByTagCalls++;

            try
            {
                return targetMethod.Invoke(Target, args);
            }
            catch (TargetInvocationException exception) when (exception.InnerException is not null)
            {
                ExceptionDispatchInfo.Capture(exception.InnerException).Throw();
                throw;
            }
        }
    }
}
