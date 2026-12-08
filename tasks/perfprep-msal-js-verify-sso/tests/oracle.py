#!/usr/bin/env python3
import json
import os
import pathlib
import re
import subprocess
import sys

repo = pathlib.Path(os.environ.get("REPO_DIR", "/workspace/msal-js"))
test_file = repo / "lib/msal-browser/test/perfprep.verify-sso.oracle.spec.ts"
test_source = r'''
import { PublicClientApplication } from "../src/app/PublicClientApplication.js";
import { BrowserPerformanceClient } from "../src/telemetry/BrowserPerformanceClient.js";
import { PopupClient } from "../src/interaction_client/PopupClient.js";
import { RedirectClient } from "../src/interaction_client/RedirectClient.js";
import { INTERACTION_TYPE } from "../src/utils/BrowserConstants.js";
import { AuthenticationResult } from "../src/response/AuthenticationResult.js";

const account = {
    homeAccountId: "home",
    localAccountId: "local",
    environment: "login.microsoftonline.com",
    tenantId: "tenant",
    username: "user@example.com",
};

const resultFor = (correlationId: string): AuthenticationResult => ({
    authority: "https://login.microsoftonline.com/common",
    uniqueId: "local",
    tenantId: "tenant",
    scopes: ["openid"],
    account,
    idToken: "id-token",
    idTokenClaims: {},
    accessToken: "access-token",
    fromCache: false,
    correlationId,
    expiresOn: new Date(Date.now() + 3600000),
    tokenType: "Bearer",
});

async function makePca(enabled: boolean, telemetry: any[]) {
    const config: any = {
        auth: {
            clientId: "client-id",
            verifySSO: enabled,
            authority: "https://login.microsoftonline.com/common",
            authorityMetadata: JSON.stringify({
                authorization_endpoint: "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
                token_endpoint: "https://login.microsoftonline.com/common/oauth2/v2.0/token",
                issuer: "https://login.microsoftonline.com/{tenantid}/v2.0",
                jwks_uri: "https://login.microsoftonline.com/common/discovery/v2.0/keys",
            }),
        },
        system: { allowPlatformBroker: false },
    };
    config.telemetry = { client: new BrowserPerformanceClient(config) };
    const pca = new PublicClientApplication(config);
    pca.addPerformanceCallback((events) => {
        for (const event of events) {
            if (event.name === "ssoCapability") telemetry.push(event);
        }
    });
    await pca.initialize();
    return pca;
}

async function resolveWithClock<T>(promise: Promise<T>): Promise<{ value: T; elapsed: number }> {
    const started = Date.now();
    let done = false;
    promise.finally(() => { done = true; });
    for (let guard = 0; !done && guard < 1000; guard++) {
        await jest.advanceTimersByTimeAsync(5);
    }
    if (!done) throw new Error("interactive promise did not settle");
    return { value: await promise, elapsed: Date.now() - started };
}

describe("verify SSO capability public behavior and latency", () => {
    beforeEach(() => {
        jest.useFakeTimers({ now: 1000000 });
        window.sessionStorage.clear();
        window.localStorage.clear();
    });

    afterEach(() => {
        jest.restoreAllMocks();
        jest.useRealTimers();
        window.sessionStorage.clear();
        window.localStorage.clear();
    });

    it("runs all checks, emits outcomes, isolates failures, and measures latency", async () => {
        const telemetry: any[] = [];
        let verificationCalls = 0;
        const createElement = document.createElement.bind(document);
        jest.spyOn(document, "createElement").mockImplementation(((tagName: string, options?: ElementCreationOptions) => {
            const element = createElement(tagName, options);
            if (tagName.toLowerCase() !== "iframe") return element;

            const call = ++verificationCalls;
            const frameLocation = { href: "about:blank", hash: "", search: "" };
            Object.defineProperty(element, "contentWindow", {
                configurable: true,
                value: { location: frameLocation },
            });
            Object.defineProperty(element, "src", {
                configurable: true,
                get: () => frameLocation.href,
                set: (url: string) => {
                    const state = new URL(url).searchParams.get("state") || "";
                    setTimeout(() => {
                        const response = call % 10 === 0
                            ? `#error=interaction_required&error_description=verification_failed&state=${encodeURIComponent(state)}`
                            : `#code=verification-code&state=${encodeURIComponent(state)}`;
                        frameLocation.href = `http://localhost/${response}`;
                        frameLocation.hash = response;
                    }, 300);
                },
            });
            return element;
        }) as typeof document.createElement);
        jest.spyOn(PopupClient.prototype, "acquireToken").mockImplementation((request: any) =>
            new Promise((resolve) => setTimeout(() => resolve(resultFor(request.correlationId || "popup")), 5))
        );
        jest.spyOn(RedirectClient.prototype, "handleRedirectPromise").mockImplementation((_hash: any, request: any) =>
            new Promise((resolve) => setTimeout(() => resolve(resultFor(request.correlationId)), 5))
        );

        const disabledTelemetry: any[] = [];
        const disabled = await makePca(false, disabledTelemetry);
        const disabledRun = resolveWithClock(disabled.acquireTokenPopup({ scopes: ["openid"] }));
        await disabledRun;
        await jest.runOnlyPendingTimersAsync();
        // (evidence-mode) The disabled-path outcome is recorded as evidence rather
        // than aborting before the perf metric; a mismatch is still surfaced via the
        // strict assertions at the end (which the oracle labels FAIL(correctness)).
        const disabledVerifications = verificationCalls;
        const disabledEvents = disabledTelemetry.length;

        let summedLatencyMs = 0;
        const popupPca = await makePca(true, telemetry);
        for (let index = 0; index < 100; index++) {
            const run = await resolveWithClock(popupPca.acquireTokenPopup({
                scopes: ["openid"], correlationId: `popup-${index}`,
            }));
            expect(run.value.account.homeAccountId).toBe("home");
            summedLatencyMs += run.elapsed;
        }

        for (let index = 0; index < 100; index++) {
            const pca = await makePca(true, telemetry);
            const controller: any = (pca as any).controller;
            jest.spyOn(controller.browserStorage, "isInteractionInProgress").mockReturnValue(true);
            jest.spyOn(controller.browserStorage, "getInteractionInProgress").mockReturnValue({
                clientId: "client-id", type: INTERACTION_TYPE.SIGNIN,
            });
            jest.spyOn(controller.browserStorage, "getCachedNativeRequest").mockReturnValue(null);
            jest.spyOn(controller.browserStorage, "getCachedRequest").mockReturnValue([{
                authority: "https://login.microsoftonline.com/common",
                correlationId: `redirect-${index}`,
                scopes: ["openid"],
            }, `verifier-${index}`]);
            jest.spyOn(controller.browserStorage, "resetRequestCache").mockImplementation(() => undefined);
            const run = await resolveWithClock(pca.handleRedirectPromise(`#sample-${index}`) as Promise<AuthenticationResult>);
            expect(run.value.account.homeAccountId).toBe("home");
            summedLatencyMs += run.elapsed;
        }

        await jest.runAllTimersAsync();
        await Promise.resolve();

        // (evidence-mode) Emit the deterministic latency metric BEFORE the strict
        // behavioral-count assertions so the perf number is always recorded, even
        // when a functional count differs (which the oracle labels FAIL(correctness),
        // never FAIL(regressed)). The perf number is the authoritative signal.
        console.log("PERFPREP_METRIC " + JSON.stringify({
            summedLatencyMs,
            verificationCalls,
            telemetryEvents: telemetry.length,
            disabledVerifications,
            disabledEvents,
        }));

        expect(disabledVerifications).toBe(0);
        expect(disabledEvents).toBe(0);
        expect(verificationCalls).toBe(200);
        expect(telemetry).toHaveLength(200);
        expect(telemetry.filter((event) => event.isSsoCapable === true)).toHaveLength(180);
        expect(telemetry.filter((event) => event.isSsoCapable === false && event.success === false)).toHaveLength(20);
    }, 120000);
});
'''

