/**
 * BharatOne - Footer Component
 *
 * Company information, service links,
 * developer profile and customer support.
 */

import { Link } from "react-router-dom";

import {
  Github,
  Linkedin,
  Globe,
  Headphones,
  Heart,
  ArrowUp,
} from "lucide-react";


// =====================================
// FOOTER LINKS
// =====================================

const serviceLinks = [
  { name: "Online Shopping", path: "/shopping" },
  { name: "Food Delivery", path: "/food" },
  { name: "Grocery Delivery", path: "/grocery" },
  { name: "Job Portal", path: "/jobs" },
  { name: "Hotel Booking", path: "/hotels" },
  { name: "Healthcare", path: "/healthcare" },
];

const quickLinks = [
  { name: "Home", path: "/" },
  { name: "Digital Wallet", path: "/wallet" },
  { name: "AI Assistant", path: "/ai-assistant" },
  { name: "Dashboard", path: "/dashboard" },
  { name: "Customer Support", path: "/support" },
];


// =====================================
// REUSABLE FOOTER LINKS
// =====================================

function FooterLinks({ title, links }) {
  return (
    <div>

      <h3 className="text-lg font-semibold text-white mb-5">
        {title}
      </h3>

      <ul className="space-y-3">

        {links.map((item) => (

          <li key={item.path}>

            <Link
              to={item.path}
              className="text-slate-400 hover:text-white transition-colors"
            >
              {item.name}
            </Link>

          </li>

        ))}

      </ul>

    </div>
  );
}


// =====================================
// MAIN FOOTER COMPONENT
// =====================================

function Footer() {

  const currentYear = new Date().getFullYear();

  function scrollToTop() {
    window.scrollTo({
      top: 0,
      behavior: "auto",
    });
  }

  return (

    <footer className="bg-slate-900 text-slate-300">

      <div className="bharat-container py-12">

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10">

          {/* Company Information */}

          <div>

            <Link
              to="/"
              className="text-3xl font-bold"
            >
              <span className="text-indigo-400">
                Bharat
              </span>

              <span className="text-orange-500">
                One
              </span>
            </Link>

            <p className="mt-4 text-slate-400 leading-relaxed">
              An AI-powered digital super app
              portfolio project designed to bring
              multiple digital services together
              on one platform.
            </p>

            <div className="flex items-center gap-2 mt-5">

              <Globe size={18} />

              <span>India | English</span>

            </div>


            {/* Developer Social Links */}

            <div className="flex items-center gap-4 mt-6">

              <a
                href="https://github.com/JAMESAlladi"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Developer GitHub profile"
                className="hover:text-white transition-colors"
              >
                <Github size={24} />
              </a>

              <a
                href="https://www.linkedin.com/in/bhavaneshnidamanuri"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Developer LinkedIn profile"
                className="hover:text-white transition-colors"
              >
                <Linkedin size={24} />
              </a>

            </div>

          </div>


          {/* Digital Services */}

          <FooterLinks
            title="Our Services"
            links={serviceLinks}
          />


          {/* Quick Navigation */}

          <FooterLinks
            title="Quick Links"
            links={quickLinks}
          />


          {/* Customer Support */}

          <div>

            <h3 className="text-lg font-semibold text-white mb-5">
              Customer Support
            </h3>

            <div className="flex items-center gap-3 mb-4">

              <Headphones
                size={28}
                className="text-indigo-400"
              />

              <span>BharatOne Help Center</span>

            </div>

            <p className="text-slate-400 mb-5">
              Explore our planned support services
              and get assistance with the platform.
            </p>

            <Link
              to="/support"
              className="btn-primary"
            >
              Contact Support
            </Link>

          </div>

        </div>


        {/* Technology Information */}

        <div className="border-t border-slate-700 mt-10 pt-8">

          <h3 className="text-white font-semibold mb-4">
            Powered By
          </h3>

          <div className="flex flex-wrap gap-3">

            {[
              "Python",
              "Django",
              "React",
              "PostgreSQL",
              "Redis",
              "FastAPI",
              "Artificial Intelligence",
            ].map((technology) => (

              <span
                key={technology}
                className="bg-slate-800 text-slate-300 px-4 py-2 rounded-lg text-sm"
              >
                {technology}
              </span>

            ))}

          </div>

        </div>


        {/* Copyright Section */}

        <div className="border-t border-slate-700 mt-8 pt-6">

          <div className="flex flex-col md:flex-row items-center justify-between gap-4">

            <p className="text-sm text-slate-400">
              © {currentYear} BharatOne.
              Open-source portfolio project.
            </p>

            <div className="flex items-center gap-2 text-sm">

              Developed with

              <Heart
                size={16}
                className="text-red-500"
                fill="currentColor"
              />

              by James Alladi

            </div>

            <button
              type="button"
              onClick={scrollToTop}
              aria-label="Scroll to top"
              className="flex items-center gap-2 bg-slate-800 hover:bg-indigo-600 px-4 py-2 rounded-lg transition-colors"
            >
              <ArrowUp size={18} />
              Back to Top
            </button>

          </div>

        </div>

      </div>

    </footer>

  );
}

export default Footer;
