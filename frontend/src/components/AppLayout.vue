<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const user = useUserStore()

const navItems = [
  { path: '/dashboard', label: '今日概览', icon: 'Odometer' },
  { path: '/meal-plans', label: '智能食谱', icon: 'Calendar' },
  { path: '/consult', label: 'AI 营养师', icon: 'MagicStick' },
  { path: '/review', label: '每日复盘', icon: 'DataLine' },
  { path: '/health', label: '体征库', icon: 'FirstAidKit' },
  { path: '/preferences', label: '口味偏好', icon: 'Dish' }
]

const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
const todayText = computed(() => {
  const d = new Date()
  return `${d.getMonth() + 1}月${d.getDate()}日 ${weekdays[d.getDay()]}`
})

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning'
    })
    user.logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  } catch {
    /* 用户取消 */
  }
}
</script>

<template>
  <div class="layout">
    <aside class="sidebar">
      <router-link to="/dashboard" class="side-brand">
        <span class="brand-dot"></span>
        <span class="brand-text">
          <span class="brand-name">diet-agent</span>
          <span class="brand-sub">饮食规划助手</span>
        </span>
      </router-link>

      <nav class="nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          active-class="active"
        >
          <el-icon><component :is="item.icon" /></el-icon>
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="side-foot">
        <div class="side-user">
          <el-avatar :size="32" class="side-avatar">{{ user.userName.slice(0, 1) }}</el-avatar>
          <span class="side-user-info">
            <strong>{{ user.userName }}</strong>
            <span>健康计划进行中</span>
          </span>
        </div>
        <el-button class="logout-btn" text size="small" @click="handleLogout">
          <el-icon><SwitchButton /></el-icon>
          <span>退出</span>
        </el-button>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div class="page-titles">
          <h1>{{ route.meta.title }}</h1>
          <p>{{ route.meta.subtitle }}</p>
        </div>
        <div class="top-right">
          <span class="sync-chip"><i></i> 设备已同步</span>
          <span class="today-text">{{ todayText }}</span>
        </div>
      </header>

      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.layout {
  display: grid;
  grid-template-columns: var(--sidebar-w) 1fr;
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: 26px;
  padding: 22px 16px;
  background: var(--surface);
  border-right: 1px solid var(--line);
}

.side-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 8px;
}

.brand-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: var(--primary);
  flex: none;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.brand-name {
  font-size: 17px;
  font-weight: 750;
  letter-spacing: -.02em;
}

.brand-sub {
  font-size: 11px;
  color: var(--muted);
  letter-spacing: .08em;
}

.nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  color: var(--muted);
  font-size: 13.5px;
  font-weight: 550;
  transition: background .18s ease, color .18s ease;
}

.nav-item:hover {
  background: #f3f9f6;
  color: var(--primary-ink);
}

.nav-item.active {
  background: var(--primary-soft);
  color: var(--primary-ink);
}

.nav-item .el-icon {
  font-size: 17px;
}

.side-foot {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.side-user {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 4px;
}

.side-avatar {
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-weight: 650;
}

.side-user-info {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
  min-width: 0;
}

.side-user-info strong {
  font-size: 12.5px;
  font-weight: 650;
}

.side-user-info span {
  font-size: 11px;
  color: var(--muted);
}

.logout-btn {
  justify-content: flex-start;
  color: var(--muted);
}

.main {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  padding: 26px 32px 18px;
}

.page-titles h1 {
  font-size: 24px;
  font-weight: 700;
  letter-spacing: -.02em;
}

.page-titles p {
  margin-top: 3px;
  font-size: 12.5px;
  color: var(--muted);
}

.top-right {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: none;
  padding-bottom: 3px;
}

.sync-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 10px;
  border-radius: 99px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 11.5px;
  font-weight: 550;
}

.sync-chip i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary);
}

.today-text {
  font-size: 12px;
  color: var(--muted);
}

.content {
  flex: 1;
  padding: 0 32px 40px;
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }

  .sidebar {
    position: static;
    height: auto;
    flex-direction: row;
    align-items: center;
    gap: 12px;
    padding: 10px 14px;
    border-right: 0;
    border-bottom: 1px solid var(--line);
    overflow-x: auto;
  }

  .nav {
    flex-direction: row;
    gap: 2px;
  }

  .nav-item {
    padding: 8px 10px;
    white-space: nowrap;
  }

  .brand-text .brand-sub,
  .side-user-info,
  .logout-btn span {
    display: none;
  }

  .side-foot {
    margin-top: 0;
    margin-left: auto;
    flex-direction: row;
    align-items: center;
    border-top: 0;
    padding-top: 0;
  }

  .topbar {
    padding: 20px 16px 14px;
  }

  .content {
    padding: 0 16px 32px;
  }
}

@media (max-width: 640px) {
  .brand-text,
  .nav-label {
    display: none;
  }

  .nav-item {
    padding: 9px 11px;
  }

  .page-titles h1 {
    font-size: 20px;
  }

  .sync-chip {
    display: none;
  }
}
</style>
