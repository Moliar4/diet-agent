<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Message, User } from '@element-plus/icons-vue'
import { register } from '../api/auth'
import { previewTarget } from '../api/user'
import { setMockMode } from '../api/request'
import { CITY_OPTIONS } from '../constants/cities'
import logo from '../assets/logo.png'

// 注册分两步：先建账号，再填体征（性别/年龄/身高/体重/目标体重/城市/健康目标）。
// 体征数据注册时入库，登录后 BMI、热量目标、天气建议、食谱推荐立即有数据可用。
const HEALTH_GOAL_OPTIONS = ['控糖', '控压', '控脂', '控尿酸', '均衡饮食']
const GOAL_OPTIONS = [
  { value: 'lose', label: '减脂', desc: '目标体重低于当前' },
  { value: 'maintain', label: '维持体重', desc: '不增不减，稳定体重' },
  { value: 'gain_muscle', label: '增肌', desc: '小幅盈余，配合力量训练' },
  { value: 'gain_weight', label: '增重', desc: '偏瘦人群，稳步涨体重' }
]
const TRAINING_OPTIONS = [
  { value: 'low', label: '低强度', desc: '每周 1–2 次，轻/中强度' },
  { value: 'medium', label: '中等强度', desc: '每周 3–4 次，中等强度' },
  { value: 'high', label: '高强度', desc: '每周 5 次以上，力量训练' }
]
const ACTIVITY_OPTIONS = [
  { value: 'sedentary', label: '久坐', desc: '办公室为主，几乎不运动' },
  { value: 'light', label: '轻活动', desc: '每周 1–3 次散步或轻运动' },
  { value: 'moderate', label: '中等活动', desc: '每周 3–5 次运动' },
  { value: 'high', label: '高活动', desc: '体力工作或每周 6–7 次训练' }
]

function isoAfterWeeks(weeks) {
  const d = new Date()
  d.setDate(d.getDate() + weeks * 7)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)
const step = ref(1)

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  gender: '',
  age: null,
  height_cm: null,
  weight_kg: null,
  target_weight_kg: null,
  goal_type: '',
  training_intensity: 'medium',
  activity_level: 'light',
  target_date: isoAfterWeeks(12),
  city: '',
  health_goals: []
})

