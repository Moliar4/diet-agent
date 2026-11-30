<script setup>
import { computed, nextTick, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { analyzeMeal, logExercise } from '../api/chat'
import { addExerciseLog, addMealLog } from '../utils/dailyLog'
import PortionSelector from '../components/PortionSelector.vue'
import ExerciseCard from '../components/ExerciseCard.vue'
import UnitBadge from '../components/UnitBadge.vue'
import { describeFactor } from '../utils/portionUnits'

let messageId = 0

const messages = ref([
  {
    id: ++messageId,
    role: 'agent',
    text: '你好，我是轻衡饮食助手。上传一张这顿饭的照片，选好份量，我来帮你折算热量；如果超标，也会给你几个运动兑换方案。'
  }
])

const draft = ref('')
const imageFile = ref(null)
const previewUrl = ref('')
const portionVisible = ref(false)
const analyzing = ref(false)
const scrollEl = ref(null)

const canSend = computed(() => Boolean(previewUrl.value || draft.value.trim()))

function scrollToBottom() {
  nextTick(() => {
    if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight
  })
}

function handleFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.warning('请选择图片文件')
    return
  }
  if (file.size > 8 * 1024 * 1024) {
    ElMessage.warning('图片不能超过 8MB')
    return
  }
  imageFile.value = file
  const reader = new FileReader()
  reader.onload = () => {
    previewUrl.value = String(reader.result || '')
  }
  reader.readAsDataURL(file)
}

function clearImage() {
  imageFile.value = null
  previewUrl.value = ''
}

function openPortion() {
  if (!canSend.value || analyzing.value) return
  portionVisible.value = true
}

function portionTagText(factor) {
  return describeFactor(factor || 1).text
}

function resultPortion(message) {
  if (message.result?.portion_text) {
    return {
      text: message.result.portion_text,
      unit: message.result.unit_type || null
    }
  }
  return describeFactor(message.portion || 1, message.result?.recognized_dish || '')
}

async function handleAnalyze(portionFactor) {
  const text = draft.value.trim()
  const image = previewUrl.value
  const file = imageFile.value

  messages.value.push({
    id: ++messageId,
    role: 'user',
    text,
    image,
    portion: portionFactor
  })

  draft.value = ''
  clearImage()
  analyzing.value = true
  scrollToBottom()

  try {
    const formData = new FormData()
    if (file) formData.append('image', file)
    formData.append('text', text)
    formData.append('portion_factor', String(portionFactor))

    const result = await analyzeMeal(formData)
    addMealLog({
      dish_name: result.recognized_dish,
      calories: result.final_calories,
      protein: result.macros?.protein,
      carbs: result.macros?.carbs,
      fat: result.macros?.fat,
      portion_factor: portionFactor
    })
    messages.value.push({
      id: ++messageId,
      role: 'agent',
      result,
      portion: portionFactor,
      selectedExercise: result.exercise_recommendations?.[0]?.id ?? null,
      logging: false,
      logged: false
    })
  } catch (error) {
    ElMessage.error(error.message || '分析失败，请稍后再试')
    messages.value.push({
      id: ++messageId,
      role: 'agent',
      text: '这次没有分析成功，稍后再试一次吧。'
    })
  } finally {
    analyzing.value = false
    scrollToBottom()
  }
}

async function handleLogExercise(message) {
  if (!message.selectedExercise || message.logging) return
  const option = message.result.exercise_recommendations.find(
    (item) => item.id === message.selectedExercise
  )
  if (!option) return

  message.logging = true
  try {
    await logExercise({ exercise_id: option.id, duration: option.duration })
    addExerciseLog({
      exercise_id: option.id,
      name: option.name,
      duration: option.duration,
      calories_burn: option.calories_burn
    })
    message.logged = true
    ElMessage.success('打卡成功，已计入今日复盘')
  } catch (error) {
    ElMessage.error(error.message || '打卡失败，请稍后再试')
  } finally {
    message.logging = false
  }
}
</script>

