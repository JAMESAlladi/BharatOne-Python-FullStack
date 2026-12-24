import axios from "axios";

import {
  describe,
  it,
  expect,
  beforeEach,
  vi,
} from "vitest";

import api, {
  authService,
  apiService,
  systemService,
  setTokens,
  clearTokens,
  isAuthenticated,
} from "./api.js";

vi.mock("axios", async (importOriginal) => {
  const actual = await importOriginal();

  return {
    ...actual,
    default: {
      ...actual.default,
      create: vi.fn((config) =>
        actual.default.create(config)
      ),
    },
  };
});

const authClient = axios.create.mock.results[1].value;
const apiAdapter = vi.fn();
const authAdapter = vi.fn();

function response(config, data, status = 200) {
  return {
    config,
    data,
    status,
    statusText: status === 200 ? "OK" : "Unauthorized",
    headers: {},
  };
}

function unauthorized(config) {
  return Object.assign(new Error("Unauthorized"), {
    config,
    response: response(config, {}, 401),
  });
}

describe("API HTTP requests", () => {
  beforeEach(() => {
    clearTokens();

    apiAdapter.mockReset();
    authAdapter.mockReset();

    api.defaults.adapter = apiAdapter;
    authClient.defaults.adapter = authAdapter;
  });

  it("checks backend health", async () => {
    apiAdapter.mockImplementation(async (config) =>
      response(config, { status: "healthy" })
    );

    expect(await systemService.checkHealth()).toEqual({
      status: "healthy",
    });

    expect(apiAdapter.mock.calls[0][0].url).toBe(
      "/health/"
    );
  });

  it("stores tokens after successful login", async () => {
    authAdapter.mockImplementation(async (config) =>
      response(config, {
        access: "access-token",
        refresh: "refresh-token",
      })
    );

    await authService.login("test-user", "test-password");

    expect(isAuthenticated()).toBe(true);
    expect(authAdapter).toHaveBeenCalledTimes(1);
  });

  it("includes the bearer authentication header", async () => {
    setTokens({
      access: "access-token",
      refresh: "refresh-token",
    });

    apiAdapter.mockImplementation(async (config) =>
      response(config, { results: [] })
    );

    await apiService.get("/v1/catalog/");

    expect(
      apiAdapter.mock.calls[0][0].headers.get("Authorization")
    ).toBe("Bearer access-token");
  });

  it("refreshes an expired token and retries", async () => {
    setTokens({
      access: "expired-token",
      refresh: "refresh-token",
    });

    authAdapter.mockImplementation(async (config) =>
      response(config, { access: "new-token" })
    );

    apiAdapter
      .mockImplementationOnce(async (config) => {
        throw unauthorized(config);
      })
      .mockImplementationOnce(async (config) =>
        response(config, { success: true })
      );

    expect(
      await apiService.get("/v1/auth/profile/")
    ).toEqual({ success: true });

    expect(authAdapter).toHaveBeenCalledTimes(1);
    expect(apiAdapter).toHaveBeenCalledTimes(2);

    expect(
      apiAdapter.mock.calls[1][0].headers.get("Authorization")
    ).toBe("Bearer new-token");
  });

  it("clears tokens when refresh fails", async () => {
    setTokens({
      access: "expired-token",
      refresh: "invalid-refresh-token",
    });

    apiAdapter.mockImplementation(async (config) => {
      throw unauthorized(config);
    });

    authAdapter.mockRejectedValue(
      new Error("Refresh failed")
    );

    await expect(
      apiService.get("/v1/auth/profile/")
    ).rejects.toThrow("Refresh failed");

    expect(isAuthenticated()).toBe(false);
  });

  it("does not refresh without a refresh token", async () => {
    apiAdapter.mockImplementation(async (config) => {
      throw unauthorized(config);
    });

    await expect(
      apiService.get("/v1/auth/profile/")
    ).rejects.toThrow("Unauthorized");

    expect(authAdapter).not.toHaveBeenCalled();
  });
});
