/**
 * PRAJAVOICE 360 — AudioWorkletProcessor for Real-Time Speech Capture.
 *
 * Captures mono Float32 samples at the browser hardware sample rate (commonly
 * 48,000 Hz or 44,100 Hz), performs anti-aliased boxcar resampling to EXACTLY
 * 16,000 Hz, converts to signed 16-bit little-endian PCM, and emits ~100 ms
 * chunks (1,600 samples = 3,200 bytes) to the main thread.
 *
 * Raw recordings are NEVER persisted to disk or permanent storage.
 */
class Pcm16ResampleProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const opts = (options && options.processorOptions) || {};
    this.targetSampleRate = opts.targetSampleRate || 16000;
    this.chunkSamples = opts.chunkSamples || 1600; // 100 ms at 16 kHz
    this.sourceRate = sampleRate; // Global AudioWorklet sampleRate
    this.ratio = this.sourceRate / this.targetSampleRate;
    this.readIndex = 0;
    this.inputQueue = [];
    this.outBuffer = new Int16Array(this.chunkSamples);
    this.outWriteIndex = 0;

    this.port.onmessage = (event) => {
      if (event && event.data === "flush") {
        this.flushRemaining();
      }
    };
  }

  flushRemaining() {
    if (this.outWriteIndex > 0) {
      const tail = this.outBuffer.slice(0, this.outWriteIndex);
      this.port.postMessage(tail.buffer, [tail.buffer]);
      this.outWriteIndex = 0;
    }
  }

  floatToInt16(sample) {
    const clamped = Math.max(-1, Math.min(1, sample));
    return clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0] || input[0].length === 0) {
      return true;
    }

    const channel = input[0];
    for (let i = 0; i < channel.length; i++) {
      this.inputQueue.push(channel[i]);
    }

    // Anti-aliased boxcar downsampling (handles 48 kHz -> 16 kHz cleanly)
    while (this.inputQueue.length >= Math.ceil(this.readIndex + this.ratio)) {
      const start = Math.floor(this.readIndex);
      const end = Math.max(start + 1, Math.min(this.inputQueue.length, Math.floor(this.readIndex + this.ratio)));
      let sum = 0;
      for (let j = start; j < end; j++) {
        sum += this.inputQueue[j];
      }
      const avg = sum / (end - start);
      this.outBuffer[this.outWriteIndex++] = this.floatToInt16(avg);
      this.readIndex += this.ratio;

      if (this.outWriteIndex >= this.chunkSamples) {
        const payload = this.outBuffer.slice(0);
        this.port.postMessage(payload.buffer, [payload.buffer]);
        this.outWriteIndex = 0;
      }
    }

    const consumed = Math.floor(this.readIndex);
    if (consumed > 0) {
      this.inputQueue.splice(0, consumed);
      this.readIndex -= consumed;
    }

    return true;
  }
}

registerProcessor("pcm16-resample-processor", Pcm16ResampleProcessor);
