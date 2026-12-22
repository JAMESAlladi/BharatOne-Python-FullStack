/**
 * BharatOne - React Application Entry Point
 *
 * Initializes the frontend application,
 * routing, state management and notifications.
 */

import React from "react";
import ReactDOM from "react-dom/client";

import { BrowserRouter } from "react-router-dom";

import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";

import { Provider } from "react-redux";
import { configureStore } from "@reduxjs/toolkit";

import { Toaster } from "react-hot-toast";

import App from "./App.jsx";
import "./index.css";


// =====================================
// REDUX STORE CONFIGURATION
// =====================================

const store = configureStore({
  reducer: {
    application: (
      state = { name: "BharatOne" }
    ) => state,
  },
});


// =====================================
// TANSTACK QUERY CONFIGURATION
// =====================================

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});


// =====================================
// REACT APPLICATION INITIALIZATION
// =====================================

ReactDOM.createRoot(
  document.getElementById("root")
).render(

  <React.StrictMode>

    <Provider store={store}>

      <QueryClientProvider client={queryClient}>

        <BrowserRouter>

          <App />

          <Toaster
            position="top-right"
            reverseOrder={false}
            toastOptions={{
              duration: 4000,
              style: {
                background: "#0f172a",
                color: "#ffffff",
                borderRadius: "10px",
                padding: "12px 16px",
              },
              success: {
                duration: 3000,
              },
              error: {
                duration: 5000,
              },
            }}
          />

        </BrowserRouter>

      </QueryClientProvider>

    </Provider>

  </React.StrictMode>
);
