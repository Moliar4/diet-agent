<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { agentAnalyze, agentChat } from '../api/reference'
import { analyzeMeal, logExercise } from '../api/chat'
import { addExerciseLog, addMealLog } from '../utils/dailyLog'
import PortionSelector from '../components/PortionSelector.vue'
import ExerciseCard from '../components/ExerciseCard.vue'
import UnitBadge from '../components/UnitBadge.vue'
import { describeFactor } from '../utils/portionUnits'
import { useUserStore } from '../stores/user'
import logo from '../assets/logo.png'

const user = useUserStore()
const userId = computed(() => user.userId || 1)

let messageId = 0
const messages = ref([
  {
    id: ++messageId,
    role: 'assistant',
    text: '你好，我是你的 AI 营养师。可以直接问体检指标怎么吃，也可以上传这顿饭的照片、选好份量，我来折算热量和运动。',
    sources: []
  }
])
const input = ref('')
const imageFile = ref(null)
const previewUrl = ref('')
const portionVisible = ref(false)
const sending = ref(false)
const analyzingMeal = ref(false)
const chatBox = ref(null)

const canSend = computed(() => Boolean(previewUrl.value || input.value.trim()))
const busy = computed(() => sending.value || analyzingMeal.value)

const analysisLoading = ref(false)
const analysis = ref('')
const issues = ref([])
const report = ref(null)

const quickPrompts = [
  '血压偏高早餐吃什么',
  '尿酸高能不能吃虾',
  '帮我搭一份减脂午餐'
]

const metrics = computed(() => {
  const data = report.value || {}
  return [
    { label: '空腹血糖', value: data.fasting_glucose, unit: 'mmol/L' },
    {
      label: '血压',
      value:
        data.systolic_bp && data.diastolic_bp
          ? `${data.systolic_bp}/${data.diastolic_bp}`
          : null,
      unit: 'mmHg'
    },
    { label: '尿酸', value: data.uric_acid, unit: 'μmol/L' },
    { label: '总胆固醇', value: data.total_cholesterol, unit: 'mmol/L' }
  ]
})

function scrollToBottom() {
  nextTick(() => {
    if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
  })
}

