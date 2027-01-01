import assert from "node:assert/strict";
import test from "node:test";
import worker from "../src/index.js";

const env = { SYNC_GATEWAY_TOKEN: "test-gateway", ANNE_CLIENT_KEY: "test-client", ANNE_API_KEY: "test-user" };
const request = path => new Request("https://gateway.test" + path, {
  headers: { authorization: "Bearer test-gateway", "x-client-id": "browser", "x-client-key": "ignored" },
});

test("only the worker supplies the two ANNE credentials", async t => {
  const calls = t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(new URL(url).origin, "https://anne-api.oefol.at");
    assert.equal(options.redirect, "manual");
    assert.equal(options.headers.get("x-client-key"), "test-client");
    assert.equal(options.headers.get("x-api-key"), "test-user");
    assert.equal(options.headers.has("authorization"), false);
    assert.equal(options.headers.has("x-client-id"), false);
    return Response.json({ championshipEligibility: true }, { headers: { "x-client-key": "redact" } });
  });
  for (const path of ["/v1/event?perPage=5", "/v1/club", "/v1/user", "/v1/event/123/results", "/eligibility/123"]) {
    const res = await worker.fetch(request(path), env);
    assert.equal(res.status, 200);
    assert.equal(res.headers.has("x-client-key"), false);
    if (path === "/eligibility/123") {
      assert.deepEqual(await res.json(), {userId: 123, championshipEligibility: true});
    }
  }
  assert.equal(calls.mock.callCount(), 5);
});

test("upstream redirects are neither followed nor passed on", async t => {
  const calls = t.mock.method(globalThis, "fetch", () => Response.redirect("https://example.org"));
  const res = await worker.fetch(request("/v1/event"), env);
  assert.equal(res.status, 502);
  assert.equal(res.headers.has("location"), false);
  assert.equal(calls.mock.callCount(), 1);
});

test("missing credentials block ANNE requests, not private state or health", async t => {
  const calls = t.mock.method(globalThis, "fetch", () => assert.fail("unexpected request"));
  const missing = { ...env, ANNE_CLIENT_KEY: undefined };
  assert.equal((await worker.fetch(request("/v1/event"), missing)).status, 503);
  assert.equal((await worker.fetch(request("/health"), missing)).status, 200);
  for (const path of ["/v1/user", "/eligibility/1"]) {
    assert.equal((await worker.fetch(request(path), { ...env, ANNE_API_KEY: undefined })).status, 503);
  }
  assert.equal(calls.mock.callCount(), 0);
});
