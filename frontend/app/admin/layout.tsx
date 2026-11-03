import { AuthGuard } from "@/auth/AuthGuard";

// Beheer (scherm 8) alleen na inloggen. De controle op de rol beheerder komt in #162.
export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return <AuthGuard>{children}</AuthGuard>;
}
