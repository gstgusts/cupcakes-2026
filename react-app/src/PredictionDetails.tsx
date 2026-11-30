import { useEffect, useState } from 'react'
// Line: a typed line chart; Chart: any type, here the mixed bar + line history
import { Chart, Line } from 'react-chartjs-2'
import { api } from './api.ts'
import { distributionChart, historyChart } from './charts.ts'
import type { Distribution, History, Prediction } from './types.ts'

interface Props {
  prediction: Prediction
  onBack: () => void
}

export default function PredictionDetails({ prediction, onBack }: Props) {
  const [distribution, setDistribution] = useState<Distribution | null>(null)
  const [history, setHistory] = useState<History | null>(null)
  const [error, setError] = useState('')

  // Loads the chart data from the API when another prediction is opened
  useEffect(() => {
    api.distribution(prediction.id).then(setDistribution).catch(() => setError('Loading the charts failed.'))
    api.history(prediction.prediction_model.id).then(setHistory).catch(() => setError('Loading the charts failed.'))
  }, [prediction])

  return (
    <div className="space-y-8">
      <button className="font-semibold text-brand hover:text-brand-dark" onClick={onBack}>
        ← All predictions
      </button>

      <section className="card p-8 text-center">
        <p className="font-semibold text-muted">
          {prediction.cupcake.name} at {prediction.store.name} on {prediction.date}
        </p>
        <p className="mt-4 text-lg">Bake</p>
        <p className="text-7xl font-extrabold text-brand tabular-nums">{prediction.recommended_quantity}</p>
        <p className="mt-1 text-lg">cupcakes</p>
      </section>

      {error && <p className="alert-error">{error}</p>}

      <section className="card p-8">
        <h2 className="text-2xl font-extrabold">Demand distribution</h2>
        <p className="mt-1 text-muted">
          Daily demand N(d, σ). The filled area up to Q is the probability that demand is at most Q: the critical ratio.
        </p>
        <div className="mt-6">
          {distribution && distribution.points.length > 0 && <Line {...distributionChart(distribution)} />}
          {distribution && distribution.points.length === 0 && (
            <p className="text-muted">No variability (σ = 0): demand is always d.</p>
          )}
        </div>
      </section>

      <section className="card p-8">
        <h2 className="text-2xl font-extrabold">Recommended, baked and sold</h2>
        <p className="mt-1 text-muted">{prediction.cupcake.name} at {prediction.store.name}, last 28 days.</p>
        <div className="mt-6">
          {history && history.days.length > 0 && <Chart {...historyChart(history)} />}
          {history && history.days.length === 0 && <p className="text-muted">No plans in the last 28 days.</p>}
        </div>
      </section>
    </div>
  )
}
