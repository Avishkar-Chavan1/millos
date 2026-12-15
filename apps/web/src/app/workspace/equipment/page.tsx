import { OperationsModule } from "@/components/operations-module";

export const instant = false;

export default async function EquipmentPage({ searchParams }: {
  searchParams: Promise<{ record?: string }>;
}) {
  return <OperationsModule kind="equipment" recordId={(await searchParams).record} />;
}
