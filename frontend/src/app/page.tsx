"use client";

import Link from "next/link";
import {
  Search,
  Bell,
  Building2,
  Zap,
  Shield,
  BarChart3,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[var(--background)]">
      {/* Nav */}
      <nav className="border-b border-[var(--border)] px-6 py-4">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--primary)] text-white text-sm font-bold">
              R
            </div>
            <span className="text-lg font-semibold">RFP Intelligence</span>
          </div>
          <div className="flex items-center gap-4">
            <Link
              href="/login"
              className="text-sm text-[var(--muted)] hover:text-[var(--foreground)] transition"
            >
              Log in
            </Link>
            <Link
              href="/signup"
              className="rounded-lg bg-[var(--primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--primary-hover)] transition"
            >
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="px-6 py-24 text-center">
        <div className="mx-auto max-w-3xl">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[var(--border)] px-3 py-1 text-xs text-[var(--muted)]">
            <Zap className="h-3 w-3" />
            AI-powered procurement intelligence
          </div>
          <h1 className="text-5xl font-bold tracking-tight leading-tight">
            Never miss a relevant{" "}
            <span className="text-[var(--primary)]">procurement opportunity</span>
          </h1>
          <p className="mt-6 text-lg text-[var(--muted)] leading-relaxed">
            We monitor procurement pages across thousands of large private companies,
            extract RFPs, RFQs, and sourcing events, and alert you the moment
            something matches what you sell.
          </p>
          <div className="mt-10 flex items-center justify-center gap-4">
            <Link
              href="/signup"
              className="flex items-center gap-2 rounded-lg bg-[var(--primary)] px-6 py-3 text-sm font-medium text-white hover:bg-[var(--primary-hover)] transition"
            >
              Start Free <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/dashboard"
              className="rounded-lg border border-[var(--border)] px-6 py-3 text-sm font-medium hover:bg-[var(--accent)] transition"
            >
              View Demo
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="border-t border-[var(--border)] px-6 py-20">
        <div className="mx-auto max-w-5xl">
          <h2 className="text-center text-3xl font-bold">How it works</h2>
          <p className="mt-3 text-center text-[var(--muted)]">
            From company discovery to your inbox in three steps
          </p>
          <div className="mt-14 grid gap-8 md:grid-cols-3">
            {[
              {
                icon: Search,
                title: "Discover",
                desc: "We crawl procurement and supplier pages across every major private company, detecting procurement portals, supplier registrations, and live opportunities.",
              },
              {
                icon: BarChart3,
                title: "Extract & Classify",
                desc: "AI extracts structured opportunity data — titles, deadlines, categories, geographies — and classifies each by type and relevance.",
              },
              {
                icon: Bell,
                title: "Alert",
                desc: "Get instant email alerts scored by relevance to your profile. See why it matched, the fit score, and the deadline — so you can act fast.",
              },
            ].map((f) => (
              <div
                key={f.title}
                className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-6"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--accent)]">
                  <f.icon className="h-5 w-5 text-[var(--primary)]" />
                </div>
                <h3 className="mt-4 text-lg font-semibold">{f.title}</h3>
                <p className="mt-2 text-sm text-[var(--muted)] leading-relaxed">
                  {f.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Social proof / numbers */}
      <section className="border-t border-[var(--border)] px-6 py-16 bg-[var(--card)]">
        <div className="mx-auto grid max-w-4xl gap-8 text-center md:grid-cols-4">
          {[
            { n: "10,000+", label: "Companies Monitored" },
            { n: "Daily", label: "Crawl Frequency" },
            { n: "< 2 min", label: "Alert Delivery" },
            { n: "95%+", label: "Classification Accuracy" },
          ].map((s) => (
            <div key={s.label}>
              <div className="text-3xl font-bold text-[var(--primary)]">{s.n}</div>
              <div className="mt-1 text-sm text-[var(--muted)]">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Pricing */}
      <section className="border-t border-[var(--border)] px-6 py-20">
        <div className="mx-auto max-w-4xl">
          <h2 className="text-center text-3xl font-bold">Simple pricing</h2>
          <p className="mt-3 text-center text-[var(--muted)]">
            Start free, upgrade when you need more
          </p>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {[
              {
                name: "Free",
                price: "$0",
                features: [
                  "10 alerts / month",
                  "Basic keyword filters",
                  "Email alerts",
                ],
              },
              {
                name: "Pro",
                price: "$99",
                popular: true,
                features: [
                  "Unlimited alerts",
                  "Advanced relevance matching",
                  "Slack integration",
                  "Company browser",
                  "Priority support",
                ],
              },
              {
                name: "Enterprise",
                price: "$499",
                features: [
                  "Everything in Pro",
                  "API access",
                  "Custom integrations",
                  "Priority crawling",
                  "Dedicated account manager",
                ],
              },
            ].map((plan) => (
              <div
                key={plan.name}
                className={`rounded-xl border p-6 ${
                  plan.popular
                    ? "border-[var(--primary)] bg-[var(--accent)] ring-1 ring-[var(--primary)]"
                    : "border-[var(--border)] bg-[var(--card)]"
                }`}
              >
                {plan.popular && (
                  <div className="mb-3 text-xs font-medium text-[var(--primary)]">
                    Most Popular
                  </div>
                )}
                <h3 className="text-lg font-semibold">{plan.name}</h3>
                <div className="mt-2">
                  <span className="text-3xl font-bold">{plan.price}</span>
                  <span className="text-sm text-[var(--muted)]">/mo</span>
                </div>
                <ul className="mt-6 space-y-3">
                  {plan.features.map((f) => (
                    <li key={f} className="flex items-start gap-2 text-sm">
                      <CheckCircle2 className="h-4 w-4 mt-0.5 text-[var(--primary)]" />
                      {f}
                    </li>
                  ))}
                </ul>
                <Link
                  href="/signup"
                  className={`mt-6 block w-full rounded-lg py-2.5 text-center text-sm font-medium transition ${
                    plan.popular
                      ? "bg-[var(--primary)] text-white hover:bg-[var(--primary-hover)]"
                      : "border border-[var(--border)] hover:bg-[var(--accent)]"
                  }`}
                >
                  Get Started
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[var(--border)] px-6 py-8 text-center text-sm text-[var(--muted)]">
        <p>&copy; {new Date().getFullYear()} Lazarus LLC. All rights reserved.</p>
      </footer>
    </div>
  );
}
