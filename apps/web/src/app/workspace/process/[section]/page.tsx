import { notFound } from "next/navigation";
import { ProcessWorkspace } from "@/components/process-workspace";

export default async function ProcessPage({ params, searchParams }: {
  params: Promise<{ section: string }>;
  searchParams: Promise<{ mode?: string }>;
}) {
  const { section } = await params;
  const { mode } = await searchParams;
  if (!["milling", "clarification", "evaporation", "crystallization", "boilers", "power", "water", "reports", "configuration", "simulation"].includes(section)) notFound();
  return <ProcessWorkspace key={`${section}-${mode}`} section={section} simulation={section === "simulation" || mode === "simulation"} />;
}
