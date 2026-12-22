/**
 * BharatOne - Homepage
 *
 * Main landing page for the AI-powered
 * digital services platform.
 */

import { Link } from "react-router-dom";

import {
  ShoppingCart,
  Utensils,
  ShoppingBasket,
  Briefcase,
  Wallet,
  Hotel,
  HeartPulse,
  Bot,
  ShieldCheck,
  Zap,
  Globe,
  ArrowRight,
  Headphones,
  LayoutDashboard,
} from "lucide-react";


// =====================================
// DIGITAL SERVICES
// =====================================

const services = [
  {
    title: "Online Shopping",
    description: "Discover products across multiple categories.",
    path: "/shopping",
    icon: ShoppingCart,
    color: "bg-blue-100 text-blue-600",
  },
  {
    title: "Food Delivery",
    description: "Explore your favourite restaurants.",
    path: "/food",
    icon: Utensils,
    color: "bg-orange-100 text-orange-600",
  },
  {
    title: "Grocery Delivery",
    description: "Shop for groceries and daily essentials.",
    path: "/grocery",
    icon: ShoppingBasket,
    color: "bg-green-100 text-green-600",
  },
  {
    title: "Job Portal",
    description: "Discover career opportunities across India.",
    path: "/jobs",
    icon: Briefcase,
    color: "bg-purple-100 text-purple-600",
  },
  {
    title: "Digital Wallet",
    description: "Explore simulated digital transactions.",
    path: "/wallet",
    icon: Wallet,
    color: "bg-yellow-100 text-yellow-700",
  },
  {
    title: "Hotel Booking",
    description: "Discover hotels and accommodation.",
    path: "/hotels",
    icon: Hotel,
    color: "bg-pink-100 text-pink-600",
  },
  {
    title: "Healthcare",
    description: "Explore planned healthcare services.",
    path: "/healthcare",
    icon: HeartPulse,
    color: "bg-red-100 text-red-600",
  },
  {
    title: "AI Assistant",
    description: "Explore intelligent digital assistance.",
    path: "/ai-assistant",
    icon: Bot,
    color: "bg-indigo-100 text-indigo-600",
  },
  {
    title: "Dashboard",
    description: "Preview your digital services dashboard.",
    path: "/dashboard",
    icon: LayoutDashboard,
    color: "bg-cyan-100 text-cyan-600",
  },
  {
    title: "Customer Support",
    description: "Find assistance with BharatOne services.",
    path: "/support",
    icon: Headphones,
    color: "bg-teal-100 text-teal-600",
  },
];


// =====================================
// PLATFORM FEATURES
// =====================================

const features = [
  {
    title: "Security First",
    description: "Designed with secure authentication and data protection in mind.",
    icon: ShieldCheck,
  },
  {
    title: "Performance",
    description: "Designed for responsive and efficient digital experiences.",
    icon: Zap,
  },
  {
    title: "One Platform",
    description: "Multiple digital services through a unified interface.",
    icon: Globe,
  },
  {
    title: "AI Integration",
    description: "Planned intelligent recommendations and assistance.",
    icon: Bot,
  },
];


// =====================================
// REUSABLE SERVICE CARD
// =====================================

function ServiceCard({ service }) {

  const Icon = service.icon;

  return (

    <Link
      to={service.path}
      className="bharat-card group block"
    >

      <div
        className={`w-14 h-14 rounded-xl flex items-center justify-center mb-5 ${service.color}`}
      >
        <Icon size={28} />
      </div>

      <h3 className="text-xl font-bold text-slate-900 mb-2">
        {service.title}
      </h3>

      <p className="text-slate-600 mb-5">
        {service.description}
      </p>

      <div className="flex items-center gap-2 text-indigo-600 font-semibold">

        Explore Service

        <ArrowRight
          size={18}
          className="group-hover:translate-x-1 transition-transform"
        />

      </div>

    </Link>

  );
}


// =====================================
// MAIN HOMEPAGE
// =====================================

