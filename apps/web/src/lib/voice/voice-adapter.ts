import type { Locale } from "@/lib/i18n/locales";
import type { VoiceProviderAdapter } from "@/lib/voice/voice-types";

/**
 * Honest Phase 3 voice adapter placeholder.
 * Live Sarvam AI STT/TTS integration is planned for Phase 4.
 * Calling startListening() throws honestly rather than fabricating a transcript.
 */
export class UnconfiguredSarvamVoiceAdapter implements VoiceProviderAdapter {
  readonly providerName = "Sarvam AI STT/TTS (Planned — Phase 4)";
  readonly isAvailable = false;

  async startListening(_locale: Locale): Promise<string | null> {
    void _locale;
    throw new Error(
      "Voice recognition provider (Sarvam AI) is not connected in Phase 3. Use the typed command bar or manual buttons.",
    );
  }

  stopListening(): void {
    // No active audio stream in Phase 3
  }

  async speak(_text: string, _locale: Locale): Promise<void> {
    void _text;
    void _locale;
    // No synthesized TTS playback in Phase 3
  }
}

export const defaultVoiceAdapter: VoiceProviderAdapter = new UnconfiguredSarvamVoiceAdapter();
