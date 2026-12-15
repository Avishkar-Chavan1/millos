import { OperationsModule } from "@/components/operations-module";

export const instant = false;

export default async function BreakdownsPage({ searchParams }: {
  searchParams: Promise<{ record?: string }>;
}) {
  return <OperationsModule kind="breakdowns" recordId={(await searchParams).record} />;
}
