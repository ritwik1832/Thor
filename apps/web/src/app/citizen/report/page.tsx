"use client";

import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import Link from "next/link";
import { CheckCircle2, Info, MapPin, Paperclip, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api/api-client";
import { api } from "@/lib/api/endpoints";
import type { AreaClassification, Complaint } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/auth-context";
import { CIVIC_CATEGORY_SLUGS, type CategorySlug } from "@/lib/constants/civic";
import { useLocale } from "@/lib/i18n/locale-context";
import { consumeVoiceDraft } from "@/lib/voice/sarvam-voice-client";
import { cn } from "@/lib/utils";

const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp", "application/pdf"]);
const MAX_BYTES = 10_485_760;

export default function CitizenReportPage() {
  const { t, locale } = useLocale();
  const { status: authStatus, accessToken } = useAuth();

  const [descriptionEn, setDescriptionEn] = useState("");
  const [descriptionTe, setDescriptionTe] = useState("");
  const [selectedCategories, setSelectedCategories] = useState<CategorySlug[]>([]);
  const [area, setArea] = useState<AreaClassification>("unknown");
  const [address, setAddress] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [gpsError, setGpsError] = useState<string | null>(null);
  const [reviewing, setReviewing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [createdComplaint, setCreatedComplaint] = useState<Complaint | null>(null);
  const [evidenceStatus, setEvidenceStatus] = useState<string[]>([]);
  const [voiceTranscript, setVoiceTranscript] = useState<string | null>(null);

  useEffect(() => {
    const draft = consumeVoiceDraft();
    if (!draft) return;
    const isTelugu = /[\u0C00-\u0C7F]/.test(draft.transcript) || draft.languageCode === "te-IN";
    const id = window.setTimeout(() => {
      setVoiceTranscript(draft.transcript);
      if (isTelugu) {
        setDescriptionTe(draft.transcript);
      } else {
        setDescriptionEn(draft.transcript);
      }
    }, 0);
    return () => window.clearTimeout(id);
  }, []);

  function toggleCategory(slug: CategorySlug) {
    setSelectedCategories((prev) =>
      prev.includes(slug) ? prev.filter((item) => item !== slug) : [...prev, slug],
    );
  }

  function handleGps() {
    setGpsError(null);
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      setGpsError(t.citizen.reportPage.gpsUnsupported);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLatitude(pos.coords.latitude.toFixed(6));
        setLongitude(pos.coords.longitude.toFixed(6));
      },
      () => setGpsError(t.citizen.reportPage.gpsUnsupported),
      { timeout: 8000 },
    );
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSubmitError(null);
    const chosen = Array.from(event.target.files ?? []);
    const invalid = chosen.find((f) => !ALLOWED_TYPES.has(f.type) || f.size > MAX_BYTES);
    if (invalid) {
      setSubmitError(
        `Invalid file "${invalid.name}". Only JPEG, PNG, WebP, or PDF up to 10 MiB are allowed.`,
      );
      return;
    }
    setFiles(chosen);
  }

  function validateForm(): string | null {
    if (!descriptionEn.trim() && !descriptionTe.trim()) {
      return "Please describe the problem in English or Telugu.";
    }
    if (selectedCategories.length === 0) {
      return "Please select at least one issue category.";
    }
    const hasLat = Boolean(latitude.trim());
    const hasLng = Boolean(longitude.trim());
    if (hasLat !== hasLng) {
      return "Provide both latitude and longitude, or leave both blank.";
    }
    return null;
  }

  function handleReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const err = validateForm();
    if (err) {
      setSubmitError(err);
      return;
    }
    setSubmitError(null);
    setReviewing(true);
  }

  async function handleSubmit() {
    const err = validateForm();
    if (err) {
      setSubmitError(err);
      setReviewing(false);
      return;
    }
    if (authStatus !== "authenticated" || !accessToken) {
      setSubmitError("Please sign in first to submit a complaint to the FastAPI backend.");
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    setEvidenceStatus([]);

    try {
      const hasCoords = Boolean(latitude.trim() && longitude.trim());
      const created = await api.createComplaint(accessToken, {
        title_en: descriptionEn.trim() ? descriptionEn.trim().slice(0, 80) : null,
        title_te: descriptionTe.trim() ? descriptionTe.trim().slice(0, 80) : null,
        description_en: descriptionEn.trim() || null,
        description_te: descriptionTe.trim() || null,
        original_transcript: voiceTranscript,
        original_language:
          descriptionEn.trim() && descriptionTe.trim()
            ? "mixed"
            : descriptionTe.trim()
              ? "te"
              : "en",
        structured_categories: selectedCategories,
        latitude: hasCoords ? Number(latitude) : null,
        longitude: hasCoords ? Number(longitude) : null,
        location_address: address.trim() || null,
        area_classification: area,
        source_channel: "web",
        issues: selectedCategories.map((slug) => ({
          category_label: slug,
          summary_en: descriptionEn.trim()
            ? `${t.categories[slug]}: ${descriptionEn.trim().slice(0, 220)}`
            : null,
          summary_te: descriptionTe.trim()
            ? `${t.categories[slug]}: ${descriptionTe.trim().slice(0, 220)}`
            : null,
          severity: slug === "stagnant-water" || slug === "sewage" ? "high" : "medium",
        })),
      });

      // Validate attached evidence metadata against FastAPI (binary upload is Phase 4)
      const notes: string[] = [];
      for (const file of files) {
        try {
          const validated = await api.validateEvidence(accessToken, created.id, {
            filename: file.name,
            mime_type: file.type,
            file_size_bytes: file.size,
            evidence_stage: "before",
          });
          notes.push(`Validated path: ${validated.storage_path} (private bucket; upload pending Phase 4)`);
        } catch (evErr) {
          notes.push(
            `Could not validate "${file.name}": ${evErr instanceof Error ? evErr.message : "error"}`,
          );
        }
      }
      setEvidenceStatus(notes);
      setCreatedComplaint(created);
    } catch (apiErr) {
      if (apiErr instanceof ApiError && apiErr.kind === "not_configured") {
        setSubmitError(t.common.dbNotConfigured);
      } else {
        setSubmitError(apiErr instanceof Error ? apiErr.message : t.common.apiError);
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (createdComplaint) {
    return (
      <AppShell>
        <div className="mx-auto max-w-2xl px-4 py-14">
          <Card className="thor-glass thor-gold-border text-center">
            <CheckCircle2 className="mx-auto mb-4 h-12 w-12 text-emerald-300" aria-hidden="true" />
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              {t.citizen.reportPage.successTitle}
            </h1>
            <p className="mt-2 text-sm text-[#A9B8CC]">{t.citizen.reportPage.successRef}</p>
            <p className="mt-1 font-mono text-xl font-bold text-[#36C5F0]">
              {createdComplaint.reference_code}
            </p>
            {evidenceStatus.length > 0 && (
              <ul className="mt-4 space-y-1 rounded-xl border border-[#E6B85C]/30 bg-[#07111F]/60 p-3 text-left text-xs text-[#A9B8CC]">
                {evidenceStatus.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            )}
            <div className="mt-7 flex flex-col justify-center gap-3 sm:flex-row">
              <Link
                href={`/citizen/complaints/${createdComplaint.id}`}
                className={cn(buttonVariants({ variant: "gold" }))}
              >
                {t.citizen.complaintsPage.viewDetails}
              </Link>
              <Link href="/citizen/home" className={cn(buttonVariants({ variant: "outline" }))}>
                {t.nav.citizenHome}
              </Link>
            </div>
          </Card>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        <div>
          <Badge variant="gold" className="mb-2">
            {t.citizen.welcomeEyebrow}
          </Badge>
          <h1 className="font-[family-name:var(--font-display)] text-3xl font-bold text-[#F4F7FC]">
            {t.citizen.reportPage.title}
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-[#A9B8CC] sm:text-base">
            {t.citizen.reportPage.subtitle}
          </p>
        </div>

        <div className="flex items-start gap-2.5 rounded-xl border border-[#E6B85C]/35 bg-[#E6B85C]/10 px-4 py-3 text-xs leading-relaxed text-[#F4F7FC]">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />
          <p>{t.citizen.reportPage.noFakeSuccessNote}</p>
        </div>

        {submitError && (
          <div role="alert" className="rounded-xl border border-rose-400/40 bg-rose-950/40 p-4 text-sm text-rose-100">
            {submitError}
          </div>
        )}

        {!reviewing ? (
          <form onSubmit={handleReview} className="space-y-6">
            <Card>
              <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                {t.citizen.reportPage.stepDescribe}
              </h2>
              <div className="space-y-4">
                <div>
                  <label htmlFor="desc-en" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                    {t.citizen.reportPage.descriptionEnLabel}
                  </label>
                  <textarea
                    id="desc-en"
                    rows={3}
                    value={descriptionEn}
                    onChange={(e) => setDescriptionEn(e.target.value)}
                    placeholder="Example: Drain is blocked near Main Road and streetlights are not working."
                    className="w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] p-3.5 text-base text-[#F4F7FC] placeholder:text-[#A9B8CC]/60 focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
                  />
                </div>
                <div>
                  <label htmlFor="desc-te" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                    {t.citizen.reportPage.descriptionTeLabel}
                  </label>
                  <textarea
                    id="desc-te"
                    rows={3}
                    value={descriptionTe}
                    onChange={(e) => setDescriptionTe(e.target.value)}
                    placeholder="ఉదాహరణ: మా వీధిలో డ్రైనేజీ మూసుకుపోయింది మరియు వీధి దీపాలు వెలగడం లేదు."
                    className="w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] p-3.5 text-base text-[#F4F7FC] placeholder:text-[#A9B8CC]/60 focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
                  />
                </div>
              </div>
            </Card>

            <Card>
              <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                {t.citizen.reportPage.stepCategories}
              </h2>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {CIVIC_CATEGORY_SLUGS.map((slug) => {
                  const active = selectedCategories.includes(slug);
                  return (
                    <button
                      key={slug}
                      type="button"
                      onClick={() => toggleCategory(slug)}
                      aria-pressed={active}
                      className={cn(
                        "flex min-h-12 items-center justify-between gap-2 rounded-xl border px-4 py-3 text-left text-sm font-semibold transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]",
                        active
                          ? "border-[#E6B85C] bg-[#E6B85C]/18 text-[#F4F7FC]"
                          : "border-[#36C5F0]/25 bg-[#07111F]/65 text-[#A9B8CC] hover:border-[#36C5F0]/60",
                      )}
                    >
                      <span>{t.categories[slug]}</span>
                      {active && <CheckCircle2 className="h-4 w-4 shrink-0 text-[#E6B85C]" aria-hidden="true" />}
                    </button>
                  );
                })}
              </div>
            </Card>

            <Card>
              <h2 className="mb-4 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                {t.citizen.reportPage.stepLocation}
              </h2>
              <div className="space-y-4">
                <div>
                  <label htmlFor="loc-address" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                    {t.citizen.reportPage.addressLabel}
                  </label>
                  <input
                    id="loc-address"
                    type="text"
                    value={address}
                    onChange={(e) => setAddress(e.target.value)}
                    className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC] focus-visible:border-[#36C5F0] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36C5F0]/60"
                  />
                </div>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div>
                    <label htmlFor="area-type" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                      {t.citizen.reportPage.areaLabel}
                    </label>
                    <select
                      id="area-type"
                      value={area}
                      onChange={(e) => setArea(e.target.value as AreaClassification)}
                      className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-3 text-base text-[#F4F7FC]"
                    >
                      <option value="unknown">{t.citizen.reportPage.areaUnknown}</option>
                      <option value="urban">{t.citizen.reportPage.areaUrban}</option>
                      <option value="rural">{t.citizen.reportPage.areaRural}</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="loc-lat" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                      Latitude
                    </label>
                    <input
                      id="loc-lat"
                      type="number"
                      step="any"
                      value={latitude}
                      onChange={(e) => setLatitude(e.target.value)}
                      className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
                    />
                  </div>
                  <div>
                    <label htmlFor="loc-lng" className="mb-1.5 block text-sm font-medium text-[#F4F7FC]">
                      Longitude
                    </label>
                    <input
                      id="loc-lng"
                      type="number"
                      step="any"
                      value={longitude}
                      onChange={(e) => setLongitude(e.target.value)}
                      className="h-12 w-full rounded-xl border border-[#36C5F0]/35 bg-[#07111F] px-4 text-base text-[#F4F7FC]"
                    />
                  </div>
                </div>
                <Button type="button" variant="outline" size="sm" onClick={handleGps}>
                  <MapPin className="h-4 w-4 text-[#36C5F0]" aria-hidden="true" />
                  <span>{t.citizen.reportPage.useGps}</span>
                </Button>
                {gpsError && <p className="text-xs text-[#E6B85C]">{gpsError}</p>}
              </div>
            </Card>

            <Card>
              <h2 className="mb-3 font-[family-name:var(--font-display)] text-lg font-bold text-[#F4F7FC]">
                {t.citizen.reportPage.stepEvidence}
              </h2>
              <label className="flex min-h-20 cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-[#36C5F0]/45 bg-[#07111F]/60 px-4 py-5 text-center hover:border-[#36C5F0]">
                <Paperclip className="h-5 w-5 text-[#36C5F0]" aria-hidden="true" />
                <span className="text-sm font-medium text-[#F4F7FC]">
                  Select photos or PDF (max 10 MiB each)
                </span>
                <input
                  type="file"
                  multiple
                  accept="image/jpeg,image/png,image/webp,application/pdf"
                  onChange={handleFileChange}
                  className="sr-only"
                />
              </label>
              {files.length > 0 && (
                <ul className="mt-3 space-y-1 text-xs text-[#36C5F0]">
                  {files.map((file) => (
                    <li key={`${file.name}-${file.size}`}>
                      {file.name} ({Math.round(file.size / 1024)} KiB)
                    </li>
                  ))}
                </ul>
              )}
              <p className="mt-3 flex items-start gap-2 text-xs text-[#A9B8CC]">
                <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#E6B85C]" aria-hidden="true" />
                <span>{t.citizen.reportPage.evidenceNote}</span>
              </p>
            </Card>

            <div className="flex justify-end">
              <Button type="submit" variant="gold" size="lg">
                {t.citizen.reportPage.reviewBtn}
              </Button>
            </div>
          </form>
        ) : (
          <Card className="thor-glass thor-gold-border space-y-5">
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
              {t.citizen.reportPage.stepReview}
            </h2>
            <div className="space-y-3 rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/60 p-4 text-sm">
              <p>
                <span className="font-semibold text-[#36C5F0]">Categories ({selectedCategories.length}): </span>
                <span className="text-[#F4F7FC]">
                  {selectedCategories.map((slug) => t.categories[slug]).join(", ")}
                </span>
              </p>
              <p>
                <span className="font-semibold text-[#36C5F0]">Description: </span>
                <span className="text-[#F4F7FC]">
                  {(locale === "te" ? descriptionTe : descriptionEn) || descriptionEn || descriptionTe}
                </span>
              </p>
              <p>
                <span className="font-semibold text-[#36C5F0]">Area: </span>
                <span className="uppercase text-[#F4F7FC]">{area}</span>
                {address ? ` — ${address}` : ""}
              </p>
              {latitude && longitude && (
                <p>
                  <span className="font-semibold text-[#36C5F0]">Coordinates: </span>
                  <span className="font-mono text-[#F4F7FC]">
                    {latitude}, {longitude}
                  </span>
                </p>
              )}
              <p>
                <span className="font-semibold text-[#36C5F0]">Attachments: </span>
                <span className="text-[#F4F7FC]">{files.length} file(s)</span>
              </p>
            </div>

            <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
              <Button type="button" variant="outline" size="lg" onClick={() => setReviewing(false)}>
                {t.citizen.reportPage.editBtn}
              </Button>
              <Button
                type="button"
                variant="gold"
                size="lg"
                disabled={submitting}
                onClick={() => void handleSubmit()}
              >
                {submitting ? t.citizen.reportPage.submitting : t.citizen.reportPage.submitBtn}
              </Button>
            </div>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
