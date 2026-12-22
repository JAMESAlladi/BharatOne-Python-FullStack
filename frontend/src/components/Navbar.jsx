/**
 * BharatOne - Navigation Component
 *
 * Responsive desktop and mobile navigation.
 */

import { useState } from "react";

import {
  Link,
  NavLink,
  useNavigate,
} from "react-router-dom";

import {
  Menu,
  X,
  Search,
  ShoppingCart,
  UserRound,
  Bot,
  Globe,
} from "lucide-react";


// =====================================
// NAVIGATION LINKS
// =====================================

const navigationLinks = [
  { name: "Home", path: "/" },
  { name: "Shopping", path: "/shopping" },
  { name: "Food", path: "/food" },
  { name: "Grocery", path: "/grocery" },
  { name: "Jobs", path: "/jobs" },
  { name: "Hotels", path: "/hotels" },
  { name: "Healthcare", path: "/healthcare" },
  { name: "Wallet", path: "/wallet" },
];


// =====================================
// NAVBAR COMPONENT
// =====================================

function Navbar() {

  const [mobileMenuOpen, setMobileMenuOpen] =
    useState(false);

  const [searchQuery, setSearchQuery] =
    useState("");

  const navigate = useNavigate();


  // Search handler
  function handleSearch(event) {
    event.preventDefault();

    const query = searchQuery.trim();

    if (query) {
      navigate(
        `/shopping?q=${encodeURIComponent(query)}`
      );

      setSearchQuery("");
      setMobileMenuOpen(false);
    }
  }


  // Active navigation styling
  function getLinkClass({ isActive }) {
    return isActive
      ? "text-indigo-600 font-semibold"
      : "text-slate-600 hover:text-indigo-600";
  }


  return (

    <header className="sticky top-0 z-50 bg-white shadow-sm">

      {/* Top Information Bar */}

      <div className="bg-slate-900 text-white text-sm">

        <div className="bharat-container flex justify-between items-center py-2">

          <span>
            BharatOne — Digital Services Platform
          </span>

          <div className="hidden sm:flex items-center gap-2">
            <Globe size={16} />
            <span>India | English</span>
          </div>

        </div>

      </div>


      {/* Main Navigation */}

      <div className="bharat-container">

        <div className="flex items-center justify-between gap-6 py-4">

          {/* Brand Logo */}

          <Link
            to="/"
            className="text-2xl font-bold shrink-0"
          >
            <span className="text-indigo-600">
              Bharat
            </span>

            <span className="text-orange-500">
              One
            </span>
          </Link>


          {/* Desktop Search */}

          <form
            onSubmit={handleSearch}
            className="hidden md:flex flex-1 max-w-xl items-center bg-slate-100 rounded-lg px-4"
          >

            <input
              type="search"
              aria-label="Search products"
              placeholder="Search products and services..."
              value={searchQuery}
              onChange={(event) =>
                setSearchQuery(event.target.value)
              }
              className="w-full bg-transparent py-3 outline-none"
            />

            <button
              type="submit"
              aria-label="Submit search"
              className="text-slate-500 hover:text-indigo-600"
            >
              <Search size={22} />
            </button>

          </form>


          {/* Action Icons */}

          <div className="flex items-center gap-4">

            <Link
              to="/ai-assistant"
              aria-label="AI Assistant"
              title="AI Assistant"
              className="text-indigo-600"
            >
              <Bot size={25} />
            </Link>

            <Link
              to="/shopping"
              aria-label="Shopping"
              title="Shopping"
              className="text-slate-700 hover:text-indigo-600"
            >
              <ShoppingCart size={24} />
            </Link>

            <Link
              to="/dashboard"
              aria-label="User dashboard"
              title="User Dashboard"
              className="text-slate-700 hover:text-indigo-600"
            >
              <UserRound size={24} />
            </Link>


            {/* Mobile Menu Button */}

            <button
              type="button"
              aria-label={
                mobileMenuOpen
                  ? "Close menu"
                  : "Open menu"
              }
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-navigation"
              onClick={() =>
                setMobileMenuOpen(!mobileMenuOpen)
              }
              className="lg:hidden"
            >
              {mobileMenuOpen
                ? <X size={26} />
                : <Menu size={26} />
              }
            </button>

          </div>

        </div>


        {/* Desktop Navigation Links */}

        <nav
          aria-label="Main navigation"
          className="hidden lg:flex items-center justify-center gap-7 border-t border-slate-100 py-4"
        >

          {navigationLinks.map((item) => (

            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === "/"}
              className={getLinkClass}
            >
              {item.name}
            </NavLink>

          ))}

        </nav>


        {/* Mobile Navigation */}

        {mobileMenuOpen && (

          <nav
            id="mobile-navigation"
            aria-label="Mobile navigation"
            className="lg:hidden border-t border-slate-200 py-4"
          >

            <form
              onSubmit={handleSearch}
              className="flex items-center bg-slate-100 rounded-lg px-3 mb-4"
            >

              <input
                type="search"
                aria-label="Search products on mobile"
                placeholder="Search BharatOne..."
                value={searchQuery}
                onChange={(event) =>
                  setSearchQuery(event.target.value)
                }
                className="w-full bg-transparent py-3 outline-none"
              />

              <button
                type="submit"
                aria-label="Submit mobile search"
              >
                <Search size={20} />
              </button>

            </form>

            <div className="flex flex-col gap-4">

              {navigationLinks.map((item) => (

                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === "/"}
                  className={getLinkClass}
                  onClick={() =>
                    setMobileMenuOpen(false)
                  }
                >
                  {item.name}
                </NavLink>

              ))}

              <Link
                to="/support"
                onClick={() =>
                  setMobileMenuOpen(false)
                }
                className="text-slate-600"
              >
                Customer Support
              </Link>

            </div>

          </nav>

        )}

      </div>

    </header>

  );
}

export default Navbar;
