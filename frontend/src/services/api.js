/**
 * BharatOne - Centralized API Service
 *
 * Axios configuration, JWT authentication,
 * token refresh and API error handling.
 */

import axios from "axios";


// =====================================
// API CONFIGURATION
// =====================================

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "/api";


// =====================================
// IN-MEMORY TOKEN MANAGEMENT
// =====================================

let accessToken = null;
let refreshToken = null;
let refreshPromise = null;

export function setTokens(tokens) {
  accessToken = tokens.access;
  refreshToken = tokens.refresh;
}

export function clearTokens() {
  accessToken = null;
  refreshToken = null;
}

export function isAuthenticated() {
  return Boolean(accessToken);
}


// =====================================
// AXIOS CLIENT
// =====================================

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,

  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
  },
});


// Separate client for authentication requests

const authClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,

  headers: {
    "Content-Type": "application/json",
  },
});


// =====================================
// REQUEST INTERCEPTOR
// =====================================

api.interceptors.request.use(

  (config) => {

    if (accessToken) {
      config.headers.Authorization =
        `Bearer ${accessToken}`;
    }

    return config;
  },

  (error) => Promise.reject(error)

);


// =====================================
// REFRESH ACCESS TOKEN
// =====================================

async function refreshAccessToken() {

  if (!refreshToken) {
    throw new Error("Refresh token unavailable.");
  }

  if (!refreshPromise) {

    refreshPromise = authClient
      .post("/auth/token/refresh/", {
        refresh: refreshToken,
      })

      .then((response) => {

        accessToken = response.data.access;

        if (response.data.refresh) {
          refreshToken = response.data.refresh;
        }

        return accessToken;

      })

      .finally(() => {
        refreshPromise = null;
      });

  }

  return refreshPromise;
}


// =====================================
// RESPONSE INTERCEPTOR
// =====================================

api.interceptors.response.use(

  (response) => response,

  async (error) => {

    const originalRequest = error.config;

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      refreshToken
    ) {

      originalRequest._retry = true;

      try {

        const newToken =
          await refreshAccessToken();

        originalRequest.headers.Authorization =
          `Bearer ${newToken}`;

        return api(originalRequest);

      } catch (refreshError) {

        clearTokens();

        return Promise.reject(refreshError);

      }

    }

    return Promise.reject(error);

  }

);


// =====================================
// CENTRALIZED ERROR HANDLING
// =====================================

export function getErrorMessage(error) {

  if (error.code === "ECONNABORTED") {
    return "Request timed out. Please try again.";
  }

  if (!error.response) {
    return "Unable to connect to the server.";
  }

  const status = error.response.status;
  const data = error.response.data;

  switch (status) {

    case 400:
      return data?.detail || "Invalid request.";

    case 401:
      return "Authentication required.";

    case 403:
      return "You do not have permission.";

    case 404:
      return "Requested resource not found.";

    case 429:
      return "Too many requests. Try again later.";

    case 500:
      return "Internal server error.";

    case 503:
      return "Service temporarily unavailable.";

    default:
      return data?.detail || "Something went wrong.";

  }

}


// =====================================
// AUTHENTICATION SERVICES
// =====================================

export const authService = {

  async login(username, password) {

    const response = await authClient.post(
      "/auth/token/",
      {
        username,
        password,
      }
    );

    setTokens(response.data);

    return response.data;
  },


  async verifyToken() {

    if (!accessToken) {
      return false;
    }

    try {

      await authClient.post(
        "/auth/token/verify/",
        {
          token: accessToken,
        }
      );

      return true;

    } catch {

      return false;

    }

  },


  logout() {
    clearTokens();
  },

};


// =====================================
// SYSTEM HEALTH SERVICE
// =====================================

export const systemService = {

  async checkHealth() {

    const response = await api.get("/health/");

    return response.data;

  },

};


// =====================================
// GENERIC CRUD SERVICES
// =====================================

export const apiService = {

  async get(endpoint, params = {}) {

    const response = await api.get(
      endpoint,
      { params }
    );

    return response.data;
  },


  async post(endpoint, data) {

    const response = await api.post(
      endpoint,
      data
    );

    return response.data;
  },


  async put(endpoint, data) {

    const response = await api.put(
      endpoint,
      data
    );

    return response.data;
  },


  async patch(endpoint, data) {

    const response = await api.patch(
      endpoint,
      data
    );

    return response.data;
  },


  async delete(endpoint) {

    const response = await api.delete(
      endpoint
    );

    return response.data;
  },

};


export default api;
