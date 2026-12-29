import { describe, expect, it } from "vitest";
import {
  CHUNK_SAMPLE_COUNT,
  int16ToBase64,
  resampleFloat32ToInt16,
  TARGET_SAMPLE_RATE,
} from "@/lib/voice/audio-resample";

describe("Browser Audio Resampling & PCM16 Conversion", () => {
  it("resamples 48 kHz mono Float32 down to 16 kHz Int16 accurately", () => {
    const input = new Float32Array(48_000);
    for (let i = 0; i < input.length; i++) {
      input[i] = 0.5;
    }

    const resampled = resampleFloat32ToInt16(input, 48_000, TARGET_SAMPLE_RATE);
    expect(resampled.length).toBe(16_000);
    expect(CHUNK_SAMPLE_COUNT).toBe(1_600);
    expect(resampled[0]).toBeGreaterThan(16_000);
    expect(resampled[0]).toBeLessThanOrEqual(16_400);
  });

  it("clamps out-of-range samples and encodes Int16 PCM to base64", () => {
    const clamped = resampleFloat32ToInt16(new Float32Array([-3, 0, 3]), 16_000, 16_000);
    expect(Array.from(clamped)).toEqual([-32768, 0, 32767]);
    const b64 = int16ToBase64(clamped.buffer as ArrayBuffer);
    expect(b64.length).toBeGreaterThan(0);
  });
});
