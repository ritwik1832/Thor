import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import HomePage from "@/app/page";

describe("PRAJAVOICE 360 Landing Page", () => {
  it("renders hero, civic pillars, and honest Phase 1 disclaimer", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(<HomePage />);

    expect(
      screen.getByRole("heading", { level: 1, name: /Every Citizen Voice/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: /Urban Infrastructure/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: /Rural & Village Services/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: /Community Health Intelligence/i }),
    ).toBeInTheDocument();
    expect(screen.getByText(/No live government portals are connected/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByTestId("api-status-pill")).toHaveTextContent(/API Offline/i);
    });
  });

  it("shows API Online when FastAPI health endpoint responds ok", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "ok",
          version: "0.1.0",
          phase: "phase-1-foundation",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    render(<HomePage />);

    await waitFor(() => {
      expect(screen.getByTestId("api-status-pill")).toHaveTextContent(
        /API Online · v0.1.0 \(phase-1-foundation\)/i,
      );
    });
  });

  it("switches UI copy between English and Telugu", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("offline"));

    render(<HomePage />);

    const teluguButton = screen.getByRole("button", { name: "తెలుగు" });
    fireEvent.click(teluguButton);

    expect(teluguButton).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("heading", { level: 1, name: /ప్రతి పౌరుని గొంతుక/i }),
    ).toBeInTheDocument();

    const englishButton = screen.getByRole("button", { name: "EN" });
    fireEvent.click(englishButton);

    expect(englishButton).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("heading", { level: 1, name: /Every Citizen Voice/i }),
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByTestId("api-status-pill")).toHaveTextContent(/API Offline/i);
    });
  });
});
