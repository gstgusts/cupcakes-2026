// Types of the JSON API responses (see http://localhost:5000/api/docs)

export interface Ref {
  id: string
  name: string
}

export interface PredictionModel {
  id: string
  name: string
  cupcake: Ref
  store: Ref
  average_demand: number
  demand_std_dev: number
  production_cost: number
  selling_price: number
  salvage_value: number
  critical_ratio: number
}

export interface Prediction {
  id: string
  date: string
  recommended_quantity: number
  prediction_model: Ref
  cupcake: Ref
  store: Ref
  created_at: string
}

export interface NewPrediction {
  prediction_model_id: string
  date: string
}

/** One point of the demand curve: x = cupcakes per day, y = probability density. */
export interface CurvePoint {
  x: number
  y: number
}

/** Chart data of GET /api/predictions/<id>/distribution */
export interface Distribution {
  prediction: Prediction
  average_demand: number
  demand_std_dev: number
  recommended_quantity: number
  critical_ratio: number
  points: CurvePoint[]
}

export interface HistoryDay {
  date: string
  recommended: number
  baked: number
  /** null until the day's sales are recorded */
  sold: number | null
}

/** Chart data of GET /api/prediction-models/<id>/history */
export interface History {
  prediction_model: Ref
  cupcake: Ref
  store: Ref
  days: HistoryDay[]
}

/** Validation errors of the API: a message per field (400 and 409 responses). */
export type FieldErrors = Partial<Record<'prediction_model_id' | 'date' | 'request', string>>
