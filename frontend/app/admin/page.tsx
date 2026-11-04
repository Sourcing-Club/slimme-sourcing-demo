import { Heading } from "@rijkshuisstijl-community/components-react";
import { AdminSection } from "@/features/admin/AdminSection";
import { ErrorLog } from "@/features/admin/ErrorLog";
import { ExportLog } from "@/features/admin/ExportLog";
import { ModelQuality } from "@/features/admin/ModelQuality";
import { SystemStatus } from "@/features/admin/SystemStatus";

// Scherm 8 (AOE Bijlage A): draait alles, matcht de AI nog goed, welke fouten waren er en wie exporteerde wat.
export default function AdminPage() {
  return (
    <>
      <Heading level={1}>Beheer</Heading>
      <AdminSection id="status" title="Status van de onderdelen">
        <SystemStatus />
      </AdminSection>
      {/* Onder elkaar, niet naast elkaar zoals in de wireframe: anders passen de tabellen niet. */}
      <AdminSection id="model-quality" title="Goedgekeurd per week (modeldrift)">
        <ModelQuality />
      </AdminSection>
      <AdminSection id="errors" title="Laatste fouten">
        <ErrorLog />
      </AdminSection>
      <AdminSection id="exports" title="Exports van kandidatenlijsten">
        <ExportLog />
      </AdminSection>
    </>
  );
}
