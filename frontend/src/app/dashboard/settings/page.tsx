"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { Save } from "lucide-react";

export default function SettingsPage() {
  const [frequency, setFrequency] = useState("instant");
  const [emailEnabled, setEmailEnabled] = useState(true);
  const [slackWebhook, setSlackWebhook] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    supabase.auth.getUser().then(async ({ data }) => {
      if (!data.user) return;
      const { data: userData } = await supabase
        .from("users")
        .select("alert_preferences")
        .eq("id", data.user.id)
        .single();
      if (userData?.alert_preferences) {
        const prefs = userData.alert_preferences as any;
        setFrequency(prefs.frequency || "instant");
        setEmailEnabled(prefs.channels?.includes("email") ?? true);
        setSlackWebhook(prefs.slack_webhook || "");
      }
    });
  }, []);

  const handleSave = async () => {
    setSaving(true);
    const { data: userData } = await supabase.auth.getUser();
    if (!userData.user) return;

    const channels = [];
    if (emailEnabled) channels.push("email");
    if (slackWebhook) channels.push("slack");

    await supabase
      .from("users")
      .update({
        alert_preferences: {
          frequency,
          channels,
          slack_webhook: slackWebhook || null,
        },
      })
      .eq("id", userData.user.id);

    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-bold">Alert Settings</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Configure how and when you receive opportunity alerts
      </p>

      <div className="mt-8 space-y-6">
        <div>
          <label className="mb-1.5 block text-sm font-medium">Alert Frequency</label>
          <select
            value={frequency}
            onChange={(e) => setFrequency(e.target.value)}
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
          >
            <option value="instant">Instant (as they're found)</option>
            <option value="daily">Daily Digest</option>
            <option value="weekly">Weekly Digest</option>
          </select>
        </div>

        <div className="flex items-center gap-3">
          <input
            type="checkbox"
            id="email-enabled"
            checked={emailEnabled}
            onChange={(e) => setEmailEnabled(e.target.checked)}
            className="h-4 w-4 rounded accent-[var(--primary)]"
          />
          <label htmlFor="email-enabled" className="text-sm">
            Receive email alerts
          </label>
        </div>

        <div>
          <label className="mb-1.5 block text-sm font-medium">
            Slack Webhook URL <span className="text-[var(--muted)] font-normal">(optional)</span>
          </label>
          <input
            type="url"
            value={slackWebhook}
            onChange={(e) => setSlackWebhook(e.target.value)}
            placeholder="https://hooks.slack.com/services/..."
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
          />
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 rounded-lg bg-[var(--primary)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--primary-hover)] transition disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Settings"}
          </button>
          {saved && (
            <span className="text-sm text-green-600">Settings saved</span>
          )}
        </div>
      </div>
    </div>
  );
}