<template>
  <div class="chat-page">
    <section class="card chat-card">
      <div ref="scrollEl" class="chat-scroll">
        <div
          v-for="message in messages"
          :key="message.id"
          class="msg"
          :class="message.role"
        >
          <div v-if="message.role === 'agent'" class="msg-avatar">AI</div>

          <div class="msg-body">
            <template v-if="message.role === 'user'">
              <div class="user-bubble">
                <img
                  v-if="message.image"
                  :src="message.image"
                  class="msg-image"
                  alt="上传的餐食照片"
                />
                <p v-if="message.text">{{ message.text }}</p>
                <span class="portion-tag">份量 · {{ portionTagText(message.portion) }}</span>
              </div>
            </template>

            <template v-else>
              <div v-if="message.text" class="agent-bubble">{{ message.text }}</div>

              <div v-if="message.result" class="result-card">
                <div class="result-head">
                  <div>
                    <span class="result-label">识别结果</span>
                    <span class="result-dish">{{ message.result.recognized_dish }}</span>
                    <span class="result-portion">
                      <UnitBadge :unit="resultPortion(message).unit" />
                      {{ resultPortion(message).text }}
                    </span>
                  </div>
                  <span class="pill" :class="{ warn: message.result.is_over_budget }">
                    {{ message.result.is_over_budget ? '超出今日额度' : '在预算内' }}
                  </span>
                </div>

                <div class="result-macros">
                  <div class="macro-cell">
                    <span>基准热量</span>
                    <b>{{ message.result.base_calories }} kcal</b>
                  </div>
                  <div class="macro-cell main">
                    <span>折算热量</span>
                    <b>{{ message.result.final_calories }} kcal</b>
                  </div>
                  <div class="macro-cell">
                    <span>蛋白质</span>
                    <b>{{ message.result.macros.protein }} g</b>
                  </div>
                  <div class="macro-cell">
                    <span>碳水</span>
                    <b>{{ message.result.macros.carbs }} g</b>
                  </div>
                  <div class="macro-cell">
                    <span>脂肪</span>
                    <b>{{ message.result.macros.fat }} g</b>
                  </div>
                </div>

                <p class="result-range">
                  考虑到份量与图片误差，按区间估算约
                  <b>{{ Math.round(message.result.final_calories * 0.85) }}–{{ Math.round(message.result.final_calories * 1.15) }} kcal</b>
                </p>

                <p class="result-reply">{{ message.result.agent_reply }}</p>

                <div
                  v-if="message.result.exercise_recommendations.length"
                  class="result-exercise"
                >
                  <div class="ex-head">
                    <strong>等价运动交换</strong>
                    <span>选一项，把额度换回来</span>
                  </div>

                  <ExerciseCard
                    v-model="message.selectedExercise"
                    :options="message.result.exercise_recommendations"
                    :disabled="message.logged"
                  />

                  <div class="ex-actions">
                    <router-link v-if="message.logged" to="/review" class="logged-tip">
                      ✓ 已打卡，去复盘看看
                    </router-link>
                    <el-button
                      v-else
                      type="primary"
                      size="small"
                      :disabled="!message.selectedExercise"
                      :loading="message.logging"
                      @click="handleLogExercise(message)"
                    >
                      确认打卡
                    </el-button>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </div>

        <div v-if="analyzing" class="msg agent">
          <div class="msg-avatar">AI</div>
          <div class="agent-bubble typing">正在识别图片、折算热量…</div>
        </div>
      </div>

      <div class="composer">
        <div v-if="previewUrl" class="preview">
          <img :src="previewUrl" alt="待分析的餐食" />
          <button type="button" class="preview-remove" aria-label="移除图片" @click="clearImage">
            ×
          </button>
        </div>

        <el-input
          v-model="draft"
          type="textarea"
          :rows="2"
          resize="none"
          placeholder="说说这顿饭，比如：这菜好油啊"
        />

        <div class="composer-actions">
          <label class="upload-btn">
            <input type="file" accept="image/*" hidden @change="handleFile" />
            <el-icon><Camera /></el-icon>
            <span>上传图片</span>
          </label>

          <el-button
            type="primary"
            :disabled="!canSend"
            :loading="analyzing"
            @click="openPortion"
          >
            分析这顿饭
          </el-button>
        </div>
      </div>
    </section>

    <PortionSelector v-model="portionVisible" @confirm="handleAnalyze" />
  </div>
</template>

<style scoped>
.chat-page {
  height: calc(100vh - 148px);
  min-height: 540px;
}

