import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('../views/Register.vue'),
    meta: { public: true, title: '注册' }
  },
  {
    path: '/',
    component: () => import('../components/AppLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('../views/Dashboard.vue'),
        meta: { title: '今日概览', subtitle: '看看今天吃得怎么样' }
      },
      {
        path: 'plan',
        redirect: '/meal-plans'
      },
      {
        path: 'meal-plans',
        name: 'meal-plans',
        component: () => import('../views/MealPlans.vue'),
        meta: { title: '智能食谱', subtitle: '历史方案都在这里，点开查看 7 天三餐' }
      },
      {
        path: 'meal-plans/:id',
        name: 'meal-plan-detail',
        component: () => import('../views/MealPlanDetail.vue'),
        meta: { title: '食谱详情', subtitle: '每餐 3 个推荐，按当天口味自由换' }
      },
      {
        // 侧栏「食谱详情」入口：自动跳到上次看的 / 最新一份食谱
        path: 'meal-plan-latest',
        name: 'meal-plan-latest',
        component: () => import('../views/MealPlanLatest.vue'),
        meta: { title: '食谱详情', subtitle: '每餐 3 个推荐，按当天口味自由换' }
      },
      {
        path: 'consult',
        name: 'consult',
        component: () => import('../views/Consult.vue'),
        meta: { title: 'AI 营养师', subtitle: '文字、图片都能问；份量你来定，热量我来算' }
      },
      {
        path: 'review',
        name: 'review',
        component: () => import('../views/Review.vue'),
        meta: { title: '每日复盘', subtitle: '吃与动一起看，只给方向，不制造焦虑' }
      },
      {
        path: 'chat',
        redirect: '/consult'
      },
      {
        path: 'health',
        name: 'health',
        component: () => import('../views/HealthReport.vue'),
        meta: { title: '体征库', subtitle: '体检指标越完整，计划越懂你' }
      },
      {
        path: 'preferences',
        name: 'preferences',
        component: () => import('../views/Preferences.vue'),
        meta: { title: '口味与偏好', subtitle: '爱吃辣也能有健康的川菜方案' }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('../views/NotFound.vue'),
    meta: { public: true, title: '页面不存在' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach((to) => {
  const token = localStorage.getItem('diet_token')
  if (!to.meta.public && !token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (token && (to.path === '/login' || to.path === '/register')) {
    return '/dashboard'
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 轻衡` : '轻衡'
})

export default router
