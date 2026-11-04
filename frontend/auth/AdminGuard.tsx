"use client";

import type { ReactNode } from "react";
import { ErrorMessage } from "@/components/ErrorMessage";
import { useUserStore } from "./user-store";

// Toont de pagina alleen aan een beheerder. Staat binnen AuthGuard, dus er is altijd een ingelogde gebruiker.
// Ook dit is gemak voor de gebruiker: de backend moet een recruiter zelf weigeren (403).
export function AdminGuard({ children }: { children: ReactNode }) {
  const user = useUserStore((state) => state.user);

  if (user?.role === "admin") return children;
  return (
    <ErrorMessage
      title="Je hebt geen toegang tot deze pagina"
      detail="Alleen een beheerder kan het beheer openen."
    />
  );
}
