export const GLOSSARY = {
  budget: {
    term: 'Budget',
    meaning: 'The money spent on a campaign or project.',
  },
  revenue: {
    term: 'Revenue',
    meaning: 'The money a campaign brought in.',
  },
  netReturn: {
    term: 'Net return',
    meaning:
      'Revenue minus budget: what is left after paying for the campaign. A negative number means it cost more than it earned.',
  },
  roi: {
    term: 'ROI (return on investment)',
    meaning:
      'Net return as a percentage of the budget. 0% means it broke even, 50% means it earned its cost back plus half again, and a negative value means it lost money.',
  },
  returnPerSpent: {
    term: 'Return per $1 spent',
    meaning:
      'Revenue divided by budget for finished campaigns. $1.47 means every $1 spent brought back $1.47. Above $1 is profit, below $1 is a loss.',
  },
  kpi: {
    term: 'KPI (key performance indicator)',
    meaning: 'A number the business tracks every year to see how a department is doing.',
  },
  headcount: {
    term: 'Headcount',
    meaning: 'The number of people working in a team.',
  },
  operatingMargin: {
    term: 'Operating margin',
    meaning:
      'Out of every $100 a department earns, how many dollars are left after its running costs. Higher is better.',
  },
  clientRetention: {
    term: 'Client retention rate',
    meaning: 'The share of clients who stayed for another year. Higher is better.',
  },
  statuses: {
    term: 'Statuses',
    meaning:
      'Not started: planned but not begun. Running: under way now. Paused or On hold: stopped for the moment. Finished: done, so its results are final.',
  },
} as const

export type GlossaryKey = keyof typeof GLOSSARY