const validateConfirm = (rule, value, callback) => {
  if (value !== form.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度为 3–20 个字符', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ],
  gender: [{ required: true, message: '请选择性别', trigger: 'change' }],
  age: [{ required: true, message: '请输入年龄', trigger: 'blur' }],
  height_cm: [{ required: true, message: '请输入身高', trigger: 'blur' }],
  weight_kg: [{ required: true, message: '请输入当前体重', trigger: 'blur' }],
  target_weight_kg: [{ required: true, message: '请输入目标体重', trigger: 'blur' }],
  goal_type: [{ required: true, message: '请选择体重目标', trigger: 'change' }],
  activity_level: [{ required: true, message: '请选择活动水平', trigger: 'change' }],
  target_date: [{ validator: (rule, value, callback) => {
    if (form.goal_type !== 'maintain' && !value) callback(new Error('请选择目标日期'))
    else callback()
  }, trigger: 'change' }]
}

// 实时 BMI 预览（身高体重填完即出）
const bmi = computed(() => {
  const h = Number(form.height_cm) / 100
  const w = Number(form.weight_kg)
  if (!h || !w) return null
  return (w / (h * h)).toFixed(1)
})

const bmiLabel = computed(() => {
  if (bmi.value == null) return ''
  const v = Number(bmi.value)
  if (v < 18.5) return `BMI ${bmi.value} · 偏瘦，建议适当增重`
  if (v < 24) return `BMI ${bmi.value} · 正常，继续保持`
  if (v < 28) return `BMI ${bmi.value} · 超重，建议减脂`
  return `BMI ${bmi.value} · 肥胖，建议在医生指导下减重`
})

const goalGapText = computed(() => {
  const cur = Number(form.weight_kg)
  const tgt = Number(form.target_weight_kg)
  if (!cur || !tgt) return ''
  const gap = (cur - tgt).toFixed(1)
  if (Number(gap) === 0) return '目标即当前体重，以维持健康为主'
  return Number(gap) > 0 ? `计划减重 ${gap} kg` : `计划增重 ${Math.abs(gap)} kg`
})

function onGoalChange(value) {
  const w = Number(form.weight_kg)
  if (!w) return
  if (value === 'maintain') {
    form.target_weight_kg = w
    form.target_date = ''
  } else if (value === 'lose') {
    form.target_weight_kg = Math.max(20, Math.round((w - 5) * 10) / 10)
    if (!form.target_date) form.target_date = isoAfterWeeks(12)
  } else if (value === 'gain_muscle') {
    form.target_weight_kg = Math.round((w + 2) * 10) / 10
    if (!form.target_date) form.target_date = isoAfterWeeks(12)
  } else if (value === 'gain_weight') {
    form.target_weight_kg = Math.round((w + 5) * 10) / 10
    if (!form.target_date) form.target_date = isoAfterWeeks(12)
  }
}

const targetPreview = ref(null)
const previewLoading = ref(false)
let previewTimer = null

async function loadPreview() {
  if (!form.goal_type || !form.weight_kg || !form.target_weight_kg || !form.height_cm || !form.age) return
  previewLoading.value = true
  try {
    targetPreview.value = await previewTarget({
      gender: form.gender || null,
      age: form.age,
      height_cm: form.height_cm,
      weight_kg: form.weight_kg,
      target_weight_kg: form.target_weight_kg,
      goal_type: form.goal_type,
      training_intensity: form.training_intensity,
      activity_level: form.activity_level,
      target_date: form.target_date || null
    })
  } catch {
    targetPreview.value = null
  } finally {
    previewLoading.value = false
  }
}

watch(
  () => [form.gender, form.age, form.height_cm, form.weight_kg, form.target_weight_kg, form.goal_type, form.training_intensity, form.activity_level, form.target_date],
  () => {
    clearTimeout(previewTimer)
    previewTimer = setTimeout(loadPreview, 300)
  }
)

onMounted(loadPreview)

async function nextStep() {
  if (!formRef.value || loading.value) return
  const valid = await formRef.value
    .validateField(['username', 'email', 'password', 'confirmPassword'])
    .then(() => true)
    .catch(() => false)
  if (!valid) return
  step.value = 2
}

function prevStep() {
  step.value = 1
}

async function submit() {
  if (!formRef.value || loading.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    // 注册始终写真实后端；避免演示模式把新账号写进 Mock
    setMockMode(false)
    await register({
      username: form.username,
      email: form.email,
      password: form.password,
      gender: form.gender || null,
      age: form.age || null,
      height_cm: form.height_cm || null,
      weight_kg: form.weight_kg || null,
      target_weight_kg: form.target_weight_kg || null,
      goal_type: form.goal_type,
      training_intensity: form.goal_type === 'gain_muscle' ? form.training_intensity : null,
      activity_level: form.activity_level,
      target_date: form.goal_type === 'maintain' ? null : form.target_date,
      city: form.city || null,
      health_goals: form.health_goals.length ? form.health_goals : null
    })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (error) {
    ElMessage.error(error.message || '注册失败，请稍后再试')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-shell">
      <section class="auth-brand">
        <div class="brand-top"><img class="brand-logo" :src="logo" alt="" /> 轻衡</div>

        <div class="brand-copy">
          <h1>先认识你，<br />再安排每一顿饭。</h1>
          <p>
            注册时填好身高体重与健康目标，
            我们会为你生成兼顾健康和口味的个性化周食谱。
          </p>
        </div>

        <ul class="brand-points">
          <li><el-icon><FirstAidKit /></el-icon><span>体检指标驱动，不套通用模板</span></li>
          <li><el-icon><Dish /></el-icon><span>菜系偏好、忌口与过敏都会考虑</span></li>
          <li><el-icon><TrendCharts /></el-icon><span>手动记录当前与目标体重，进度一目了然</span></li>
        </ul>

        <div class="brand-foot">轻衡 · 数据融合课程项目</div>
      </section>

      <section class="auth-form">
        <h2>创建账号</h2>
        <p class="form-sub">
          {{ step === 1 ? '第 1 步 / 共 2 步 · 设置账号' : '第 2 步 / 共 2 步 · 完善体征，登录即有数据' }}
        </p>

        <el-steps :active="step - 1" align-center class="steps" finish-status="success">
          <el-step title="账号信息" />
          <el-step title="体征信息" />
        </el-steps>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent="submit"
        >
          <!-- 第 1 步：账号信息 -->
          <template v-if="step === 1">
            <el-form-item label="用户名" prop="username">
              <el-input
                v-model="form.username"
                size="large"
                placeholder="3–20 个字符"
                :prefix-icon="User"
              />
            </el-form-item>

            <el-form-item label="邮箱" prop="email">
              <el-input
                v-model="form.email"
                size="large"
                placeholder="you@example.com"
                :prefix-icon="Message"
              />
            </el-form-item>

            <el-form-item label="密码" prop="password">
              <el-input
                v-model="form.password"
                type="password"
                size="large"
                show-password
                placeholder="至少 6 位"
                :prefix-icon="Lock"
              />
            </el-form-item>

            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                size="large"
                show-password
                placeholder="再次输入密码"
                :prefix-icon="Lock"
                @keyup.enter="nextStep"
              />
            </el-form-item>

            <el-button
              type="primary"
              size="large"
              class="submit-btn"
              @click="nextStep"
            >
              下一步，完善体征
            </el-button>
          </template>

          <!-- 第 2 步：体征信息 -->
          <template v-else>
            <el-form-item label="你的体重目标" prop="goal_type">
              <el-radio-group v-model="form.goal_type" size="large" @change="onGoalChange">
                <el-radio-button v-for="g in GOAL_OPTIONS" :key="g.value" :value="g.value">
                  {{ g.label }}
                </el-radio-button>
              </el-radio-group>
              <div class="goal-desc">
                {{ GOAL_OPTIONS.find((g) => g.value === form.goal_type)?.desc || '请选择目标，系统会按目标计算热量' }}
              </div>
            </el-form-item>

            <el-form-item label="性别" prop="gender">
              <el-radio-group v-model="form.gender" size="large">
                <el-radio-button value="男">男</el-radio-button>
                <el-radio-button value="女">女</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <div class="field-row">
              <el-form-item label="年龄" prop="age">
                <el-input-number
                  v-model="form.age"
                  :min="10"
                  :max="120"
                  :step="1"
                  :precision="0"
                  controls-position="right"
                  class="num-input"
                />
                <span class="unit">岁</span>
              </el-form-item>

              <el-form-item label="身高" prop="height_cm">
                <el-input-number
                  v-model="form.height_cm"
                  :min="50"
                  :max="250"
                  :step="1"
                  :precision="0"
                  controls-position="right"
                  class="num-input"
                />
                <span class="unit">cm</span>
              </el-form-item>
            </div>

            <div class="field-row">
              <el-form-item label="当前体重" prop="weight_kg">
                <el-input-number
                  v-model="form.weight_kg"
                  :min="20"
                  :max="300"
                  :step="0.1"
                  :precision="1"
                  controls-position="right"
                  class="num-input"
                />
                <span class="unit">kg</span>
              </el-form-item>

              <el-form-item label="目标体重" prop="target_weight_kg">
                <el-input-number
                  v-model="form.target_weight_kg"
                  :min="20"
                  :max="300"
                  :step="0.1"
                  :precision="1"
                  controls-position="right"
                  class="num-input"
                />
                <span class="unit">kg</span>
              </el-form-item>
            </div>

            <el-form-item
              v-if="form.goal_type !== 'gain_muscle'"
              label="日常活动水平（按典型一周选）"
              prop="activity_level"
            >
              <el-select v-model="form.activity_level" size="large" style="width: 100%">
                <el-option
                  v-for="a in ACTIVITY_OPTIONS"
                  :key="a.value"
                  :label="`${a.label} · ${a.desc}`"
                  :value="a.value"
                />
              </el-select>
            </el-form-item>

            <el-form-item v-if="form.goal_type === 'gain_muscle'" label="训练强度" prop="training_intensity">
              <el-select v-model="form.training_intensity" size="large" style="width: 100%">
                <el-option
                  v-for="t in TRAINING_OPTIONS"
                  :key="t.value"
                  :label="`${t.label} · ${t.desc}`"
                  :value="t.value"
                />
              </el-select>
            </el-form-item>

            <el-form-item v-if="form.goal_type !== 'maintain'" label="目标达成日期" prop="target_date">
              <el-date-picker
                v-model="form.target_date"
                type="date"
                size="large"
                value-format="YYYY-MM-DD"
                placeholder="选择目标日期"
                style="width: 100%"
              />
            </el-form-item>

            <div v-if="bmi" class="preview-box">
              <div class="preview-main">{{ bmiLabel }}</div>
              <div v-if="goalGapText" class="preview-sub">{{ goalGapText }}</div>
            </div>

            <div v-if="targetPreview" class="plan-preview">
              <div class="plan-preview-main">
                {{ targetPreview.goal_label }} · 每日推荐热量摄入 {{ targetPreview.daily_calories }} kcal
                <span v-if="previewLoading" class="plan-loading">计算中…</span>
              </div>
              <div v-if="targetPreview.goal_type === 'lose'" class="plan-preview-sub">
                每日推荐热量缺口 {{ targetPreview.deficit }} kcal
                = 每日热量消耗 {{ targetPreview.tdee }} − 推荐热量摄入 {{ targetPreview.daily_calories }}
              </div>
              <div v-else-if="targetPreview.goal_type === 'maintain'" class="plan-preview-sub">
                维持体重：每日摄入 = 每日消耗 {{ targetPreview.tdee }} kcal
              </div>
              <div v-else class="plan-preview-sub">
                每日推荐热量盈余 {{ targetPreview.surplus }} kcal
                = 推荐热量摄入 {{ targetPreview.daily_calories }} − 每日消耗 {{ targetPreview.tdee }}
              </div>
              <div class="plan-preview-sub">
                {{ targetPreview.activity_label }} · 预计每周
                {{ targetPreview.weekly_change_kg >= 0 ? '增' : '减' }}
                {{ Math.abs(targetPreview.weekly_change_kg) }} kg
                <template v-if="targetPreview.goal_type !== 'maintain'">
                  · 约 {{ targetPreview.projected_date }} 达成
                </template>
              </div>
              <div v-if="targetPreview.capped || targetPreview.floor_applied" class="plan-preview-warn">
                目标偏快：已按安全上限调整，
                实际达成日期会晚于你选的日期。
              </div>
              <div v-if="targetPreview.goal_mismatch" class="plan-preview-warn">
                目标体重与目标类型不一致，请检查目标体重。
              </div>
            </div>

            <el-form-item label="健康目标（可多选，用于食谱个性化）">
              <el-select
                v-model="form.health_goals"
                multiple
                size="large"
                placeholder="选择健康目标（可跳过）"
                style="width: 100%"
              >
                <el-option v-for="g in HEALTH_GOAL_OPTIONS" :key="g" :label="g" :value="g" />
              </el-select>
            </el-form-item>

            <el-form-item label="所在城市">
              <el-select
                v-model="form.city"
                size="large"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="选择或输入城市（用于运动天气建议）"
                style="width: 100%"
              >
                <el-option v-for="c in CITY_OPTIONS" :key="c" :label="c" :value="c" />
              </el-select>
            </el-form-item>

            <div class="btn-row">
              <el-button size="large" @click="prevStep">上一步</el-button>
              <el-button
                type="primary"
                size="large"
                class="submit-btn-inline"
                :loading="loading"
                @click="submit"
              >
                注册
              </el-button>
            </div>
          </template>
        </el-form>

        <p class="switch-line">已有账号？<router-link to="/login">返回登录</router-link></p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 32px 20px;
  background:
    radial-gradient(900px 520px at 12% 0%, rgba(15, 157, 110, .14), transparent 62%),
    radial-gradient(800px 500px at 92% 100%, rgba(15, 157, 110, .08), transparent 60%),
    var(--bg);
}

.auth-shell {
  width: min(980px, 100%);
  display: grid;
  grid-template-columns: 1.05fr 1fr;
  border-radius: 26px;
  overflow: hidden;
  background: var(--surface);
  box-shadow: 0 26px 70px rgba(16, 64, 47, .14);
}

.auth-brand {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 34px;
  padding: 46px 46px 38px;
  color: #f3fbf7;
  background: linear-gradient(150deg, #11956b 0%, #0b6b4d 100%);
  overflow: hidden;
}

.auth-brand::before,
.auth-brand::after {
  content: "";
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, .08);
}

.auth-brand::before {
  width: 280px;
  height: 280px;
  right: -120px;
  top: -100px;
}

.auth-brand::after {
  width: 190px;
  height: 190px;
  left: -90px;
  bottom: -80px;
  background: rgba(255, 255, 255, .06);
}

.brand-top {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -.01em;
}

.brand-logo {
  width: 38px;
  height: 38px;
  object-fit: contain;
}

.brand-copy {
  position: relative;
  z-index: 1;
}

.brand-copy h1 {
  font-size: 34px;
  line-height: 1.42;
  font-weight: 700;
  letter-spacing: .01em;
}

.brand-copy p {
  margin-top: 16px;
  max-width: 340px;
  font-size: 13px;
  line-height: 1.9;
  color: rgba(243, 251, 247, .78);
}

.brand-points {
  position: relative;
  z-index: 1;
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.brand-points li {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
  color: rgba(243, 251, 247, .9);
}

.brand-points .el-icon {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: rgba(255, 255, 255, .12);
  display: grid;
  place-items: center;
  flex: none;
}

.brand-foot {
  position: relative;
  z-index: 1;
  margin-top: auto;
  font-size: 10.5px;
  letter-spacing: .12em;
  color: rgba(243, 251, 247, .5);
}

.auth-form {
  padding: 44px 52px 38px;
  display: flex;
  flex-direction: column;
}

.auth-form h2 {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -.02em;
}

.form-sub {
  margin: 5px 0 18px;
  font-size: 13px;
  color: var(--muted);
}

.steps {
  margin-bottom: 22px;
}

.field-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.num-input {
  flex: 1;
}

.unit {
  margin-left: 8px;
  font-size: 12px;
  color: var(--muted);
  flex: none;
}

.preview-box {
  margin: 2px 0 14px;
  padding: 10px 14px;
  border-radius: 10px;
  background: rgba(15, 157, 110, .07);
  border: 1px solid rgba(15, 157, 110, .18);
}

.preview-main {
  font-size: 13px;
  font-weight: 600;
  color: var(--primary-ink, #0b6b4d);
}

.preview-sub {
  margin-top: 3px;
  font-size: 12px;
  color: var(--muted);
}

.plan-preview {
  margin: 2px 0 14px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #f3faf7;
  border: 1px solid rgba(15, 157, 110, .24);
}

.plan-preview-main {
  font-size: 14px;
  font-weight: 700;
  color: #0b6b4d;
}

.plan-loading {
  margin-left: 6px;
  font-size: 11px;
  font-weight: 400;
  color: var(--muted);
}

.plan-preview-sub {
  margin-top: 4px;
  font-size: 12px;
  color: #52655c;
}

.plan-preview-warn {
  margin-top: 6px;
  font-size: 11.5px;
  color: #a0661c;
}

.goal-desc {
  margin-top: 6px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.5;
}

.btn-row {
  display: flex;
  gap: 12px;
}

.btn-row .el-button {
  flex: 1;
  border-radius: 11px;
  font-weight: 600;
}

.submit-btn {
  width: 100%;
  margin-top: 6px;
  border-radius: 11px;
  font-weight: 600;
}

.submit-btn-inline {
  margin-top: 0 !important;
  width: auto !important;
}

.switch-line {
  margin-top: 20px;
  text-align: center;
  font-size: 12.5px;
  color: var(--muted);
}

.switch-line a {
  color: var(--primary);
  font-weight: 600;
}

@media (max-width: 820px) {
  .auth-shell {
    grid-template-columns: 1fr;
  }

  .auth-brand {
    padding: 30px 28px;
    gap: 22px;
  }

  .brand-copy h1 {
    font-size: 25px;
  }

  .brand-points,
  .brand-foot {
    display: none;
  }

  .auth-form {
    padding: 34px 26px 30px;
  }

  .field-row {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
