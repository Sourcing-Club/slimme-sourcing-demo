import { AdminGuard } from "@/auth/AdminGuard";
import { AuthGuard } from "@/auth/AuthGuard";

// Beheer (scherm 8): eerst inloggen, daarna alleen voor de rol beheerder.
export default function AdminLayout({ children }: LayoutProps<"/admin">) {
  return (
    <AuthGuard>
      <AdminGuard>{children}</AdminGuard>
    </AuthGuard>
  );
}
