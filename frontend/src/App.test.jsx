import "@testing-library/jest-dom/vitest";

import {
  render,
  screen,
  fireEvent,
  within,
} from "@testing-library/react";

import {
  MemoryRouter,
  useLocation,
} from "react-router-dom";

import { describe, it, expect } from "vitest";

import App from "./App.jsx";

function LocationDisplay() {
  const location = useLocation();

  return (
    <output data-testid="location">
      {location.pathname + location.search}
    </output>
  );
}

function renderApp(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
      <LocationDisplay />
    </MemoryRouter>
  );
}

describe("BharatOne application", () => {
  it("renders the homepage", () => {
    renderApp();

    expect(
      screen.getByRole("heading", {
        name: /One India/,
        level: 1,
      })
    ).toBeInTheDocument();
  });

  it.each([
    ["/shopping", "BharatOne Shopping"],
    ["/food", "Food Delivery"],
    ["/grocery", "Grocery Delivery"],
    ["/jobs", "Job Portal"],
    ["/wallet", "Digital Wallet"],
    ["/hotels", "Hotel Booking"],
    ["/healthcare", "Healthcare"],
    ["/ai-assistant", "AI Assistant"],
    ["/dashboard", "Dashboard"],
    ["/support", "Customer Support"],
  ])("renders service page %s", (path, title) => {
    renderApp(path);

    expect(
      screen.getByRole("heading", {
        name: title,
        level: 1,
      })
    ).toBeInTheDocument();

    expect(
      screen.getByText("Under Development")
    ).toBeInTheDocument();
  });

  it("navigates to shopping", () => {
    renderApp();

    const navigation = screen.getByRole("navigation", {
      name: "Main navigation",
    });

    fireEvent.click(
      within(navigation).getByRole("link", {
        name: "Shopping",
      })
    );

    expect(
      screen.getByTestId("location")
    ).toHaveTextContent("/shopping");
  });

  it("submits a product search", () => {
    renderApp();

    fireEvent.change(
      screen.getByRole("searchbox", {
        name: "Search products",
      }),
      { target: { value: "laptop" } }
    );

    fireEvent.click(
      screen.getByRole("button", {
        name: "Submit search",
      })
    );

    expect(
      screen.getByTestId("location")
    ).toHaveTextContent("/shopping?q=laptop");
  });

  it("opens and closes the mobile menu", () => {
    renderApp();

    fireEvent.click(
      screen.getByRole("button", {
        name: "Open menu",
      })
    );

    expect(
      screen.getByRole("navigation", {
        name: "Mobile navigation",
      })
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", {
        name: "Close menu",
      })
    );

    expect(
      screen.queryByRole("navigation", {
        name: "Mobile navigation",
      })
    ).not.toBeInTheDocument();
  });

  it("renders the 404 page for an invalid route", () => {
    renderApp("/unknown-page");

    expect(
      screen.getByRole("heading", {
        name: "404",
      })
    ).toBeInTheDocument();
  });
});
