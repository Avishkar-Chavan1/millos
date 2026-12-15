import { OperationsModule } from "@/components/operations-module";

export const instant = false;

export default async function HandoversPage({ searchParams }: {
  searchParams: Promise<{ record?: string }>;
}) {
  return <OperationsModule kind="handovers" recordId={(await searchParams).record} />;
}
