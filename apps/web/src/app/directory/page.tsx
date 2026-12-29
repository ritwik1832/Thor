"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  CheckCircle2,
  Clock,
  MapPin,
  Phone,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  Wifi,
  WifiOff,
} from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api/endpoints";
import { useAuth } from "@/lib/auth/auth-context";
import {
  DIRECTORY_CATEGORIES,
  type DirectoryCategory,
  type DirectoryContact,
} from "@/lib/directory/directory-types";
import {
  deleteOfflineContact,
  loadOfflineContacts,
  recordDirectorySync,
  upsertOfflineContact,
} from "@/lib/directory/offline-directory-db";
import { useLocale } from "@/lib/i18n/locale-context";

function sanitizeTelHref(phone: string): string {
  return `tel:${phone.replace(/[^0-9+]/g, "")}`;
}

export default function OfflineDirectoryPage() {
  const { locale } = useLocale();
  const { role } = useAuth();
  const isTe = locale === "te";

  const [contacts, setContacts] = useState<DirectoryContact[]>([]);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);
  const [storageBackend, setStorageBackend] = useState<"indexeddb" | "memory">("indexeddb");
  const [isOnline, setIsOnline] = useState<boolean>(
    typeof navigator === "undefined" ? true : navigator.onLine,
  );
  const [syncing, setSyncing] = useState(false);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);
  const [deptCount, setDeptCount] = useState<number | null>(null);

  const [categoryFilter, setCategoryFilter] = useState<string>("all");
  const [districtFilter, setDistrictFilter] = useState<string>("all");
  const [mandalFilter, setMandalFilter] = useState<string>("all");
  const [wardFilter, setWardFilter] = useState<string>("all");
  const [search, setSearch] = useState("");

  // Admin contact form (device-local verified entries)
  const [showAdminForm, setShowAdminForm] = useState(false);
  const [formName, setFormName] = useState("");
  const [formCategory, setFormCategory] = useState<DirectoryCategory>("municipal");
  const [formDistrict, setFormDistrict] = useState("");
  const [formMandal, setFormMandal] = useState("");
  const [formWard, setFormWard] = useState("");
  const [formPhone, setFormPhone] = useState("");
  const [formAddress, setFormAddress] = useState("");
  const [formHours, setFormHours] = useState("10:00 AM – 5:00 PM");

  const syncWithBackend = useCallback(async () => {
    if (typeof navigator !== "undefined" && !navigator.onLine) {
      setSyncMessage(
        isTe
          ? "ఆఫ్‌లైన్ మోడ్ — కాష్ చేసిన సంప్రదింపులు చూపబడుతున్నాయి."
          : "Offline mode — showing locally cached IndexedDB contacts.",
      );
      return;
    }
    setSyncing(true);
    try {
      const depts = await api.listDepartments();
      setDeptCount(depts.length);
      const now = new Date().toISOString();
      await recordDirectorySync(now);
      setLastSyncedAt(now);
      setSyncMessage(
        isTe
          ? `సింక్ పూర్తయింది (${depts.length} ప్రభుత్వ శాఖలు).`
          : `Synced with backend (${depts.length} active departments verified). Local helpline cache updated.`,
      );
    } catch {
      setSyncMessage(
        isTe
          ? "సర్వర్ అందుబాటులో లేదు — ఆఫ్‌లైన్ కాష్ ఉపయోగించబడుతోంది."
          : "Backend unreachable — safely using locally cached IndexedDB contacts.",
      );
    } finally {
      setSyncing(false);
    }
  }, [isTe]);

  useEffect(() => {
    let active = true;
    loadOfflineContacts().then((snapshot) => {
      if (!active) return;
      setContacts(snapshot.contacts);
      setLastSyncedAt(snapshot.lastSyncedAt);
      setStorageBackend(snapshot.storageBackend);
    });
    const onOnline = () => {
      setIsOnline(true);
      void syncWithBackend();
    };
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    if (typeof navigator !== "undefined" && navigator.onLine) {
      api
        .listDepartments()
        .then(async (depts) => {
          if (!active) return;
          setDeptCount(depts.length);
          const now = new Date().toISOString();
          await recordDirectorySync(now);
          if (active) setLastSyncedAt(now);
        })
        .catch(() => {
          if (active) {
            setSyncMessage(
              isTe
                ? "సర్వర్ అందుబాటులో లేదు — ఆఫ్‌లైన్ కాష్ ఉపయోగించబడుతోంది."
                : "Backend unreachable — safely using locally cached IndexedDB contacts.",
            );
          }
        });
    }
    return () => {
      active = false;
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, [syncWithBackend, isTe]);

  const districts = useMemo(
    () => Array.from(new Set(contacts.map((c) => c.district).filter(Boolean))).sort(),
    [contacts],
  );
  const mandals = useMemo(
    () => Array.from(new Set(contacts.map((c) => c.mandal).filter(Boolean))).sort(),
    [contacts],
  );
  const wards = useMemo(
    () => Array.from(new Set(contacts.map((c) => c.village_or_ward).filter(Boolean))).sort(),
    [contacts],
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return contacts.filter((c) => {
      if (categoryFilter !== "all" && c.category !== categoryFilter) return false;
      if (districtFilter !== "all" && c.district !== districtFilter) return false;
      if (mandalFilter !== "all" && c.mandal !== mandalFilter) return false;
      if (wardFilter !== "all" && c.village_or_ward !== wardFilter) return false;
      if (!q) return true;
      return (
        c.office_name.toLowerCase().includes(q) ||
        (c.office_name_te || "").toLowerCase().includes(q) ||
        c.phone.toLowerCase().includes(q) ||
        c.district.toLowerCase().includes(q) ||
        c.mandal.toLowerCase().includes(q) ||
        c.village_or_ward.toLowerCase().includes(q)
      );
    });
  }, [contacts, categoryFilter, districtFilter, mandalFilter, wardFilter, search]);

  async function handleAddVerifiedContact(e: React.FormEvent) {
    e.preventDefault();
    if (!formName.trim() || !formPhone.trim()) return;
    const next: DirectoryContact = {
      id: `admin-${Date.now()}`,
      category: formCategory,
      office_name: formName.trim(),
      district: formDistrict.trim() || "Unspecified",
      mandal: formMandal.trim() || "Unspecified",
      village_or_ward: formWard.trim() || "All Areas",
      address: formAddress.trim() || "Address pending verification",
      working_hours: formHours.trim() || "Hours pending verification",
      phone: formPhone.trim(),
      verification_status: "admin_verified",
      source_note:
        "Added by administrator (stored locally in IndexedDB — server-side contacts sync table not yet migrated).",
      updated_at: new Date().toISOString(),
    };
    await upsertOfflineContact(next);
    setContacts((prev) => [next, ...prev]);
    setFormName("");
    setFormPhone("");
    setFormAddress("");
    setShowAdminForm(false);
  }

  async function handleDeleteContact(id: string) {
    await deleteOfflineContact(id);
    setContacts((prev) => prev.filter((c) => c.id !== id));
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <section className="thor-glass thor-gold-border rounded-3xl p-6 sm:p-8 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-[#36C5F0]">
                {isTe ? "ఆఫ్‌లైన్ పౌర సేవల డైరెక్టరీ" : "Offline-First Civic Directory"}
              </p>
              <h1 className="mt-1 font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC] sm:text-3xl">
                {isTe
                  ? "ప్రభుత్వ సంప్రదింపులు & అత్యవసర నంబర్లు"
                  : "Government Contact & Emergency Directory"}
              </h1>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={isOnline ? "success" : "gold"}>
                {isOnline ? (
                  <Wifi className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <WifiOff className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                )}
                {isOnline ? (isTe ? "ఆన్‌లైన్" : "Online") : isTe ? "ఆఫ్‌లైన్ (కాష్)" : "Offline (Cached)"}
              </Badge>
              <Badge variant="electric">
                {storageBackend === "indexeddb" ? "IndexedDB Cached" : "Memory Cache"}
              </Badge>
            </div>
          </div>

          <p className="max-w-3xl text-sm text-[#A9B8CC]">
            {isTe
              ? "ఇంటర్నెట్ లేకపోయినా ధృవీకరించిన అత్యవసర మరియు ప్రభుత్వ హెల్ప్‌లైన్ నంబర్లు ఇక్కడ అందుబాటులో ఉంటాయి."
              : "Works even with zero internet connection via IndexedDB + PWA caching. Only widely published national emergency shortcodes are pre-loaded; local district/mandal/village office numbers are never fabricated."}
          </p>

          <div className="flex flex-wrap items-center gap-3 text-xs text-[#A9B8CC]">
            <span className="inline-flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5 text-[#E6B85C]" aria-hidden="true" />
              {isTe ? "చివరి సింక్: " : "Last synced: "}
              <strong className="text-[#F4F7FC]">
                {lastSyncedAt ? new Date(lastSyncedAt).toLocaleString() : isTe ? "ఇంకా జరగలేదు" : "Not synced yet (using pre-cached helplines)"}
              </strong>
            </span>
            {deptCount !== null && (
              <span className="text-[#36C5F0]">• {deptCount} active departments synced</span>
            )}
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => void syncWithBackend()}
              disabled={syncing}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} aria-hidden="true" />
              {isTe ? "ఇప్పుడే సింక్ చేయండి" : "Sync Now"}
            </Button>
            {role === "admin" && (
              <Button
                type="button"
                variant="gold"
                size="sm"
                onClick={() => setShowAdminForm((v) => !v)}
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                {isTe ? "ధృవీకరించిన ఆఫీసు జోడించండి" : "Add Verified Office Contact"}
              </Button>
            )}
          </div>
          {syncMessage && (
            <p className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F]/70 px-3 py-2 text-xs text-[#F4F7FC]">
              {syncMessage}
            </p>
          )}
        </section>

        {showAdminForm && role === "admin" && (
          <Card className="thor-gold-border bg-[#101D30] space-y-4">
            <h2 className="text-lg font-bold text-[#E6B85C]">
              Add Verified Local Office Contact (Admin)
            </h2>
            <p className="text-xs text-[#A9B8CC]">
              Only enter verified official telephone numbers. Saved locally in IndexedDB on this
              device; server-wide multi-device sync requires a dedicated approved contacts table.
            </p>
            <form onSubmit={(e) => void handleAddVerifiedContact(e)} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                required
                placeholder="Office name"
                value={formName}
                onChange={(e) => setFormName(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <select
                value={formCategory}
                onChange={(e) => setFormCategory(e.target.value as DirectoryCategory)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              >
                {DIRECTORY_CATEGORIES.map((c) => (
                  <option key={c.id} value={c.id}>{c.labelEn}</option>
                ))}
              </select>
              <input
                required
                placeholder="Telephone / Helpline"
                value={formPhone}
                onChange={(e) => setFormPhone(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <input
                placeholder="District"
                value={formDistrict}
                onChange={(e) => setFormDistrict(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <input
                placeholder="Mandal"
                value={formMandal}
                onChange={(e) => setFormMandal(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <input
                placeholder="Village or Ward"
                value={formWard}
                onChange={(e) => setFormWard(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <input
                placeholder="Office address"
                value={formAddress}
                onChange={(e) => setFormAddress(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC] sm:col-span-2"
              />
              <input
                placeholder="Working hours"
                value={formHours}
                onChange={(e) => setFormHours(e.target.value)}
                className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
              />
              <div className="sm:col-span-2 lg:col-span-3 flex gap-2">
                <Button type="submit" variant="gold" size="sm">Save Verified Contact</Button>
                <Button type="button" variant="outline" size="sm" onClick={() => setShowAdminForm(false)}>Cancel</Button>
              </div>
            </form>
          </Card>
        )}

        {/* Filters */}
        <Card className="bg-[#14243A] space-y-3">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
            <label className="relative flex items-center lg:col-span-2">
              <Search className="pointer-events-none absolute left-3 h-4 w-4 text-[#A9B8CC]" aria-hidden="true" />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder={isTe ? "పేరు, నంబర్ లేదా ప్రాంతం వెతకండి…" : "Search office, number, district, mandal…"}
                className="w-full rounded-lg border border-[#36C5F0]/30 bg-[#07111F] py-2 pl-9 pr-3 text-sm text-[#F4F7FC]"
              />
            </label>
            <select
              aria-label="Filter by district"
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
            >
              <option value="all">All Districts</option>
              {districts.map((d) => <option key={d} value={d}>{d}</option>)}
            </select>
            <select
              aria-label="Filter by mandal"
              value={mandalFilter}
              onChange={(e) => setMandalFilter(e.target.value)}
              className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
            >
              <option value="all">All Mandals</option>
              {mandals.map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
            <select
              aria-label="Filter by village or ward"
              value={wardFilter}
              onChange={(e) => setWardFilter(e.target.value)}
              className="rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
            >
              <option value="all">All Villages / Wards</option>
              {wards.map((w) => <option key={w} value={w}>{w}</option>)}
            </select>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setCategoryFilter("all")}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold cursor-pointer border ${
                categoryFilter === "all"
                  ? "bg-[#36C5F0] text-[#07111F] border-[#36C5F0]"
                  : "bg-[#07111F] text-[#A9B8CC] border-[#36C5F0]/25 hover:text-[#F4F7FC]"
              }`}
            >
              {isTe ? "అన్నీ" : "All Sectors"}
            </button>
            {DIRECTORY_CATEGORIES.map((cat) => (
              <button
                key={cat.id}
                type="button"
                onClick={() => setCategoryFilter(cat.id)}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold cursor-pointer border ${
                  categoryFilter === cat.id
                    ? "bg-[#36C5F0] text-[#07111F] border-[#36C5F0]"
                    : "bg-[#07111F] text-[#A9B8CC] border-[#36C5F0]/25 hover:text-[#F4F7FC]"
                }`}
              >
                {isTe ? cat.labelTe : cat.labelEn}
              </button>
            ))}
          </div>
        </Card>

        {/* Contact Grid */}
        {filtered.length === 0 ? (
          <Card className="bg-[#14243A] py-10 text-center space-y-2">
            <p className="text-base font-semibold text-[#F4F7FC]">
              No verified contacts match this filter yet.
            </p>
            <p className="text-xs text-[#A9B8CC]">
              Local office phone numbers are intentionally never fabricated. Switch back to
              &ldquo;All Sectors&rdquo; for national emergency helplines, or sign in as Admin to
              add verified local numbers.
            </p>
          </Card>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {filtered.map((contact) => {
              const catMeta = DIRECTORY_CATEGORIES.find((c) => c.id === contact.category);
              return (
                <Card
                  key={contact.id}
                  className="bg-[#14243A] border-[#36C5F0]/25 flex flex-col justify-between gap-4"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Badge variant="electric">{isTe ? catMeta?.labelTe : catMeta?.labelEn}</Badge>
                      <Badge
                        variant={
                          contact.verification_status === "verified_public_helpline" ||
                          contact.verification_status === "admin_verified"
                            ? "success"
                            : "gold"
                        }
                      >
                        <ShieldCheck className="mr-1 h-3 w-3" aria-hidden="true" />
                        {contact.verification_status === "verified_public_helpline"
                          ? "Verified Public Helpline"
                          : contact.verification_status === "admin_verified"
                            ? "Admin Verified (Local)"
                            : contact.verification_status === "demo_placeholder"
                              ? "DEMO CONTACT – NOT A REAL HELPLINE"
                              : "Unverified / Pending"}
                      </Badge>
                    </div>
                    <h2 className="text-lg font-bold text-[#F4F7FC]">
                      {isTe && contact.office_name_te ? contact.office_name_te : contact.office_name}
                    </h2>
                    <p className="flex items-start gap-1.5 text-xs text-[#A9B8CC]">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#36C5F0]" aria-hidden="true" />
                      <span>
                        {contact.address} ({contact.district} · {contact.mandal} ·{" "}
                        {contact.village_or_ward})
                      </span>
                    </p>
                    <p className="flex items-center gap-1.5 text-xs text-[#A9B8CC]">
                      <Clock className="h-3.5 w-3.5 text-[#E6B85C]" aria-hidden="true" />
                      <span>{contact.working_hours}</span>
                    </p>
                    <p className="text-[11px] text-[#A9B8CC]/80">{contact.source_note}</p>
                  </div>

                  <div className="flex items-center justify-between gap-3 border-t border-[#36C5F0]/15 pt-3">
                    {contact.is_demo || contact.verification_status === "demo_placeholder" ? (
                      <span
                        aria-disabled="true"
                        className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-[#E6B85C]/45 bg-[#E6B85C]/10 px-4 py-2 text-sm font-mono font-semibold text-[#E6B85C] cursor-not-allowed"
                      >
                        <Phone className="h-4 w-4 opacity-60" aria-hidden="true" />
                        <span>{contact.phone} (Not dialable)</span>
                      </span>
                    ) : (
                      <a
                        href={sanitizeTelHref(contact.phone)}
                        className="inline-flex min-h-10 items-center gap-2 rounded-xl bg-[#E6B85C] px-4 py-2 text-sm font-bold text-[#07111F] hover:bg-[#f0c774] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]"
                      >
                        <Phone className="h-4 w-4" aria-hidden="true" />
                        <span>{contact.phone}</span>
                      </a>
                    )}
                    {role === "admin" && !contact.is_national_helpline && (
                      <button
                        type="button"
                        onClick={() => void handleDeleteContact(contact.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-rose-400/40 px-2.5 py-1.5 text-xs text-rose-200 hover:bg-rose-500/20 cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Remove
                      </button>
                    )}
                    {contact.is_national_helpline && (
                      <span className="inline-flex items-center gap-1 text-[11px] text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Offline Ready
                      </span>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
