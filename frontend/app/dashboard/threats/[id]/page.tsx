import { ThreatDetailPage as ThreatDetailView } from "@/features/threats";

export default async function ThreatDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <ThreatDetailView articleId={id} />;
}
