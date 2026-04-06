import { ReportContent } from '@/components/report/report-content';
import { ReportProgressView } from '@/components/report/report-progress';

export default async function ReportDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <ReportProgressView reportId={id} />
      <ReportContent reportId={id} />
    </div>
  );
}
