// Validated categorical palette (light surface), assigned in this fixed
// order and never cycled by rank. See the data-viz reference palette.
export const SERIES_COLORS = [
  '#2a78d6', // 1 blue
  '#eb6834', // 2 orange
  '#1baf7a', // 3 aqua
  '#eda100', // 4 yellow
  '#e87ba4', // 5 magenta
  '#008300', // 6 green
  '#4a3aa7', // 7 violet
  '#e34948', // 8 red
] as const

export const GRID_COLOR = '#e2e8f0'
export const AXIS_TICK = { fontSize: 12, fill: '#64748b' }
export const TOOLTIP_STYLE = {
  borderRadius: 8,
  border: '1px solid #e2e8f0',
  fontSize: 12,
}