async function runAnalysis() {
  if (analysisLoading.value) return
  analysisLoading.value = true
  try {
    const result = await agentAnalyze(userId.value)
    analysis.value = result.analysis || ''
    issues.value = result.issues || []
    report.value = result.report || null
  } catch (error) {
    ElMessage.error(error.message || '体检解读失败')
  } finally {
    analysisLoading.value = false
  }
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

function handleSubmit() {
  if (!canSend.value || busy.value) return
  if (previewUrl.value) {
    portionVisible.value = true
    return
  }
  send()
}

async function send(text) {
  const content = String(text ?? input.value).trim()
  if (!content || busy.value) return

  messages.value.push({
    id: ++messageId,
    role: 'user',
    text: content,
    sources: []
  })
  input.value = ''
  sending.value = true
  scrollToBottom()

  try {
    const result = await agentChat(userId.value, content)
    messages.value.push({
      id: ++messageId,
      role: 'assistant',
      text: result.reply || result.answer || '暂时没有生成回答，请换个问法试试。',
      sources: result.sources || []
    })
  } catch (error) {
    messages.value.push({
      id: ++messageId,
      role: 'assistant',
      text: '这次没有连上营养师服务，请稍后再试一次。',
      sources: []
    })
    ElMessage.error(error.message || '发送失败')
  } finally {
    sending.value = false
    scrollToBottom()
  }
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
  if (analyzingMeal.value) return

  const text = input.value.trim()
  const image = previewUrl.value
  const file = imageFile.value

  messages.value.push({
    id: ++messageId,
    role: 'user',
    text,
    image,
    portion: portionFactor
  })

  input.value = ''
  clearImage()
  analyzingMeal.value = true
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
      role: 'assistant',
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
      role: 'assistant',
      text: '这次没有分析成功，稍后再试一次吧。',
      sources: []
    })
  } finally {
    analyzingMeal.value = false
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

onMounted(() => {
  runAnalysis()
  scrollToBottom()
})
</script>

<template>
  <div class="consult-grid">
    <section class="card chat-card">
      <div class="chat-head">
        <div class="agent-id">
          <span class="agent-avatar"><img :src="logo" alt="AI 营养师" /></span>
          <span class="agent-name">
            <strong>AI 营养师</strong>
            <small><i></i> 文字问答 + 餐食图片分析</small>
          </span>
        </div>
        <span class="pill">RAG 知识库</span>
      </div>

      <div ref="chatBox" class="chat-body">
        <div
          v-for="message in messages"
          :key="message.id"
          class="message"
          :class="message.role"
        >
          <span v-if="message.role === 'assistant'" class="msg-avatar">
            <img :src="logo" alt="" />
          </span>

          <div class="bubble-wrap">
            <template v-if="message.role === 'user'">
              <div class="bubble user-bubble">
                <img
                  v-if="message.image"
                  :src="message.image"
                  class="msg-image"
                  alt="上传的餐食照片"
                />
                <p v-if="message.text" class="user-text">{{ message.text }}</p>
                <span v-if="message.portion" class="portion-tag">
                  份量 · {{ portionTagText(message.portion) }}
                </span>
              </div>
            </template>

            <template v-else>
              <div v-if="message.text" class="bubble">{{ message.text }}</div>

              <div v-if="message.result" class="meal-result">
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
                  v-if="message.result.exercise_recommendations?.length"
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

              <div v-if="message.sources?.length" class="msg-sources">
                <span v-for="source in message.sources" :key="source" class="source-chip">
                  {{ source }}
                </span>
              </div>
            </template>
          </div>
        </div>

        <div v-if="sending" class="message assistant">
          <span class="msg-avatar"><img :src="logo" alt="" /></span>
          <div class="bubble typing"><i></i><i></i><i></i></div>
        </div>

        <div v-if="analyzingMeal" class="message assistant">
          <span class="msg-avatar"><img :src="logo" alt="" /></span>
          <div class="bubble typing-text">正在识别图片、折算热量…</div>
        </div>
      </div>

      <div class="quick-row">
        <button
          v-for="prompt in quickPrompts"
          :key="prompt"
          type="button"
          class="quick-chip"
          :disabled="busy"
          @click="send(prompt)"
        >
          {{ prompt }}
        </button>
      </div>

      <div class="composer">
        <div v-if="previewUrl" class="preview">
          <img :src="previewUrl" alt="待分析的餐食" />
          <button type="button" class="preview-remove" aria-label="移除图片" @click="clearImage">
            ×
          </button>
        </div>

        <div class="composer-main">
          <el-input
            v-model="input"
            type="textarea"
            :rows="2"
            resize="none"
            maxlength="500"
            placeholder="问饮食问题，或上传餐食照片后补充菜名…"
            @keydown.enter.exact.prevent="handleSubmit"
          />
          <el-button
            type="primary"
            class="send-btn"
            :loading="busy"
            :disabled="!canSend"
            @click="handleSubmit"
          >
            {{ previewUrl ? '分析这顿饭' : '发送' }}
          </el-button>
        </div>

        <div class="composer-actions">
          <label class="upload-btn">
            <input type="file" accept="image/*" hidden @change="handleFile" />
            <el-icon><Camera /></el-icon>
            <span>{{ previewUrl ? '换一张' : '上传餐食照片' }}</span>
          </label>
          <span class="composer-hint">可补充“有点油”“少盐”等描述</span>
        </div>
      </div>
    </section>

    <aside class="side-stack">
      <section v-loading="analysisLoading" class="card analysis-card">
        <div class="analysis-head">
          <div>
            <h3 class="card-title">体检解读</h3>
            <p class="analysis-sub">来自最近一次体检报告</p>
          </div>
          <el-button text size="small" :loading="analysisLoading" @click="runAnalysis">
            重新解读
          </el-button>
        </div>

        <div class="metric-grid">
          <div v-for="metric in metrics" :key="metric.label" class="metric">
            <span>{{ metric.label }}</span>
            <strong>
              {{ metric.value ?? '—' }}
              <small>{{ metric.unit }}</small>
            </strong>
          </div>
        </div>

        <div v-if="issues.length" class="issue-row">
          <span v-for="issue in issues" :key="issue" class="pill warn">{{ issue }}</span>
        </div>

        <div class="analysis-text">
          {{ analysis || (analysisLoading ? '正在读取体检指标…' : '还没有体检解读结果。') }}
        </div>

        <p class="disclaimer">以上为饮食辅助建议，具体诊疗请遵医嘱。</p>
      </section>

      <section class="card tips-card">
        <h3 class="card-title">可以这样问</h3>
        <ul>
          <li>“今天的体检指标，饮食上最该先改什么？”</li>
          <li>“上传午餐照片，按 1.0 份算算热量。”</li>
          <li>“今晚聚餐吃火锅，第二天怎么调整？”</li>
        </ul>
      </section>
    </aside>
  </div>

  <PortionSelector v-model="portionVisible" @confirm="handleAnalyze" />
</template>

<style scoped>
.consult-grid {
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  align-items: start;
  gap: 16px;
}

.chat-card {
  display: flex;
  flex-direction: column;
  min-height: 680px;
  overflow: hidden;
}

.chat-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 20px;
  border-bottom: 1px solid var(--line);
}

.agent-id {
  display: flex;
  align-items: center;
  gap: 10px;
}

.agent-avatar {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  overflow: hidden;
  border-radius: 12px 12px 12px 4px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 17px;
}

.agent-avatar img,
.msg-avatar img {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
}

.agent-name {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}

.agent-name strong {
  font-size: 14px;
  font-weight: 680;
}

.agent-name small {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: var(--muted);
}

.agent-name small i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--primary);
}

.chat-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
  max-height: 500px;
  padding: 20px;
  overflow-y: auto;
  background:
    radial-gradient(420px 180px at 100% 0%, rgba(15, 157, 110, .05), transparent 70%),
    #fbfdfc;
}

