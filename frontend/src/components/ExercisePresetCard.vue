<script setup>
import { computed, ref } from 'vue'
import { getExerciseVideo, bilibiliSrc, MOOC_COURSE_URL } from '../constants/exerciseVideos'

const props = defineProps({
  preset: { type: Object, required: true },
  selection: { type: Object, default: null },
  disabled: { type: Boolean, default: false }
})

const emit = defineEmits(['toggle', 'update:amount'])

const video = getExerciseVideo(props.preset.name)
const videoVisible = ref(false)
const videoSrc = computed(() =>
  video?.type === 'bilibili' ? bilibiliSrc(video) : video?.src || ''
)

const isSelected = computed(() => Boolean(props.selection?.selected))
const isSaved = computed(() => Boolean(props.selection?.saved))
const amount = computed(() => props.selection?.amount ?? props.preset.base_amount)

const burn = computed(() =>
  Math.max(1, Math.round(amount.value * Number(props.preset.kcal_per_unit || 0)))
)

const baseBurn = computed(() =>
  Math.max(
    1,
    Math.round(Number(props.preset.base_amount || 0) * Number(props.preset.kcal_per_unit || 0))
  )
)

function toggle() {
  if (props.disabled || isSaved.value) return
  emit('toggle')
}

function updateAmount(value) {
  if (props.disabled || isSaved.value) return
  emit('update:amount', value)
}
</script>

<template>
  <div
    class="ex-preset"
    :class="{ selected: isSelected, saved: isSaved, disabled }"
    role="button"
    tabindex="0"
    @click="toggle"
    @keydown.enter.prevent="toggle"
    @keydown.space.prevent="toggle"
  >
    <div class="ex-top">
      <span class="ex-name">{{ preset.name }}</span>
      <span class="ex-top-right">
        <button
          v-if="video"
          class="ex-video-btn"
          type="button"
          title="查看教学视频"
          @click.stop="videoVisible = true"
        >
          ▶ 教学
        </button>
        <span v-if="isSaved" class="ex-flag saved">已记录</span>
        <span v-else-if="isSelected" class="ex-flag">✓</span>
      </span>
    </div>

    <span v-if="preset.note" class="ex-note">{{ preset.note }}</span>

    <div v-if="isSelected" class="ex-body" @click.stop>
      <el-slider
        :model-value="amount"
        :min="preset.min_amount"
        :max="preset.max_amount"
        :step="preset.step"
        :disabled="disabled || isSaved"
        :show-tooltip="false"
        @update:model-value="updateAmount"
      />
      <span class="ex-burn">
        {{ amount }}{{ preset.unit }} · 约 <b>{{ burn }}</b> kcal
      </span>
    </div>
    <span v-else class="ex-burn muted">
      默认 {{ preset.base_amount }}{{ preset.unit }} · 约 {{ baseBurn }} kcal
    </span>

    <el-dialog
      v-model="videoVisible"
      :title="`${preset.name} · ${video?.title || '教学视频'}`"
      width="680px"
      destroy-on-close
      align-center
      class="ex-video-dialog"
    >
      <div class="ex-video-wrap">
        <video
          v-if="video?.type === 'file'"
          :src="videoSrc"
          controls
          autoplay
          muted
          loop
          playsinline
          class="ex-video-player"
        ></video>
        <iframe
          v-else
          :src="videoSrc"
          scrolling="no"
          frameborder="no"
          allowfullscreen="true"
          class="ex-video-player"
        ></iframe>
      </div>
      <template #footer>
        <div class="ex-video-foot">
          <span class="ex-video-ref">
            训练方法参考：
            <a :href="video?.moocUrl || MOOC_COURSE_URL" target="_blank" rel="noopener">
              浙江大学 MOOC《体能》{{ video?.moocLabel ? '· ' + video.moocLabel : '' }}
            </a>
          </span>
          <el-button type="primary" size="small" @click="videoVisible = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.ex-preset {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding: 12px 13px 13px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #fbfdfc;
  cursor: pointer;
  transition: border-color .16s ease, background .16s ease;
}

.ex-preset:hover:not(.disabled):not(.saved) {
  border-color: #b7dfce;
}

.ex-preset:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.ex-preset.selected {
  border-color: var(--primary);
  background: #f4fbf8;
  box-shadow: 0 0 0 1px var(--primary) inset;
}

.ex-preset.disabled {
  cursor: default;
  opacity: .72;
}

.ex-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.ex-top-right {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.ex-video-btn {
  padding: 2px 8px;
  border: 1px solid var(--line);
  border-radius: 99px;
  background: #fff;
  color: var(--primary-ink);
  font-size: 10.5px;
  line-height: 1.4;
  cursor: pointer;
  transition: border-color .16s ease, color .16s ease;
}

.ex-video-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.ex-video-wrap {
  aspect-ratio: 16 / 9;
  border-radius: 10px;
  overflow: hidden;
  background: #000;
}

.ex-video-player {
  width: 100%;
  height: 100%;
  display: block;
  border: 0;
}

.ex-video-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.ex-video-ref {
  font-size: 12px;
  color: var(--muted);
}

.ex-video-ref a {
  color: var(--primary);
  text-decoration: none;
}

.ex-video-ref a:hover {
  text-decoration: underline;
}

.ex-name {
  font-size: 13.5px;
  font-weight: 650;
}

.ex-flag {
  display: grid;
  place-items: center;
  min-width: 17px;
  height: 17px;
  padding: 0 5px;
  border-radius: 99px;
  background: var(--primary);
  color: #fff;
  font-size: 10px;
  line-height: 1;
  white-space: nowrap;
}

.ex-flag.saved {
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-weight: 600;
}

.ex-note {
  font-size: 10.5px;
  color: var(--muted);
}

.ex-body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
}

.ex-body :deep(.el-slider) {
  padding: 0 6px;
}

.ex-burn {
  margin-top: 2px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--primary-ink);
  font-variant-numeric: tabular-nums;
}

.ex-burn.muted {
  margin-top: 7px;
  font-weight: 500;
  color: var(--muted);
}

.ex-burn b {
  font-size: 13px;
  font-weight: 700;
}
</style>
