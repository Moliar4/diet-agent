<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { savePreferences } from '../api/user'

const STORAGE_KEY = 'diet_preferences'
const saving = ref(false)

const form = reactive({
  cuisines: ['川菜', '粤菜'],
  flavors: ['微辣', '清淡'],
  allergies: ['花生', '海鲜'],
  knee_injury: false
})

const cuisineOptions = [
  '川菜', '粤菜', '湘菜', '鲁菜', '苏菜', '浙菜',
  '闽菜', '徽菜', '东北菜', '西北菜', '家常菜'
]

const flavorOptions = ['不辣', '微辣', '中辣', '重辣', '清淡', '酸甜', '咸鲜', '酱香']

const allergyOptions = ['花生', '海鲜', '牛奶', '鸡蛋', '麸质', '坚果', '大豆']

onMounted(() => {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (!saved) return
  try {
    Object.assign(form, JSON.parse(saved))
  } catch {
    /* 忽略损坏的本地数据 */
  }
})

async function save() {
  if (saving.value) return
  saving.value = true
  try {
    await savePreferences({ ...form })
    localStorage.setItem(STORAGE_KEY, JSON.stringify(form))
    ElMessage.success('口味偏好已保存')
  } catch (error) {
    ElMessage.error(error.message || '保存失败，请稍后再试')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="page-stack">
    <div class="prefs-grid">
      <section class="card pref-section">
        <div class="card-head">
          <h3 class="card-title">偏好菜系</h3>
          <span class="card-sub">可多选</span>
        </div>
        <div class="chips">
          <el-checkbox-group v-model="form.cuisines">
            <el-checkbox-button v-for="item in cuisineOptions" :key="item" :value="item">
              {{ item }}
            </el-checkbox-button>
          </el-checkbox-group>
        </div>
        <p class="section-note">生成计划时会优先安排这些菜系，并用少油做法保留风味。</p>
      </section>

      <section class="card pref-section">
        <div class="card-head">
          <h3 class="card-title">口味偏好</h3>
          <span class="card-sub">可多选</span>
        </div>
        <div class="chips">
          <el-checkbox-group v-model="form.flavors">
            <el-checkbox-button v-for="item in flavorOptions" :key="item" :value="item">
              {{ item }}
            </el-checkbox-button>
          </el-checkbox-group>
        </div>
        <p class="section-note">辣度会结合菜系偏好一起考虑，不会只给水煮菜。</p>
      </section>

      <section class="card pref-section">
        <div class="card-head">
          <h3 class="card-title">过敏与忌口</h3>
          <span class="card-sub">可输入自定义</span>
        </div>
        <el-select
          v-model="form.allergies"
          multiple
          filterable
          allow-create
          default-first-option
          class="full"
          placeholder="选择或输入过敏原/忌口"
        >
          <el-option v-for="item in allergyOptions" :key="item" :label="item" :value="item" />
        </el-select>
        <p class="section-note">这些食材不会出现在生成的任何一餐中。</p>
      </section>

      <section class="card pref-section">
        <div class="card-head">
          <h3 class="card-title">身体禁忌</h3>
          <span class="card-sub">用于过滤运动方案</span>
        </div>
        <div class="switch-row">
          <div class="switch-copy">
            <strong>膝盖有旧伤或不适</strong>
            <p>开启后，会过滤跑步、开合跳等高冲击运动。</p>
          </div>
          <el-switch v-model="form.knee_injury" />
        </div>
        <p class="section-note">热量超标时，推荐的运动方案会自动避开高冲击动作。</p>
      </section>
    </div>

    <div class="card actions-card">
      <span class="actions-hint">保存后，下一次生成计划会立即生效。</span>
      <el-button type="primary" :loading="saving" @click="save">保存偏好</el-button>
    </div>
  </div>
</template>

<style scoped>
.prefs-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.pref-section {
  padding-bottom: 16px;
}

.chips {
  padding: 16px 22px 2px;
}

.chips :deep(.el-checkbox-group) {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
}

.chips :deep(.el-checkbox-button) {
  margin: 0 8px 8px 0;
}

.chips :deep(.el-checkbox-button__inner) {
  border: 1px solid var(--line);
  border-radius: 99px !important;
  padding: 7px 15px;
  font-size: 12.5px;
  color: var(--muted);
  box-shadow: none !important;
  background: transparent;
}

.chips :deep(.el-checkbox-button:first-child .el-checkbox-button__inner) {
  border-radius: 99px !important;
}

.chips :deep(.el-checkbox-button.is-checked .el-checkbox-button__inner) {
  background: var(--primary-soft);
  border-color: var(--primary);
  color: var(--primary-ink);
  font-weight: 600;
}

.full {
  width: calc(100% - 44px);
  margin: 16px 22px 0;
}

.section-note {
  margin: 0;
  padding: 8px 22px 0;
  font-size: 11.5px;
  line-height: 1.7;
  color: #93a59a;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 18px 22px 2px;
}

.switch-copy strong {
  font-size: 13.5px;
  font-weight: 600;
}

.switch-copy p {
  margin-top: 3px;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--muted);
}

.actions-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 22px;
}

.actions-hint {
  font-size: 12px;
  color: var(--muted);
}

@media (max-width: 980px) {
  .prefs-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .chips {
    padding: 14px 16px 2px;
  }

  .full {
    width: calc(100% - 32px);
    margin: 14px 16px 0;
  }

  .section-note {
    padding: 8px 16px 0;
  }

  .switch-row {
    padding: 16px 16px 2px;
  }

  .actions-card {
    flex-direction: column;
    align-items: stretch;
    padding: 14px 16px;
  }
}
</style>