.message {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  max-width: 88%;
}

.message.user {
  align-self: flex-end;
  flex-direction: row-reverse;
}

.msg-avatar {
  display: grid;
  place-items: center;
  flex: none;
  width: 26px;
  height: 26px;
  margin-top: 2px;
  overflow: hidden;
  border-radius: 9px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 10px;
  font-weight: 700;
}

.bubble-wrap {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.bubble {
  padding: 11px 14px;
  border: 1px solid var(--line);
  border-radius: 4px 14px 14px 14px;
  background: #fff;
  font-size: 12.8px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.message.user .bubble {
  border-color: transparent;
  border-radius: 14px 4px 14px 14px;
  background: var(--primary);
  color: #fff;
}

.user-text {
  margin: 0;
}

.msg-image {
  display: block;
  max-width: 240px;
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

.typing {
  display: inline-flex;
  gap: 4px;
  padding: 14px 15px;
}

.typing i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #9db8ab;
  animation: blink 1.1s infinite ease-in-out;
}

.typing i:nth-child(2) { animation-delay: .15s; }
.typing i:nth-child(3) { animation-delay: .3s; }

@keyframes blink {
  0%, 80%, 100% { opacity: .25; transform: translateY(0); }
  40% { opacity: 1; transform: translateY(-2px); }
}

.typing-text {
  padding: 11px 14px;
  border: 1px solid var(--line);
  border-radius: 4px 14px 14px 14px;
  background: #fff;
  color: var(--muted);
  font-size: 12.5px;
}

.msg-sources {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding-left: 2px;
}

.source-chip {
  padding: 0 7px;
  border-radius: 99px;
  background: var(--bg);
  color: var(--muted);
  font-size: 10px;
  line-height: 18px;
}

.quick-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 10px 20px 0;
}

.quick-chip {
  padding: 4px 10px;
  border: 1px solid var(--line);
  border-radius: 99px;
  background: #fff;
  color: var(--primary-ink);
  font-family: inherit;
  font-size: 11.5px;
  cursor: pointer;
  transition: background .16s ease, border-color .16s ease;
}

.quick-chip:hover:not(:disabled) {
  background: var(--primary-soft);
  border-color: transparent;
}

.quick-chip:disabled {
  opacity: .55;
  cursor: default;
}

.composer {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 20px 18px;
  border-top: 1px solid var(--line);
}

.composer-main {
  display: flex;
  align-items: flex-end;
  gap: 8px;
}

.composer :deep(.el-textarea__inner) {
  font-family: inherit;
  font-size: 12.8px;
  line-height: 1.6;
}

.send-btn {
  flex: none;
  height: 40px;
}

.composer-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.upload-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
  cursor: pointer;
  transition: color .18s ease;
}

.upload-btn:hover {
  color: var(--primary);
}

.composer-hint {
  font-size: 10.5px;
  color: var(--muted);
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
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border: 0;
  border-radius: 50%;
  background: rgba(17, 45, 34, .72);
  color: #fff;
  font-size: 13px;
  line-height: 1;
  cursor: pointer;
}

.meal-result {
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

.side-stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.analysis-card {
  padding: 18px 20px 20px;
}

.analysis-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.analysis-sub {
  margin-top: 2px;
  font-size: 11.5px;
  color: var(--muted);
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1px;
  margin-top: 15px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--line);
}

.metric {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 13px;
  background: #fbfdfc;
}

.metric span {
  font-size: 10.5px;
  color: var(--muted);
}

.metric strong {
  font-size: 17px;
  font-weight: 680;
  letter-spacing: -.01em;
  font-variant-numeric: tabular-nums;
}

.metric small {
  margin-left: 2px;
  font-size: 9.5px;
  font-weight: 500;
  color: var(--muted);
}

.issue-row {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 13px;
}

.analysis-text {
  max-height: 380px;
  margin-top: 14px;
  padding-top: 14px;
  padding-right: 4px;
  overflow-y: auto;
  border-top: 1px dashed var(--line);
  font-size: 12.3px;
  line-height: 1.8;
  color: #3d5047;
  white-space: pre-wrap;
}

.disclaimer {
  margin-top: 12px;
  font-size: 10.5px;
  color: var(--muted);
}

.tips-card {
  padding: 18px 20px;
}

.tips-card ul {
  margin: 10px 0 0;
  padding-left: 17px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.9;
}

@media (max-width: 1100px) {
  .consult-grid {
    grid-template-columns: 1fr;
  }

  .chat-card {
    min-height: 560px;
  }
}

@media (max-width: 640px) {
  .chat-card {
    min-height: 480px;
  }

  .chat-body {
    max-height: 520px;
    padding: 16px 14px;
  }

  .chat-head,
  .composer {
    padding-left: 14px;
    padding-right: 14px;
  }

  .quick-row {
    padding-left: 14px;
    padding-right: 14px;
  }

  .message {
    max-width: 94%;
  }

  .composer-hint {
    display: none;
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

@media (prefers-reduced-motion: reduce) {
  .typing i {
    animation: none;
  }
}
</style>
