import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { testUsers } from "@/mocks/data";
import { AdminGuard } from "./AdminGuard";
import { useUserStore } from "./user-store";

const [recruiter, admin] = testUsers;
const adminPage = (
  <AdminGuard>
    <p>Beheerpagina</p>
  </AdminGuard>
);

describe("AdminGuard", () => {
  it("toont de pagina aan een beheerder", () => {
    useUserStore.getState().setUser(admin);
    render(adminPage);

    expect(screen.getByText("Beheerpagina")).toBeInTheDocument();
  });

  it("toont een recruiter een melding in plaats van de pagina", () => {
    useUserStore.getState().setUser(recruiter);
    render(adminPage);

    expect(screen.getByRole("alert")).toHaveTextContent("Je hebt geen toegang tot deze pagina");
    expect(screen.queryByText("Beheerpagina")).toBeNull();
  });
});
