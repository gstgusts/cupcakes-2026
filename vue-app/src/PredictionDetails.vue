<script setup lang="ts">
import { computed, ref, watch } from 'vue'
// Line: a typed line chart; Chart: any type, here the mixed bar + line history
import { Chart, Line } from 'vue-chartjs'
import { api } from './api.ts'
import { distributionChart, historyChart } from './charts.ts'
import type { Distribution, History, Prediction } from './types.ts'

const props = defineProps<{ prediction: Prediction }>()
const emit = defineEmits<{ back: [] }>()

const distribution = ref<Distribution | null>(null)
const history = ref<History | null>(null)
const error = ref('')

// Loads the chart data from the API, now and when another prediction is opened
watch(
  () => props.prediction,
  (prediction) => {
    api.distribution(prediction.id)
      .then((data) => (distribution.value = data))
      .catch(() => (error.value = 'Loading the charts failed.'))
    api.history(prediction.prediction_model.id)
      .then((data) => (history.value = data))
      .catch(() => (error.value = 'Loading the charts failed.'))
  },
  { immediate: true },
)

const distributionConfig = computed(() => (distribution.value ? distributionChart(distribution.value) : null))
const historyConfig = computed(() => (history.value ? historyChart(history.value) : null))
</script>

<template>
  <div class="space-y-8">
    <button class="font-semibold text-brand hover:text-brand-dark" @click="emit('back')">← All predictions</button>

    <section class="card p-8 text-center">
      <p class="font-semibold text-muted">{{ prediction.cupcake.name }} at {{ prediction.store.name }} on {{ prediction.date }}</p>
      <p class="mt-4 text-lg">Bake</p>
      <p class="text-7xl font-extrabold text-brand tabular-nums">{{ prediction.recommended_quantity }}</p>
      <p class="mt-1 text-lg">cupcakes</p>
    </section>

    <p v-if="error" class="alert-error">{{ error }}</p>

    <section class="card p-8">
      <h2 class="text-2xl font-extrabold">Demand distribution</h2>
      <p class="mt-1 text-muted">
        Daily demand N(d, σ). The filled area up to Q is the probability that demand is at most Q: the critical ratio.
      </p>
      <div class="mt-6">
        <Line
          v-if="distribution && distribution.points.length > 0 && distributionConfig"
          :data="distributionConfig.data"
          :options="distributionConfig.options"
        />
        <p v-else-if="distribution" class="text-muted">No variability (σ = 0): demand is always d.</p>
      </div>
    </section>

    <section class="card p-8">
      <h2 class="text-2xl font-extrabold">Recommended, baked and sold</h2>
      <p class="mt-1 text-muted">{{ prediction.cupcake.name }} at {{ prediction.store.name }}, last 28 days.</p>
      <div class="mt-6">
        <Chart
          v-if="history && history.days.length > 0 && historyConfig"
          :type="historyConfig.type"
          :data="historyConfig.data"
          :options="historyConfig.options"
        />
        <p v-else-if="history" class="text-muted">No plans in the last 28 days.</p>
      </div>
    </section>
  </div>
</template>
