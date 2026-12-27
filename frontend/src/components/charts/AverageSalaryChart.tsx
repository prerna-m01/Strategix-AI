import type { AverageSalaryByDepartment } from '../../types/analytics'
import { formatCurrency, formatMoneyCompact } from '../../lib/format'
import { ByCurrency } from './ByCurrency'
import { RankedBarChart } from './RankedBarChart'

export function AverageSalaryChart({
  data,
}: {
  data: AverageSalaryByDepartment[]
}) {
  return (
    <ByCurrency data={data}>
      {(rows, currency) => (
        <RankedBarChart
          valueName="Average salary"
          formatValue={(value) => formatCurrency(value, currency)}
          formatTick={(value) => formatMoneyCompact(value, currency)}
          data={rows.map((row) => ({
            label: row.department_name,
            value: row.average_salary,
          }))}
        />
      )}
    </ByCurrency>
  )
}
