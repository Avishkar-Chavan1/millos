import DailyView from "./view";

export const instant = false;

export default async function DailyPage({ searchParams }: {
  searchParams: Promise<{ day?: string; shift?: string }>;
}) {
  const params = await searchParams;
  return <DailyView initialDay={params.day ?? ""} initialShift={params.shift ?? ""} />;
}
