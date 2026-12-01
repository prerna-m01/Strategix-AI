import type { AverageSalaryByDepartment } from '../../types/analytics'
import { formatAmount, formatCompact } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

export function AverageSalaryChart({
  data,
}: {
  data: AverageSalaryByDepartment[]
}) {
  return (
    <RankedBarChart
      valueName="Average salary"
      formatValue={formatAmount}
      formatTick={formatCompact}
      data={data.map((row) => ({
        label: row.department_name,
        value: row.average_salary,
      }))}
    />
  )
}
