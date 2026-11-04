import { Heading } from "@rijkshuisstijl-community/components-react";
import { SystemStatus } from "@/features/admin/SystemStatus";

export default function AdminPage() {
  return (
    <>
      <Heading level={1}>Beheer</Heading>
      <SystemStatus />
    </>
  );
}
