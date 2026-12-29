"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Activity, ArrowLeft, Mic, Square } from "lucide-react";
import { RoleGuard } from "@/components/auth/role-guard";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/lib/auth/auth-context";
import {
  fetchVoiceStatus,
  LiveVoiceSession,
  synthesizeVoiceSpeech,
} from "@/lib/voice/sarvam-voice-client";
import { classifyVoiceIntent, routeVoiceCommand } from "@/lib/voice/voice-command-router";
import type { VoiceDiagnosticSnapshot, VoiceStatusPayload } from "@/lib/voice/voice-types";

const INITIAL_DIAG: VoiceDiagnosticSnapshot = {
  micPermission: "unknown",
  micStatus: "idle",
  audioCaptureStatus: "idle",
  audioSampleRate: null,
  chunksSent: 0,
  wsStatus: "closed",
  authStatus: "unauthenticated",
  sarvamStatus: "idle",
  partialTranscript: "",
  finalTranscript: "",
  detectedLanguage: null,
  commandClassification: null,
  commandResult: null,
  ttsStatus: "idle",
  playbackStatus: "idle",
  lastSafeError: null,
};

function VoiceDiagnosticsContent() {
  const { accessToken, status: authState } = useAuth();
  const sessionRef = useRef<LiveVoiceSession | null>(null);
  const [diag, setDiag] = useState<VoiceDiagnosticSnapshot>(INITIAL_DIAG);
  const [backendStatus, setBackendStatus] = useState<VoiceStatusPayload | null>(null);
  const [probeText, setProbeText] = useState("Open my complaints");

  const prodDisabled =
    process.env.NODE_ENV === "production" &&
    process.env.NEXT_PUBLIC_ENABLE_VOICE_DIAGNOSTICS !== "true";

  useEffect(() => {
    const controller = new AbortController();
    fetchVoiceStatus(controller.signal)
      .then((res) => {
        setBackendStatus(res);
        setDiag((prev) => ({
          ...prev,
          ttsStatus: res.tts_configured ? "ready" : "unavailable",
          authStatus: authState === "authenticated" ? "authenticated" : "unauthenticated",
        }));
      })
      .catch(() => {
        setDiag((prev) => ({
          ...prev,
          sarvamStatus: "error",
          lastSafeError: "Backend /api/v1/voice/status unreachable.",
        }));
      });
    return () => {
      controller.abort();
      sessionRef.current?.cleanup();
    };
  }, [authState]);

  if (prodDisabled) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center">
        <Card className="bg-[#14243A] space-y-2">
          <h1 className="text-xl font-bold text-[#F4F7FC]">Voice Diagnostics Disabled</h1>
          <p className="text-sm text-[#A9B8CC]">
            This diagnostic console is disabled in production unless explicitly enabled via{" "}
            <code>NEXT_PUBLIC_ENABLE_VOICE_DIAGNOSTICS=true</code>.
          </p>
        </Card>
      </div>
    );
  }

  async function handleStartMicTest() {
    if (!accessToken) {
      setDiag((p) => ({ ...p, lastSafeError: "Sign in as admin to run live WebSocket mic test." }));
      return;
    }
    if (!sessionRef.current) sessionRef.current = new LiveVoiceSession();
    await sessionRef.current.start(accessToken, "auto", {
      onState: (s) => {
        if (s === "completed") setDiag((p) => ({ ...p, micStatus: "stopped", wsStatus: "closed" }));
      },
      onDiagnostic: (patch) => setDiag((p) => ({ ...p, ...patch })),
      onPartialTranscript: (text, lang) =>
        setDiag((p) => ({ ...p, partialTranscript: text, detectedLanguage: lang ?? p.detectedLanguage })),
      onLanguageDetected: (lang) => setDiag((p) => ({ ...p, detectedLanguage: lang })),
      onFinalTranscript: (text, lang) => {
        const intent = classifyVoiceIntent(text);
        const routed = routeVoiceCommand(text);
        setDiag((p) => ({
          ...p,
          finalTranscript: text,
          detectedLanguage: lang ?? p.detectedLanguage,
          commandClassification: intent,
          commandResult: routed.matched ? `${routed.commandId} -> ${routed.action.type}` : routed.reason,
        }));
      },
      onError: (_code, message) => setDiag((p) => ({ ...p, lastSafeError: message })),
    });
  }

  function handleStop() {
    sessionRef.current?.stop();
    setDiag((p) => ({ ...p, micStatus: "stopped", audioCaptureStatus: "idle", wsStatus: "closed" }));
  }

  function handleClassifyProbe() {
    const intent = classifyVoiceIntent(probeText);
    const routed = routeVoiceCommand(probeText);
    setDiag((p) => ({
      ...p,
      finalTranscript: probeText,
      commandClassification: intent,
      commandResult: routed.matched
        ? `${routed.commandId} (${routed.action.type})`
        : `not matched (${routed.reason})`,
    }));
  }

  async function handleTtsTest() {
    if (!accessToken) {
      setDiag((p) => ({ ...p, ttsStatus: "error", lastSafeError: "Sign in required for TTS test." }));
      return;
    }
    setDiag((p) => ({ ...p, ttsStatus: "synthesizing" }));
    try {
      const blob = await synthesizeVoiceSpeech(accessToken, "Opening your complaints.", "en-IN");
      setDiag((p) => ({ ...p, ttsStatus: "ready", playbackStatus: "playing" }));
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.onended = () => {
        URL.revokeObjectURL(url);
        setDiag((p) => ({ ...p, playbackStatus: "ended" }));
      };
      audio.onerror = () => {
        URL.revokeObjectURL(url);
        setDiag((p) => ({ ...p, playbackStatus: "failed" }));
      };
      await audio.play();
    } catch (err) {
      setDiag((p) => ({
        ...p,
        ttsStatus: "error",
        playbackStatus: "failed",
        lastSafeError: err instanceof Error ? err.message : "TTS failed.",
      }));
    }
  }

  const rows: Array<[string, string]> = [
    ["Microphone permission", diag.micPermission],
    ["Microphone status", diag.micStatus],
    ["Audio capture status", diag.audioCaptureStatus],
    ["Hardware sample rate", diag.audioSampleRate ? `${diag.audioSampleRate} Hz → 16000 Hz PCM16` : "not started"],
    ["PCM16 chunks sent", String(diag.chunksSent)],
    ["WebSocket status", diag.wsStatus],
    ["Authentication status", diag.authStatus],
    ["Sarvam STT status", backendStatus?.stt_configured ? `${diag.sarvamStatus} (${backendStatus.stt_model})` : "not configured"],
    ["Partial transcript", diag.partialTranscript || "—"],
    ["Final transcript", diag.finalTranscript || "—"],
    ["Detected language", diag.detectedLanguage || "—"],
    ["Command classification", diag.commandClassification || "—"],
    ["Command execution result", diag.commandResult || "—"],
    ["TTS generation status", diag.ttsStatus],
    ["Audio playback status", diag.playbackStatus],
    ["Latest safe error", diag.lastSafeError || "none"],
  ];

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <section className="thor-glass thor-gold-border rounded-3xl p-6 space-y-3">
        <Link
          href="/thor/command-center"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#36C5F0] hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to THOR Command Centre
        </Link>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="flex items-center gap-2 font-[family-name:var(--font-display)] text-2xl font-bold text-[#F4F7FC]">
            <Activity className="h-6 w-6 text-[#36C5F0]" aria-hidden="true" />
            Voice Pipeline Diagnostics
          </h1>
          <Badge variant="gold">Zero Secrets Exposed</Badge>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="primary" size="sm" onClick={() => void handleStartMicTest()}>
            <Mic className="h-4 w-4" aria-hidden="true" />
            Start Mic + WS Test
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={handleStop}>
            <Square className="h-4 w-4" aria-hidden="true" />
            Stop
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => void handleTtsTest()}>
            Test Sarvam TTS
          </Button>
        </div>
      </section>

      <Card className="bg-[#14243A] space-y-3">
        <h2 className="text-sm font-bold text-[#F4F7FC]">Offline Command Router Probe</h2>
        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            value={probeText}
            onChange={(e) => setProbeText(e.target.value)}
            className="flex-1 min-w-60 rounded-lg border border-[#36C5F0]/30 bg-[#07111F] px-3 py-2 text-sm text-[#F4F7FC]"
          />
          <Button type="button" variant="outline" size="sm" onClick={handleClassifyProbe}>
            Classify
          </Button>
        </div>
      </Card>

      <Card className="bg-[#14243A]">
        <dl className="grid grid-cols-1 gap-2 sm:grid-cols-2 text-xs">
          {rows.map(([label, value]) => (
            <div
              key={label}
              className="rounded-xl border border-[#36C5F0]/20 bg-[#07111F]/65 px-3 py-2"
            >
              <dt className="text-[#A9B8CC]">{label}</dt>
              <dd className="mt-0.5 break-words font-mono font-semibold text-[#F4F7FC]">{value}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </div>
  );
}

export default function VoiceDiagnosticsPage() {
  return (
    <AppShell>
      <RoleGuard allowedRoles={["admin"]} workspaceName="Voice Diagnostics">
        <VoiceDiagnosticsContent />
      </RoleGuard>
    </AppShell>
  );
}
