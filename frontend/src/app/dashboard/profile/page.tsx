"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { api } from "@/lib/api";
import { Save, Plus, X } from "lucide-react";

export default function ProfilePage() {
  const [userId, setUserId] = useState("");
  const [profileId, setProfileId] = useState<number | null>(null);
  const [description, setDescription] = useState("");
  const [categories, setCategories] = useState<string[]>([]);
  const [geographies, setGeographies] = useState<string[]>([]);
  const [keywords, setKeywords] = useState<string[]>([]);
  const [excludeKeywords, setExcludeKeywords] = useState<string[]>([]);
  const [targetIndustries, setTargetIndustries] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  // Temp inputs for adding tags
  const [catInput, setCatInput] = useState("");
  const [geoInput, setGeoInput] = useState("");
  const [kwInput, setKwInput] = useState("");
  const [exInput, setExInput] = useState("");
  const [indInput, setIndInput] = useState("");

  useEffect(() => {
    supabase.auth.getUser().then(async ({ data }) => {
      if (!data.user) return;
      setUserId(data.user.id);
      try {
        const profiles = await api.profiles.get(data.user.id) as any[];
        if (profiles.length > 0) {
          const p = profiles[0];
          setProfileId(p.id);
          setDescription(p.description || "");
          setCategories(p.categories || []);
          setGeographies(p.geographies || []);
          setKeywords(p.keywords || []);
          setExcludeKeywords(p.exclude_keywords || []);
          setTargetIndustries(p.target_industries || []);
        }
      } catch {
        // No profile yet
      }
    });
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    const payload = {
      user_id: userId,
      description,
      categories,
      geographies,
      keywords,
      exclude_keywords: excludeKeywords,
      target_industries: targetIndustries,
    };
    try {
      if (profileId) {
        await api.profiles.update(profileId, payload);
      } else {
        const result = await api.profiles.create(payload) as any;
        setProfileId(result.id);
      }
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      alert("Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  const addTag = (
    value: string,
    setter: (v: string) => void,
    list: string[],
    setList: (v: string[]) => void,
  ) => {
    const trimmed = value.trim();
    if (trimmed && !list.includes(trimmed)) {
      setList([...list, trimmed]);
    }
    setter("");
  };

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold">My Profile</h1>
      <p className="mt-1 text-sm text-[var(--muted)]">
        Describe what you sell so we can match you with relevant procurement opportunities
      </p>

      <div className="mt-8 space-y-6">
        {/* Description */}
        <div>
          <label className="mb-1.5 block text-sm font-medium">
            What does your company sell?
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={4}
            placeholder="e.g., We sell physician inventory management software for hospitals and health systems. Our platform helps medical facilities track surgical supplies, implants, and pharmaceutical inventory in real-time."
            className="w-full rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
          />
        </div>

        {/* Categories */}
        <TagField
          label="Product/Service Categories"
          placeholder="e.g., Healthcare IT, Medical Devices"
          tags={categories}
          setTags={setCategories}
          input={catInput}
          setInput={setCatInput}
          onAdd={() => addTag(catInput, setCatInput, categories, setCategories)}
        />

        {/* Geographies */}
        <TagField
          label="Target Geographies"
          placeholder="e.g., United States, Europe"
          tags={geographies}
          setTags={setGeographies}
          input={geoInput}
          setInput={setGeoInput}
          onAdd={() => addTag(geoInput, setGeoInput, geographies, setGeographies)}
        />

        {/* Keywords */}
        <TagField
          label="Keywords to Match"
          placeholder="e.g., inventory management, supply chain"
          tags={keywords}
          setTags={setKeywords}
          input={kwInput}
          setInput={setKwInput}
          onAdd={() => addTag(kwInput, setKwInput, keywords, setKeywords)}
        />

        {/* Exclude */}
        <TagField
          label="Keywords to Exclude"
          placeholder="e.g., construction, janitorial"
          tags={excludeKeywords}
          setTags={setExcludeKeywords}
          input={exInput}
          setInput={setExInput}
          onAdd={() => addTag(exInput, setExInput, excludeKeywords, setExcludeKeywords)}
        />

        {/* Industries */}
        <TagField
          label="Target Industries"
          placeholder="e.g., Healthcare, Pharmaceuticals"
          tags={targetIndustries}
          setTags={setTargetIndustries}
          input={indInput}
          setInput={setIndInput}
          onAdd={() => addTag(indInput, setIndInput, targetIndustries, setTargetIndustries)}
        />

        {/* Save */}
        <div className="flex items-center gap-3">
          <button
            onClick={handleSave}
            disabled={saving || !description}
            className="flex items-center gap-2 rounded-lg bg-[var(--primary)] px-5 py-2.5 text-sm font-medium text-white hover:bg-[var(--primary-hover)] transition disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Profile"}
          </button>
          {saved && (
            <span className="text-sm text-green-600">Profile saved and embedding updated</span>
          )}
        </div>
      </div>
    </div>
  );
}

function TagField({
  label,
  placeholder,
  tags,
  setTags,
  input,
  setInput,
  onAdd,
}: {
  label: string;
  placeholder: string;
  tags: string[];
  setTags: (v: string[]) => void;
  input: string;
  setInput: (v: string) => void;
  onAdd: () => void;
}) {
  return (
    <div>
      <label className="mb-1.5 block text-sm font-medium">{label}</label>
      <div className="flex items-center gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              onAdd();
            }
          }}
          placeholder={placeholder}
          className="flex-1 rounded-lg border border-[var(--border)] bg-[var(--card)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--primary)]"
        />
        <button
          onClick={onAdd}
          type="button"
          className="rounded-lg border border-[var(--border)] p-2 hover:bg-[var(--accent)] transition"
        >
          <Plus className="h-4 w-4" />
        </button>
      </div>
      {tags.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {tags.map((tag) => (
            <span
              key={tag}
              className="flex items-center gap-1 rounded-full bg-[var(--accent)] px-3 py-1 text-xs"
            >
              {tag}
              <button
                onClick={() => setTags(tags.filter((t) => t !== tag))}
                className="hover:text-red-500 transition"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
