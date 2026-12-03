<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { login } from '../api/auth'
import { isMockMode, setMockMode } from '../api/request'
import { useUserStore } from '../stores/user'
import logo from '../assets/logo.png'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const formRef = ref(null)
const loading = ref(false)
const form = reactive({
  username: 'demo',
  password: 'demo123'
})
const demoMode = ref(isMockMode())

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function submit() {
  if (!formRef.value || loading.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    setMockMode(demoMode.value)
    const data = await login(form)
    user.setAuth({
      token: data.token,
      user_id: data.user_id,
      username: data.username || form.username
    })
    ElMessage.success('欢迎回来')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    router.push(redirect)
  } catch (error) {
    ElMessage.error(error.message || '登录失败，请稍后再试')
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
          <h1>懂你的体检报告，<br />更懂你的中国胃。</h1>
          <p>
            结合体征指标、忌口与菜系偏好，生成能落地的周食谱；
            拍一张照片，就能算出这顿饭的热量。
          </p>
        </div>

        <ul class="brand-points">
          <li><el-icon><Dish /></el-icon><span>川湘粤菜也能有少油方案</span></li>
          <li><el-icon><Camera /></el-icon><span>拍照 + 份量系数，模糊计算热量</span></li>
          <li><el-icon><Refresh /></el-icon><span>超标时推荐等价运动交换</span></li>
        </ul>

        <div class="brand-foot">轻衡 · 数据融合课程项目</div>
      </section>

      <section class="auth-form">
        <h2>欢迎回来</h2>
        <p class="form-sub">登录后继续你的健康计划</p>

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
              placeholder="请输入用户名"
              :prefix-icon="User"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              size="large"
              show-password
              placeholder="请输入密码"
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
            登录
          </el-button>
        </el-form>

        <p class="switch-line">还没有账号？<router-link to="/register">立即注册</router-link></p>
        <div class="demo-hint">
          <div class="demo-hint-title">公共试用账号</div>
          <div class="demo-hint-account">demo / demo123</div>
          <div class="demo-hint-desc">已预置体检 + 偏好 + 一周食谱，直接登录即可体验完整功能</div>
          <div class="demo-switch">
            <span>演示模式（Mock 数据）</span>
            <el-switch v-model="demoMode" />
          </div>
          <div class="demo-hint-desc">
            关闭后走本地真实后端；注册的新账号始终使用真实数据。
          </div>
        </div>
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
  padding: 52px 52px 42px;
  display: flex;
  flex-direction: column;
}

.auth-form h2 {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -.02em;
}

.form-sub {
  margin: 5px 0 28px;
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

.demo-hint {
  margin-top: 22px;
  padding: 14px 18px;
  border: 1px dashed #0f9d6e;
  border-radius: 12px;
  background: linear-gradient(135deg, rgba(15, 157, 110, .06), rgba(15, 157, 110, .02));
  text-align: center;
}

.demo-hint-title {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: .08em;
  color: #0a7d57;
}

.demo-hint-account {
  margin-top: 4px;
  font-size: 16px;
  font-weight: 700;
  color: #0a4a35;
  font-family: "SF Mono", "Consolas", monospace;
  letter-spacing: .03em;
}

.demo-hint-desc {
  margin-top: 4px;
  font-size: 11px;
  color: #5f7369;
}

.demo-switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed rgba(15, 157, 110, .3);
  font-size: 11.5px;
  color: #0a4a35;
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
