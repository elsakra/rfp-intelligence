"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { api } from "@/lib/api";
import { CheckCircle2, CreditCard, Zap } from "lucide-react";

const PLANS = [
  {
    id: "free",
    name: "Free",
    price: "$0",
    features: ["10 alerts / month", "Basic keyword filters", "Email alerts"],
  },
  {
    id: "pro",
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
    id: "enterprise",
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
];

export default function BillingPage() {
  const [currentPlan, setCurrentPlan] = useState("free");
  const [userId, setUserId] = useState("");
  const [upgrading, setUpgrading] = useState("");

  useEffect(() => {
    supabase.auth.getUser().then(async ({ data }) => {
      if (!data.user) return;
      setUserId(data.user.id);
      const { data: userData } = await supabase
        .from("users")
        .select("plan")
        .eq("id", data.user.id)
        .single();
      if (userData) setCurrentPlan(userData.plan);
    });
  }, []);

  const handleUpgrade = async (plan: string) => {
    if (plan === "free" || plan === currentPlan) return;
    setUpgrading(plan);
    try {
      const { checkout_url } = await api.billing.checkout(userId, plan);
      window.location.href = checkout_url;
    } catch {
      alert("Failed to create checkout session");
      setUpgrading("");
    }
  };

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold">Billing</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Manage your subscription plan
      </p>

      <div className="mt-3 inline-flex items-center gap-2 rounded-lg bg-[var(--accent)] px-3 py-1.5 text-sm">
        <CreditCard className="h-4 w-4 text-[var(--primary)]" />
        Current plan: <strong className="capitalize">{currentPlan}</strong>
      </div>

      <div className="mt-8 grid gap-5 md:grid-cols-3">
        {PLANS.map((plan) => {
          const isCurrent = plan.id === currentPlan;
          return (
            <div
              key={plan.id}
              className={`rounded-xl border p-5 ${
                plan.popular
                  ? "border-[var(--primary)] ring-1 ring-[var(--primary)]"
                  : "border-[var(--border)]"
              } bg-[var(--card)]`}
            >
              {plan.popular && (
                <div className="mb-2 flex items-center gap-1 text-xs font-medium text-[var(--primary)]">
                  <Zap className="h-3 w-3" /> Most Popular
                </div>
              )}
              <h3 className="text-lg font-semibold">{plan.name}</h3>
              <div className="mt-1">
                <span className="text-3xl font-bold">{plan.price}</span>
                <span className="text-sm text-[var(--muted)]">/mo</span>
              </div>
              <ul className="mt-5 space-y-2.5">
                {plan.features.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm">
                    <CheckCircle2 className="h-4 w-4 mt-0.5 text-[var(--primary)] shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
              <button
                onClick={() => handleUpgrade(plan.id)}
                disabled={isCurrent || upgrading === plan.id}
                className={`mt-5 w-full rounded-lg py-2.5 text-sm font-medium transition ${
                  isCurrent
                    ? "border border-[var(--border)] text-[var(--muted)] cursor-default"
                    : plan.popular
                    ? "bg-[var(--primary)] text-white hover:bg-[var(--primary-hover)]"
                    : "border border-[var(--border)] hover:bg-[var(--accent)]"
                }`}
              >
                {isCurrent
                  ? "Current Plan"
                  : upgrading === plan.id
                  ? "Redirecting..."
                  : "Upgrade"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
