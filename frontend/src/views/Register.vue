<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Message, User } from '@element-plus/icons-vue'
import { register } from '../api/auth'
import { CITY_OPTIONS } from '../constants/cities'
import logo from '../assets/logo.png'

// 注册分两步：先建账号，再填体征（性别/年龄/身高/体重/目标体重/城市/健康目标）。
// 体征数据注册时入库，登录后 BMI、热量目标、天气建议、食谱推荐立即有数据可用。
const HEALTH_GOAL_OPTIONS = ['减脂', '增肌', '控糖', '控压', '控尿酸', '均衡饮食']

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
  target_weight_kg: [{ required: true, message: '请输入目标体重', trigger: 'blur' }]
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
    await register({
      username: form.username,
      email: form.email,
      password: form.password,
      gender: form.gender || null,
      age: form.age || null,
      height_cm: form.height_cm || null,
      weight_kg: form.weight_kg || null,
      target_weight_kg: form.target_weight_kg || null,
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
        <div class="brand-top"><img class="brand-logo" :src="logo" alt="" /> diet-agent</div>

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

        <div class="brand-foot">diet-agent · 数据融合课程项目</div>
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

            <div v-if="bmi" class="preview-box">
              <div class="preview-main">{{ bmiLabel }}</div>
              <div v-if="goalGapText" class="preview-sub">{{ goalGapText }}</div>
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
