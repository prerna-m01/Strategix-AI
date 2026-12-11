// Categorical palette led by the Corvane brand teal, validated with the
// data-viz palette checker (lightness, chroma, colour-blind separation).
// Assigned in this fixed order and never cycled by rank.
export const SERIES_COLORS = [
  '#009a8a', // 1 brand teal
  '#eb6834', // 2 orange
  '#2a78d6', // 3 blue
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
