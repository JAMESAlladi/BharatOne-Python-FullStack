import { describe, it, expect, beforeEach } from "vitest";

import {
  setTokens,
  clearTokens,
  isAuthenticated,
  getErrorMessage,
  authService,
} from "./api.js";

describe("API authentication state", () => {
  beforeEach(() => {
    clearTokens();
  });

  it("starts unauthenticated", () => {
    expect(isAuthenticated()).toBe(false);
  });

  it("stores authentication tokens", () => {
    setTokens({
      access: "test-access-token",
      refresh: "test-refresh-token",
    });

    expect(isAuthenticated()).toBe(true);
  });

  it("clears authentication tokens", () => {
    setTokens({
      access: "test-access-token",
      refresh: "test-refresh-token",
    });

    clearTokens();

    expect(isAuthenticated()).toBe(false);
  });

  it("clears local authentication on logout", () => {
    setTokens({
      access: "test-access-token",
      refresh: "test-refresh-token",
    });

    authService.logout();

    expect(isAuthenticated()).toBe(false);
  });

  it("rejects verification without a token", async () => {
    expect(await authService.verifyToken()).toBe(false);
  });
});

describe("API error handling", () => {
  it.each([
    [400, "Invalid request."],
    [401, "Authentication required."],
    [403, "You do not have permission."],
    [404, "Requested resource not found."],
    [429, "Too many requests. Try again later."],
    [500, "Internal server error."],
    [503, "Service temporarily unavailable."],
  ])("handles HTTP status %s", (status, message) => {
    expect(
      getErrorMessage({
        response: { status, data: {} },
      })
    ).toBe(message);
  });

  it("handles connection failures", () => {
    expect(getErrorMessage({})).toBe(
      "Unable to connect to the server."
    );
  });

  it("handles request timeouts", () => {
    expect(
      getErrorMessage({ code: "ECONNABORTED" })
    ).toBe("Request timed out. Please try again.");
  });

  it("returns backend validation messages", () => {
    expect(
      getErrorMessage({
        response: {
          status: 400,
          data: { detail: "Invalid product." },
        },
      })
    ).toBe("Invalid product.");
  });
});
