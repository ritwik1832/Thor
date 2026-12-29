/**
 * Pure audio resampling & signed 16-bit LE PCM utilities (TypeScript mirror
 * of public/audio/pcm-processor.worklet.js for testing and fallback capture).
 */
export const TARGET_SAMPLE_RATE = 16_000;
export const CHUNK_DURATION_MS = 100;
export const CHUNK_SAMPLE_COUNT = (TARGET_SAMPLE_RATE * CHUNK_DURATION_MS) / 1000; // 1600

export function float32ToInt16Sample(sample: number): number {
  const clamped = Math.max(-1, Math.min(1, sample));
  return clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
}

/**
 * Resample mono Float32 samples from `srcRate` (e.g. 48000 Hz) to `dstRate`
 * (16000 Hz) using boxcar averaging and return signed Int16 LE samples.
 */
export function resampleFloat32ToInt16(
  input: Float32Array,
  srcRate: number,
  dstRate: number = TARGET_SAMPLE_RATE,
): Int16Array {
  if (srcRate <= 0 || dstRate <= 0) {
    throw new Error("Sample rates must be positive.");
  }
  if (input.length === 0) {
    return new Int16Array(0);
  }
  if (srcRate === dstRate) {
    const exact = new Int16Array(input.length);
    for (let i = 0; i < input.length; i++) {
      exact[i] = float32ToInt16Sample(input[i]);
    }
    return exact;
  }

  const outLen = Math.max(1, Math.round((input.length * dstRate) / srcRate));
  const out = new Int16Array(outLen);
  const ratio = srcRate / dstRate;

  if (srcRate > dstRate) {
    for (let i = 0; i < outLen; i++) {
      const start = Math.floor(i * ratio);
      const end = Math.min(input.length, Math.max(start + 1, Math.floor((i + 1) * ratio)));
      let sum = 0;
      for (let j = start; j < end; j++) {
        sum += input[j];
      }
      out[i] = float32ToInt16Sample(sum / (end - start));
    }
  } else {
    const scale = outLen > 1 ? (input.length - 1) / (outLen - 1) : 0;
    for (let i = 0; i < outLen; i++) {
      const pos = i * scale;
      const left = Math.floor(pos);
      const right = Math.min(input.length - 1, left + 1);
      const frac = pos - left;
      out[i] = float32ToInt16Sample(input[left] * (1 - frac) + input[right] * frac);
    }
  }

  return out;
}

export function int16ToBase64(pcm: ArrayBuffer): string {
  const bytes = new Uint8Array(pcm);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}
