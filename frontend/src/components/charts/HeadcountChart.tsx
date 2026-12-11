import type { HeadcountByDepartment } from '../../types/analytics'
import { disambiguateLabel } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

export function HeadcountChart({
  data,
}: {
  data: HeadcountByDepartment[]
}) {
  const allNames = data.map((row) => ({ name: row.department_name, id: row.department_id }))

  return (
    <RankedBarChart
      valueName="Employees"
      allowDecimals={false}
      data={data.map((row) => ({
        label: disambiguateLabel(row.department_name, row.department_id, allNames),
        value: row.employee_count,
      }))}
    />
  )
}
