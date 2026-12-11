import type { AverageSalaryByDepartment } from '../../types/analytics'
import { formatCurrency, formatMoneyCompact } from '../../lib/format'
import { RankedBarChart } from './RankedBarChart'

export function AverageSalaryChart({
  data,
}: {
  data: AverageSalaryByDepartment[]
}) {
  return (
    <RankedBarChart
      valueName="Average salary"
      formatValue={formatCurrency}
      formatTick={formatMoneyCompact}
      data={data.map((row) => ({
        label: row.department_name,
        value: row.average_salary,
      }))}
    />
  )
}
