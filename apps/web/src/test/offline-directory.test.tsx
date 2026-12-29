import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import OfflineDirectoryPage from "@/app/directory/page";
import { Providers } from "@/app/providers";

describe("Offline Government Contact Directory", () => {
  it("shows verified national emergency helplines offline with tel: links", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));

    render(
      <Providers>
        <OfflineDirectoryPage />
      </Providers>,
    );

    await waitFor(() => {
      expect(screen.getByText(/National Emergency Response Support System/i)).toBeInTheDocument();
    });

    const link112 = screen.getByRole("link", { name: "112" });
    expect(link112).toHaveAttribute("href", "tel:112");

    const link108 = screen.getByRole("link", { name: "108" });
    expect(link108).toHaveAttribute("href", "tel:108");

    fireEvent.click(screen.getByRole("button", { name: /Electricity Offices/i }));
    expect(screen.getByRole("link", { name: "1912" })).toHaveAttribute("href", "tel:1912");
    expect(screen.queryByRole("link", { name: "108" })).not.toBeInTheDocument();
  });
});
