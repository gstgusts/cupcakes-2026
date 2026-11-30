import type { Prediction } from './types.ts'

interface Props {
  predictions: Prediction[]
  onSelect: (prediction: Prediction) => void
}

export default function PredictionList({ predictions, onSelect }: Props) {
  return (
    <section className="card overflow-x-auto">
      <h2 className="px-6 pt-6 text-2xl font-extrabold">Predictions</h2>
      <p className="px-6 text-muted">Click a prediction to see its charts.</p>
      <table className="mt-4 w-full text-left">
        <thead className="border-b border-line text-sm text-muted">
          <tr>
            <th className="px-6 py-3 font-bold">Date</th>
            <th className="px-6 py-3 font-bold">Cupcake</th>
            <th className="px-6 py-3 font-bold">Store</th>
            <th className="px-6 py-3 font-bold">Prediction model</th>
            <th className="px-6 py-3 text-right font-bold">Bake</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {predictions.map((prediction) => (
            <tr key={prediction.id} className="cursor-pointer hover:bg-slate-50" onClick={() => onSelect(prediction)}>
              <td className="px-6 py-4 tabular-nums">{prediction.date}</td>
              <td className="px-6 py-4 font-bold">{prediction.cupcake.name}</td>
              <td className="px-6 py-4">{prediction.store.name}</td>
              <td className="px-6 py-4 text-muted">{prediction.prediction_model.name}</td>
              <td className="px-6 py-4 text-right text-lg font-extrabold tabular-nums">
                {prediction.recommended_quantity}
              </td>
            </tr>
          ))}
          {predictions.length === 0 && (
            <tr>
              <td colSpan={5} className="px-6 py-10 text-center text-muted">No predictions yet.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  )
}
