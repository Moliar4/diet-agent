<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Message, User } from '@element-plus/icons-vue'
import { register } from '../api/auth'

// 注册时选择所在城市：后端用它调用天气 API，运动建议按用户城市给出
const CITY_OPTIONS = [
  '北京', '上海', '广州', '深圳', '杭州', '成都', '重庆', '武汉', '西安',
  '南京', '苏州', '天津', '长沙', '郑州', '青岛', '济南', '沈阳', '大连',
  '哈尔滨', '长春', '石家庄', '太原', '合肥', '南昌', '福州', '厦门',
  '昆明', '贵阳', '南宁', '海口', '兰州', '西宁', '银川', '乌鲁木齐',
  '呼和浩特', '拉萨', '宁波', '温州', '无锡', '佛山', '东莞', '珠海'
]

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: '',
  city: ''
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
  ]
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
      city: form.city || null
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
        <div class="brand-top"><span class="dot"></span> diet-agent</div>

        <div class="brand-copy">
          <h1>先认识你，<br />再安排每一顿饭。</h1>
          <p>
            注册后填写体检指标与口味偏好，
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
        <p class="form-sub">一分钟填写，开始你的健康饮食计划</p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent="submit"
        >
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

          <el-form-item label="所在城市" prop="city">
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
              @keyup.enter="submit"
            />
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            class="submit-btn"
            :loading="loading"
            @click="submit"
          >
            注册
          </el-button>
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

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #ffd98a;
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
  margin: 5px 0 24px;
  font-size: 13px;
  color: var(--muted);
}

.submit-btn {
  width: 100%;
  margin-top: 6px;
  border-radius: 11px;
  font-weight: 600;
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
}
</style>