function Home() {

  return (

    <div className="fade-in">

      {/* Hero Section */}

      <section className="hero-gradient py-20 md:py-28">

        <div className="bharat-container text-center">

          <span className="inline-block bg-white/10 px-5 py-2 rounded-full mb-6">
            AI-Powered Digital Super App
          </span>

          <h1 className="text-4xl md:text-6xl font-bold leading-tight mb-6">

            One India.

            <br />

            <span className="text-orange-400">
              One Platform.
            </span>

          </h1>

          <p className="max-w-2xl mx-auto text-lg text-indigo-100 mb-8">

            Discover shopping, food delivery, jobs,
            healthcare, digital services and artificial
            intelligence — all in one platform.

          </p>

          <div className="flex flex-wrap justify-center gap-4">

            <a
              href="#services"
              className="bg-orange-500 hover:bg-orange-600 text-white font-semibold px-7 py-4 rounded-xl transition-colors"
            >
              Explore Services
            </a>

            <Link
              to="/ai-assistant"
              className="border border-white/50 hover:bg-white/10 text-white font-semibold px-7 py-4 rounded-xl flex items-center gap-2"
            >
              <Bot size={22} />

              Explore AI Assistant
            </Link>

          </div>

          <p className="mt-6 text-sm text-indigo-200">
            Open-source portfolio project under development
          </p>

        </div>

      </section>


      {/* Platform Overview */}

      <section className="bg-white border-b border-slate-200 py-10">

        <div className="bharat-container">

          <div className="grid grid-cols-2 md:grid-cols-4 gap-6 text-center">

            {[
              { value: "10", label: "Planned Service Modules" },
              { value: "1", label: "Unified Platform" },
              { value: "AI", label: "Intelligent Integration" },
              { value: "MIT", label: "Open-Source License" },
            ].map((item) => (

              <div key={item.label}>

                <h2 className="text-3xl font-bold text-indigo-600">
                  {item.value}
                </h2>

                <p className="text-slate-600 mt-2">
                  {item.label}
                </p>

              </div>

            ))}

          </div>

        </div>

      </section>


      {/* Digital Services */}

      <section
        id="services"
        className="py-20 scroll-mt-40"
      >

        <div className="bharat-container">

          <div className="text-center mb-12">

            <h2 className="text-3xl md:text-4xl font-bold text-slate-900 mb-4">
              Explore Our Digital Services
            </h2>

            <p className="text-slate-600 max-w-xl mx-auto">
              Everything you need in one connected
              digital ecosystem.
            </p>

          </div>

          <div className="service-grid">

            {services.map((service) => (

              <ServiceCard
                key={service.path}
                service={service}
              />

            ))}

          </div>

        </div>

      </section>


      {/* AI Assistant Promotion */}

      <section className="py-16">

        <div className="bharat-container">

          <div className="hero-gradient rounded-3xl p-8 md:p-14">

            <div className="grid md:grid-cols-2 gap-10 items-center">

              <div>

                <span className="text-orange-300 font-semibold">
                  ARTIFICIAL INTELLIGENCE
                </span>

                <h2 className="text-3xl md:text-4xl font-bold mt-4 mb-5">
                  Meet Your BharatOne AI Assistant
                </h2>

                <p className="text-indigo-100 mb-7">
                  Our planned AI assistant will help users
                  discover products, explore services,
                  find information and receive intelligent
                  recommendations.
                </p>

                <Link
                  to="/ai-assistant"
                  className="inline-flex items-center gap-2 bg-white text-indigo-700 font-semibold px-6 py-3 rounded-xl"
                >
                  Explore AI Assistant

                  <ArrowRight size={20} />

                </Link>

              </div>

              <div className="flex justify-center">

                <div className="bg-white/10 rounded-full p-12">

                  <Bot
                    size={120}
                    className="text-white"
                  />

                </div>

              </div>

            </div>

          </div>

        </div>

      </section>


      {/* Platform Features */}

      <section className="bg-white py-20">

        <div className="bharat-container">

          <h2 className="text-3xl md:text-4xl font-bold text-center mb-12">
            Why BharatOne?
          </h2>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-8">

            {features.map((feature) => {

              const Icon = feature.icon;

              return (

                <div
                  key={feature.title}
                  className="text-center p-6"
                >

                  <Icon
                    size={44}
                    className="mx-auto text-indigo-600 mb-5"
                  />

                  <h3 className="text-xl font-semibold mb-3">
                    {feature.title}
                  </h3>

                  <p className="text-slate-600">
                    {feature.description}
                  </p>

                </div>

              );

            })}

          </div>

        </div>

      </section>


      {/* Final Call to Action */}

      <section className="bg-indigo-50 py-16">

        <div className="bharat-container text-center">

          <h2 className="text-3xl font-bold mb-4">
            Discover the BharatOne Experience
          </h2>

          <p className="text-slate-600 mb-7">
            Explore the future of connected digital services.
          </p>

          <Link
            to="/dashboard"
            className="btn-primary"
          >
            Explore Dashboard

            <ArrowRight size={20} />

          </Link>

        </div>

      </section>

    </div>

  );

}

export default Home;
