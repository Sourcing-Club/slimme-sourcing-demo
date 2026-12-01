import { Heading } from "@rijkshuisstijl-community/components-react";
import { AdminSection } from "@/features/admin/AdminSection";
import { ErrorLog } from "@/features/admin/ErrorLog";
import { ModelQuality } from "@/features/admin/ModelQuality";
import { SystemStatus } from "@/features/admin/SystemStatus";

// Scherm 8 (AOE Bijlage A): draait alles, matcht de AI nog goed en welke fouten waren er.
// Geen blok met exports zoals in de wireframe: de Word-export is eruit, die paste niet bij de werkwijze van HR.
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
    </>
  );
}
