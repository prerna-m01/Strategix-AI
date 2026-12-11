import type { ProjectCountByStatus } from '../../types/analytics'
import { statusRank } from '../../lib/campaigns'
import { stageLabel } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

/** Projects per stage, in lifecycle order: planned -> completed. */
export function ProjectStatusChart({
  data,
}: {
  data: ProjectCountByStatus[]
}) {
  const ordered = [...data].sort((a, b) => statusRank(a.status) - statusRank(b.status))

  return (
    <RankedBarChart
      valueName="Projects"
      allowDecimals={false}
      keepOrder
      data={ordered.map((row) => ({ label: stageLabel(row.status), value: row.project_count }))}
    />
  )
}