.chat-card {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-scroll {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 22px 24px;
}

.msg {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.msg.user {
  justify-content: flex-end;
}

.msg-avatar {
  width: 30px;
  height: 30px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 11px;
  font-weight: 700;
}

.msg-body {
  max-width: min(680px, 84%);
  min-width: 0;
}

.msg.user .msg-body {
  display: flex;
  justify-content: flex-end;
}

.user-bubble {
  padding: 10px 14px;
  border-radius: 16px 16px 4px 16px;
  background: var(--primary);
  color: #fff;
  font-size: 13.5px;
}

.user-bubble p {
  margin: 0;
}

.msg-image {
  display: block;
  max-width: 260px;
  margin-bottom: 8px;
  border-radius: 10px;
}

.portion-tag {
  display: inline-block;
  margin-top: 7px;
  padding: 1px 8px;
  border-radius: 99px;
  background: rgba(255, 255, 255, .18);
  font-size: 11px;
}

.agent-bubble {
  padding: 10px 14px;
  border: 1px solid var(--line);
  border-radius: 4px 16px 16px 16px;
  background: #f4f9f6;
  font-size: 13.5px;
  line-height: 1.7;
}

.typing {
  color: var(--muted);
}

.result-card {
  margin-top: 8px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--surface);
  box-shadow: 0 8px 24px rgba(16, 64, 47, .05);
}

.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.result-label {
  display: block;
  font-size: 10.5px;
  letter-spacing: .1em;
  color: var(--muted);
}

.result-dish {
  display: block;
  margin-top: 2px;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -.01em;
}

.result-portion {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
  padding: 1px 8px;
  border-radius: 99px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 10.5px;
  font-weight: 600;
}

.result-macros {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
  margin: 12px 0;
  padding: 10px 12px;
  border-radius: 10px;
  background: #f7fbf9;
}

.macro-cell span {
  display: block;
  font-size: 10.5px;
  color: var(--muted);
}

.macro-cell b {
  display: block;
  margin-top: 2px;
  font-size: 13.5px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.macro-cell.main b {
  font-size: 16px;
  color: var(--primary-ink);
}

.result-range {
  margin: 0 0 10px;
  font-size: 11.5px;
  color: var(--muted);
}

.result-range b {
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.result-reply {
  margin: 0;
  padding: 9px 12px;
  border-radius: 10px;
  background: var(--primary-soft);
  font-size: 12.5px;
  line-height: 1.75;
  color: #3c584c;
}

.result-exercise {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--line);
}

.ex-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.ex-head strong {
  font-size: 13px;
  font-weight: 650;
}

.ex-head span {
  font-size: 11.5px;
  color: var(--muted);
}

.ex-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 10px;
}

.logged-tip {
  font-size: 11.5px;
  font-weight: 550;
  color: var(--primary-ink);
  text-decoration: none;
}

.composer {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 20px 16px;
  border-top: 1px solid var(--line);
  background: var(--surface);
}

.preview {
  position: relative;
  width: fit-content;
}

.preview img {
  display: block;
  max-height: 118px;
  border-radius: 10px;
}

.preview-remove {
  position: absolute;
  top: -7px;
  right: -7px;
  width: 20px;
  height: 20px;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 50%;
  background: rgba(17, 45, 34, .72);
  color: #fff;
  font-size: 13px;
  line-height: 1;
  cursor: pointer;
}

.composer :deep(.el-textarea__inner) {
  border-radius: 12px;
  font-family: inherit;
}

.composer-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--muted);
  cursor: pointer;
  transition: color .18s ease;
}

.upload-btn:hover {
  color: var(--primary);
}

@media (max-width: 900px) {
  .chat-page {
    height: calc(100vh - 172px);
    min-height: 520px;
  }

  .chat-scroll {
    padding: 16px;
  }

  .composer {
    padding: 10px 14px 14px;
  }
}

@media (max-width: 640px) {
  .msg-body {
    max-width: 88%;
  }

  .chat-page {
    height: calc(100vh - 196px);
    min-height: 480px;
  }

  .result-macros {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .result-macros .macro-cell.main {
    grid-column: span 2;
  }

  .ex-head {
    flex-direction: column;
    gap: 2px;
  }
}
</style>
