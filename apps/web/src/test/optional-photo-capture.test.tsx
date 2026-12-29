import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { OptionalPhotoCapture } from "@/components/voice/OptionalPhotoCapture";
import { en } from "@/lib/i18n/en";

vi.mock("@/lib/i18n/locale-context", () => ({
  useLocale: () => ({
    locale: "en",
    setLocale: vi.fn(),
    t: en,
  }),
}));

describe("OptionalPhotoCapture", () => {
  it("allows skipping photo upload so voice-only flow continues", () => {
    render(<OptionalPhotoCapture accessToken={null} />);
    expect(screen.getByText(/^Optional$/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /continue voice-only/i }));
    expect(screen.getByText(/voice-only complaint/i)).toBeInTheDocument();
  });

  it("restricts file inputs to JPEG/PNG/WebP (never PDF/DOCX)", () => {
    render(<OptionalPhotoCapture accessToken={null} />);
    const cameraInput = screen.getByLabelText(/Take photograph with camera/i);
    const galleryInput = screen.getByLabelText(/Choose photograph from device/i);
    expect(cameraInput.getAttribute("accept")).toBe("image/jpeg,image/png,image/webp");
    expect(cameraInput.getAttribute("capture")).toBe("environment");
    expect(galleryInput.getAttribute("accept")).toBe("image/jpeg,image/png,image/webp");
  });
});
