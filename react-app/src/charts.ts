import { Chart, registerables, type ChartConfiguration } from 'chart.js'
import type { CurvePoint, Distribution, History } from './types.ts'

// Chart.js configurations {type, data, options} for the data from the JSON API.
// The same two functions are in app/static/js/charts.js (Flask) and in the other app's src/charts.ts.

// Registers all chart types, scales and plugins (the CDN version in Flask does this by itself)
Chart.register(...registerables)

const COLORS = {
  brand: '#0a7cf0',
  brandSoft: 'rgba(10, 124, 240, 0.25)',
  baked: '#b6d8fb',
  accent: '#f2557f',
}

/** Bell curve of daily demand N(d, σ); the area up to Q is filled (its size is the critical ratio). */
export function distributionChart(data: Distribution): ChartConfiguration<'line', CurvePoint[]> {
  const q = data.recommended_quantity
  const top = Math.max(...data.points.map((p) => p.y))
  return {
    type: 'line',
    data: {
      datasets: [
        {
          label: `P(demand ≤ Q) = CR = ${data.critical_ratio.toFixed(2)}`,
          data: data.points.filter((p) => p.x <= q),
          fill: 'origin',
          backgroundColor: COLORS.brandSoft,
          borderWidth: 0,
          pointRadius: 0,
        },
        {
          label: 'Daily demand N(d, σ)',
          data: data.points,
          borderColor: COLORS.brand,
          borderWidth: 2,
          pointRadius: 0,
        },
        {
          label: `Bake Q = ${q}`,
          data: [{ x: q, y: 0 }, { x: q, y: top }],
          borderColor: COLORS.accent,
          borderDash: [6, 4],
          borderWidth: 2,
          pointRadius: 0,
        },
      ],
    },
    options: {
      scales: {
        x: { type: 'linear', title: { display: true, text: `Cupcakes per day (d = ${data.average_demand}, Q = ${q})` } },
        y: { display: false, beginAtZero: true },
      },
      plugins: { tooltip: { enabled: false } },
    },
  }
}

/** Per day: recommended (line), baked and sold (bars). Days without recorded sales have no "sold" bar. */
export function historyChart(data: History): ChartConfiguration<'bar' | 'line', (number | null)[], string> {
  return {
    type: 'bar',
    data: {
      labels: data.days.map((day) => day.date),
      datasets: [
        {
          type: 'line',
          label: 'Recommended',
          data: data.days.map((day) => day.recommended),
          borderColor: COLORS.accent,
          backgroundColor: COLORS.accent,
          pointRadius: 2,
        },
        { label: 'Baked', data: data.days.map((day) => day.baked), backgroundColor: COLORS.baked },
        { label: 'Sold', data: data.days.map((day) => day.sold), backgroundColor: COLORS.brand },
      ],
    },
    options: {
      scales: { y: { beginAtZero: true, title: { display: true, text: 'Cupcakes' } } },
    },
  }
}
