import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, getHealth } from "./api";

function jsonResponse(body: unknown, status: number): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("API client", () => {
  it("parses a successful backend response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            status: "healthy",
            model_loaded: true,
            database_connected: true,
            model_version: "1.0.0",
            environment: "test",
          },
          200,
        ),
      ),
    );

    const health = await getHealth();
    expect(health.status).toBe("healthy");
    expect(health.model_version).toBe("1.0.0");
  });

  it("maps structured backend errors to ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            error: {
              code: "validation_error",
              message: "Request validation failed.",
              details: [{ loc: ["body", "v28"], msg: "Field required" }],
            },
          },
          422,
        ),
      ),
    );

    await expect(getHealth()).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      code: "validation_error",
      message: "Request validation failed.",
    } satisfies Partial<ApiError>);
  });

  it("maps network failures to a clear local error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("connection refused")));

    await expect(getHealth()).rejects.toMatchObject({
      status: 0,
      code: "network_error",
    });
  });
});