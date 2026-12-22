/**
 * BharatOne - Main React Application
 *
 * Central routing and application layout.
 */

import { Routes, Route, Link } from "react-router-dom";

import {
  ShoppingCart,
  Utensils,
  ShoppingBasket,
  Briefcase,
  Wallet,
  Hotel,
  HeartPulse,
  Bot,
  LayoutDashboard,
  Headphones,
} from "lucide-react";

import Navbar from "./components/Navbar.jsx";
import Footer from "./components/Footer.jsx";
import Home from "./pages/Home.jsx";


// =====================================
// REUSABLE SERVICE PAGE
// =====================================

function ServicePage({ title, description, icon: Icon }) {
  return (
    <section className="min-h-[70vh] flex items-center justify-center p-6">

      <div className="max-w-xl w-full text-center bg-white rounded-2xl shadow-lg p-10">

        <Icon
          size={64}
          className="mx-auto mb-6 text-indigo-600"
        />

        <h1 className="text-3xl font-bold text-slate-900 mb-4">
          {title}
        </h1>

        <p className="text-slate-600 mb-6">
          {description}
        </p>

        <span className="inline-block bg-amber-100 text-amber-800 px-4 py-2 rounded-full">
          Under Development
        </span>

        <div className="mt-8">
          <Link
            to="/"
            className="text-indigo-600 font-semibold hover:underline"
          >
            Return to Home
          </Link>
        </div>

      </div>

    </section>
  );
}


// =====================================
// DIGITAL SERVICE CONFIGURATION
// =====================================

const services = [
  {
    path: "/shopping",
    title: "BharatOne Shopping",
    description: "Discover products and shop online.",
    icon: ShoppingCart,
  },
  {
    path: "/food",
    title: "Food Delivery",
    description: "Order food from your favourite restaurants.",
    icon: Utensils,
  },
  {
    path: "/grocery",
    title: "Grocery Delivery",
    description: "Shop for groceries and daily essentials.",
    icon: ShoppingBasket,
  },
  {
    path: "/jobs",
    title: "Job Portal",
    description: "Explore career opportunities across India.",
    icon: Briefcase,
  },
  {
    path: "/wallet",
    title: "Digital Wallet",
    description: "Manage simulated digital transactions.",
    icon: Wallet,
  },
  {
    path: "/hotels",
    title: "Hotel Booking",
    description: "Discover hotels and accommodation.",
    icon: Hotel,
  },
  {
    path: "/healthcare",
    title: "Healthcare",
    description: "Discover doctors and appointment services.",
    icon: HeartPulse,
  },
  {
    path: "/ai-assistant",
    title: "AI Assistant",
    description: "Explore intelligent digital assistance.",
    icon: Bot,
  },
  {
    path: "/dashboard",
    title: "Dashboard",
    description: "Preview the planned management dashboard.",
    icon: LayoutDashboard,
  },
  {
    path: "/support",
    title: "Customer Support",
    description: "Get help with BharatOne services.",
    icon: Headphones,
  },
];


// =====================================
// PAGE NOT FOUND
// =====================================

function NotFound() {
  return (
    <section className="min-h-[70vh] flex flex-col items-center justify-center">

      <h1 className="text-7xl font-bold text-indigo-600">
        404
      </h1>

      <h2 className="text-2xl font-semibold mt-4">
        Page Not Found
      </h2>

      <p className="text-slate-500 mt-2">
        The requested page does not exist.
      </p>

      <Link
        to="/"
        className="mt-6 bg-indigo-600 text-white px-6 py-3 rounded-lg"
      >
        Back to Home
      </Link>

    </section>
  );
}


// =====================================
// MAIN APPLICATION
// =====================================

function App() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-50">

      <Navbar />

      <main className="flex-grow">

        <Routes>

          <Route path="/" element={<Home />} />

          {services.map((service) => (
            <Route
              key={service.path}
              path={service.path}
              element={
                <ServicePage
                  title={service.title}
                  description={service.description}
                  icon={service.icon}
                />
              }
            />
          ))}

          <Route path="*" element={<NotFound />} />

        </Routes>

      </main>

      <Footer />

    </div>
  );
}

export default App;
