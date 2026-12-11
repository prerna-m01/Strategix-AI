import type { ProjectCountByCompany } from '../../types/analytics'
import { disambiguateLabel } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

export function ProjectByCompanyChart({
  data,
}: {
  data: ProjectCountByCompany[]
}) {
  const allNames = data.map((row) => ({ name: row.company_name, id: row.company_id }))

  return (
    <RankedBarChart
      valueName="Projects"
      allowDecimals={false}
      data={data.map((row) => ({
        label: disambiguateLabel(row.company_name, row.company_id, allNames),
        value: row.project_count,
      }))}
    />
  )
}