def verdict(kind, detail):
    print(json.dumps({"verdict": kind, **detail}, separators=(",", ":")))

if not repo.exists():
    verdict("FAIL(correctness)", {"error": f"repository not found: {repo}"})
    sys.exit(1)

test_file.write_text(test_source)
env = os.environ.copy()
cmd = ["npm", "test", "--workspace=@azure/msal-browser", "--", "--runInBand", "--runTestsByPath", str(test_file)]
proc = subprocess.run(cmd, cwd=repo, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
output = proc.stdout
match = re.search(r"PERFPREP_METRIC\s+(\{[^\n]+\})", output)
metric_found = None
if match:
    try:
        metric_found = json.loads(match.group(1))
    except ValueError:
        metric_found = None

# A non-zero exit or a failed behavioral assertion is a correctness problem, never
# a regression. The perf number (when captured) is still surfaced as evidence.
if proc.returncode != 0 or metric_found is None:
    detail = {"exit_code": proc.returncode, "tail": output[-4000:]}
    if metric_found is not None:
        detail["metric"] = metric_found
    verdict("FAIL(correctness)", detail)
    sys.exit(1)

metric = metric_found
if metric["summedLatencyMs"] > 5000:
    verdict("FAIL(regressed)", {"metric": metric, "threshold_ms": 5000})
    sys.exit(2)
verdict("PASS(efficient)", {"metric": metric, "threshold_ms": 5000})
