"use client";

import { useEffect, useRef, useState } from "react";
import { Camera, ImagePlus, ShieldCheck, Trash2, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { analyzeOptionalPhoto, type VisionAssessment } from "@/lib/api/vision";
import { useLocale } from "@/lib/i18n/locale-context";

const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const MAX_BYTES = 8 * 1024 * 1024;

interface OptionalPhotoCaptureProps {
  accessToken: string | null;
  citizenStatement?: string;
  onAssessment?: (assessment: VisionAssessment | null) => void;
}

export function OptionalPhotoCapture({
  accessToken,
  citizenStatement,
  onAssessment,
}: OptionalPhotoCaptureProps) {
  const { locale } = useLocale();
  const isTe = locale === "te";

  const cameraRef = useRef<HTMLInputElement | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [skipped, setSkipped] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [assessment, setAssessment] = useState<VisionAssessment | null>(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function handleSelect(file: File | undefined) {
    if (!file) return;
    setError(null);
    setAssessment(null);
    onAssessment?.(null);

    if (!ALLOWED_TYPES.has(file.type)) {
      setError(
        isTe
          ? "JPEG, PNG లేదా WebP ఫోటోలు మాత్రమే అనుమతించబడతాయి (PDF అవసరం లేదు)."
          : "Only JPEG, PNG, or WebP photographs are accepted (no PDF/DOCX required).",
      );
      return;
    }
    if (file.size > MAX_BYTES) {
      setError(isTe ? "ఫోటో పరిమాణం 8MB లోపు ఉండాలి." : "Photograph must be under 8 MB.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setSkipped(false);
  }

  function handleRemove() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl(null);
    setAssessment(null);
    setError(null);
    onAssessment?.(null);
    if (cameraRef.current) cameraRef.current.value = "";
    if (fileRef.current) fileRef.current.value = "";
  }

  async function handleAnalyze() {
    if (!selectedFile || !accessToken) {
      setError(
        isTe
          ? "ఫోటో విశ్లేషణకు దయచేసి ముందుగా సైన్ ఇన్ చేయండి."
          : "Please sign in first to run optional photo assessment.",
      );
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const result = await analyzeOptionalPhoto(accessToken, selectedFile, {
        citizenStatement,
      });
      setAssessment(result);
      onAssessment?.(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Vision analysis unavailable.");
    } finally {
      setAnalyzing(false);
    }
  }

  if (skipped && !selectedFile) {
    return (
      <div className="flex w-full max-w-2xl items-center justify-between rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/60 px-4 py-2.5 text-xs text-[#A9B8CC]">
        <span>
          {isTe
            ? "ఫోటో లేకుండానే మీ వాయిస్ ఫిర్యాదు కొనసాగుతుంది."
            : "Continuing with voice-only complaint (no photo needed)."}
        </span>
        <button
          type="button"
          onClick={() => setSkipped(false)}
          className="font-semibold text-[#36C5F0] hover:underline cursor-pointer"
        >
          {isTe ? "ఫోటో జోడించండి" : "Add photo"}
        </button>
      </div>
    );
  }

  return (
    <div className="w-full max-w-2xl rounded-2xl border border-[#36C5F0]/25 bg-[#07111F]/70 p-4 text-left space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold text-[#F4F7FC]">
          {isTe
            ? "మీ ఫిర్యాదుకు సహాయకంగా ఫోటో తీయాలనుకుంటున్నారా? (ఐచ్ఛికం)"
            : "Would you like to take a photograph to support your complaint? (Optional)"}
        </p>
        <Badge variant="neutral" className="text-[10px]">
          {isTe ? "తప్పనిసరి కాదు" : "Optional"}
        </Badge>
      </div>

      {/* Hidden inputs — image MIME types only (NO PDF/DOCX) */}
      <input
        ref={cameraRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        capture="environment"
        aria-label={isTe ? "కెమెరాతో ఫోటో తీయండి" : "Take photograph with camera"}
        className="sr-only"
        onChange={(e) => handleSelect(e.target.files?.[0])}
      />
      <input
        ref={fileRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        aria-label={isTe ? "గ్యాలరీ నుండి ఫోటో ఎంచుకోండి" : "Choose photograph from device"}
        className="sr-only"
        onChange={(e) => handleSelect(e.target.files?.[0])}
      />

      {!previewUrl ? (
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => cameraRef.current?.click()}>
            <Camera className="h-4 w-4" aria-hidden="true" />
            {isTe ? "ఫోటో తీయండి" : "Take Photo"}
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => fileRef.current?.click()}>
            <ImagePlus className="h-4 w-4" aria-hidden="true" />
            {isTe ? "ఫోటో ఎంచుకోండి" : "Choose Image"}
          </Button>
          <Button type="button" variant="ghost" size="sm" onClick={() => setSkipped(true)}>
            <X className="h-4 w-4" aria-hidden="true" />
            {isTe ? "వద్దు — వాయిస్ మాత్రమే" : "No, continue voice-only"}
          </Button>
        </div>
      ) : (
        <div className="space-y-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={previewUrl}
            alt={isTe ? "ఎంచుకున్న ఫిర్యాదు ఫోటో" : "Selected complaint photograph preview"}
            className="max-h-56 w-auto rounded-xl border border-[#36C5F0]/30 object-contain"
          />
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="primary" size="sm" onClick={() => void handleAnalyze()} disabled={analyzing}>
              {analyzing
                ? isTe
                  ? "పరిశీలిస్తున్నాము…"
                  : "Assessing…"
                : isTe
                  ? "ఐచ్ఛిక దృశ్య పరిశీలన"
                  : "Inspect Photo (Optional)"}
            </Button>
            <Button type="button" variant="outline" size="sm" onClick={() => cameraRef.current?.click()}>
              <Camera className="h-4 w-4" aria-hidden="true" />
              {isTe ? "మళ్లీ తీయండి" : "Retake"}
            </Button>
            <Button type="button" variant="ghost" size="sm" onClick={handleRemove}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              {isTe ? "తొలగించండి" : "Remove"}
            </Button>
          </div>
        </div>
      )}

      <p className="flex items-center gap-1.5 text-[11px] text-[#A9B8CC]">
        <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[#36C5F0]" aria-hidden="true" />
        <span>
          {isTe
            ? "మీ గోప్యత కోసం ఫోటోలోని GPS / EXIF సమాచారం సర్వర్‌లో తొలగించబడుతుంది."
            : "EXIF & embedded GPS metadata are stripped server-side for privacy. Photos are never required."}
        </span>
      </p>

      {error && (
        <p role="alert" className="rounded-lg border border-[#E6B85C]/40 bg-[#E6B85C]/10 px-3 py-2 text-xs text-[#E6B85C]">
          {error}
        </p>
      )}

      {assessment && (
        <div className="space-y-2 rounded-xl border border-[#36C5F0]/30 bg-[#14243A] p-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold text-[#F4F7FC]">
              {isTe ? "దృశ్య పరిశీలన ఫలితం" : "Visual Assessment (Human Review Required)"}
            </span>
            <Badge variant="gold" className="text-[10px]">
              {assessment.confidence_label}
            </Badge>
          </div>
          {assessment.detected_categories.length > 0 && (
            <p className="text-[#36C5F0]">
              Categories: {assessment.detected_categories.join(", ")}
            </p>
          )}
          <ul className="space-y-1 text-[#A9B8CC]">
            {assessment.observations.map((obs) => (
              <li key={`${obs.finding}-${obs.description}`}>
                • <strong className="text-[#F4F7FC]">{obs.finding}:</strong> {obs.description} (
                {Math.round(obs.model_score * 100)}% est.)
              </li>
            ))}
          </ul>
          {assessment.limitations.length > 0 && (
            <p className="text-[11px] italic text-[#E6B85C]">
              Limitations: {assessment.limitations[0]}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
