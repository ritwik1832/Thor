"use client";

export function VoiceTranscript({
  transcript,
  feedback,
}: {
  transcript: string | null;
  feedback: string | null;
}) {
  if (!transcript && !feedback) return null;

  return (
    <div
      className="w-full max-w-2xl space-y-2 rounded-xl border border-[#36C5F0]/25 bg-[#07111F]/70 p-4 text-left"
      aria-live="polite"
    >
      {transcript && (
        <p className="text-sm text-[#A9B8CC]">
          <span className="font-semibold text-[#36C5F0]">Input: </span>
          <span className="text-[#F4F7FC]">{transcript}</span>
        </p>
      )}
      {feedback && (
        <p className="text-sm leading-relaxed text-[#E6B85C]" data-testid="voice-feedback">
          {feedback}
        </p>
      )}
    </div>
  );
}
