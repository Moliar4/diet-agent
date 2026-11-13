<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { saveHealthReport, uploadHealthReport } from '../api/user'

const STORAGE_KEY = 'diet_health_report'
const MAX_FILE_SIZE = 10 * 1024 * 1024

const formRef = ref(null)
const saving = ref(false)
const fileInput = ref(null)
const cameraInput = ref(null)
const selectedFile = ref(null)
const previewUrl = ref('')
const uploading = ref(false)
const recognized = ref(null)
const dragActive = ref(false)

const fileTypeText = computed(() => {
  if (!selectedFile.value) return ''
  return isPdf(selectedFile.value) ? 'PDF' : '图片'
})

const form = reactive({
  blood_glucose: 5.8,
  systolic_bp: 130,
  diastolic_bp: 85,
  uric_acid: 420,
  cholesterol: 5.2,
  goals: '减脂'
})

const goals = ['减脂', '增肌', '控糖', '保持健康']

function isPdf(file) {
  return file.type === 'application/pdf' || /\.pdf$/i.test(file.name)
}

function formatSize(bytes) {
  return bytes >= 1024 * 1024
    ? `${(bytes / 1024 / 1024).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`
}

function isAccepted(file) {
  return (
    file.type === 'application/pdf' ||
    file.type.startsWith('image/') ||
    /\.(pdf|jpe?g|png|webp|heic|heif)$/i.test(file.name)
  )
}

const rules = {
  blood_glucose: [{ required: true, message: '请填写血糖', trigger: 'blur' }],
  systolic_bp: [{ required: true, message: '请填写收缩压', trigger: 'blur' }],
  diastolic_bp: [{ required: true, message: '请填写舒张压', trigger: 'blur' }],
  uric_acid: [{ required: true, message: '请填写尿酸', trigger: 'blur' }],
  cholesterol: [{ required: true, message: '请填写胆固醇', trigger: 'blur' }],
  goals: [{ required: true, message: '请选择健康目标', trigger: 'change' }]
}

onMounted(() => {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (!saved) return
  try {
    Object.assign(form, JSON.parse(saved))
  } catch {
    /* 忽略损坏的本地数据 */
  }
})

function clearFile() {
  selectedFile.value = null
  previewUrl.value = ''
  recognized.value = null
}

function pickFile(file) {
  if (!file) return
  if (!isAccepted(file)) {
    ElMessage.warning('仅支持图片或 PDF 报告')
    return
  }
  if (file.size > MAX_FILE_SIZE) {
    ElMessage.warning('报告文件不能超过 10MB')
    return
  }

  clearFile()
  selectedFile.value = file

  if (file.type.startsWith('image/')) {
    const reader = new FileReader()
    reader.onload = () => {
      previewUrl.value = String(reader.result || '')
    }
    reader.readAsDataURL(file)
  }

  recognize()
}

function handleFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  pickFile(file)
}

function handleDrop(event) {
  dragActive.value = false
  pickFile(event.dataTransfer.files?.[0])
}

async function recognize() {
  const file = selectedFile.value
  if (!file || uploading.value) return

  uploading.value = true
  recognized.value = null
  try {
    const result = await uploadHealthReport(file)
    if (selectedFile.value !== file) return

    const extracted = result?.extracted || {}
    Object.entries(extracted).forEach(([key, value]) => {
      if (key === 'goals') {
        if (goals.includes(value)) form.goals = value
        return
      }
      if (key in form && typeof value === 'number') form[key] = value
    })

    recognized.value = result
    ElMessage.success(result?.summary || '报告识别完成，请核对指标')
  } catch (error) {
    if (selectedFile.value === file) {
      ElMessage.error(error.message || '报告识别失败，请重试或手动填写')
    }
  } finally {
    uploading.value = false
  }
}

async function save() {
  if (!formRef.value || saving.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    await saveHealthReport({ ...form })
    localStorage.setItem(STORAGE_KEY, JSON.stringify(form))
    ElMessage.success('体征指标已保存')
  } catch (error) {
    ElMessage.error(error.message || '保存失败，请稍后再试')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="health-grid">
    <section class="card form-card">
      <div class="card-head">
        <h3 class="card-title">体检指标</h3>
        <span class="card-sub">用于生成个性化计划</span>
      </div>

      <div class="upload-block">
        <div class="upload-head">
          <div>
            <h4>上传体检报告</h4>
            <p>拍张照片或上传 PDF，自动识别指标并回填</p>
          </div>
          <span v-if="recognized" class="recognized-chip">
            已识别 {{ recognized.recognized_fields?.length || 0 }} 项
          </span>
        </div>

        <input
          ref="fileInput"
          type="file"
          accept="image/*,application/pdf,.pdf"
          hidden
          @change="handleFile"
        />
        <input
          ref="cameraInput"
          type="file"
          accept="image/*"
          capture="environment"
          hidden
          @change="handleFile"
        />

        <div
          v-if="!selectedFile"
          class="drop-zone"
          :class="{ dragging: dragActive }"
          @click="fileInput?.click()"
          @dragover.prevent="dragActive = true"
          @dragleave.prevent="dragActive = false"
          @drop.prevent="handleDrop"
        >
          <span class="drop-icon"><el-icon><UploadFilled /></el-icon></span>
          <strong>拖入报告，或点击选择文件</strong>
          <small>支持 JPG / PNG / PDF，单个文件不超过 10MB</small>
          <div class="upload-actions" @click.stop>
            <el-button type="primary" plain size="small" @click="fileInput?.click()">
              选择文件
            </el-button>
            <el-button size="small" @click="cameraInput?.click()">
              <el-icon><Camera /></el-icon>
              拍照上传
            </el-button>
          </div>
        </div>

        <div v-else class="file-card">
          <div class="file-thumb">
            <img v-if="previewUrl" :src="previewUrl" alt="体检报告预览" />
            <el-icon v-else><Document /></el-icon>
          </div>
          <div class="file-info">
            <strong>{{ selectedFile.name }}</strong>
            <small>{{ fileTypeText }} · {{ formatSize(selectedFile.size) }}</small>
            <span v-if="uploading" class="file-status">
              <el-icon class="is-loading"><Loading /></el-icon>
              正在识别报告…
            </span>
            <span v-else-if="recognized" class="file-status success">
              已识别 {{ recognized.recognized_fields?.length || 0 }} 项指标，请核对下方数值
            </span>
            <span v-else class="file-status">识别失败，可点「重新识别」再试一次</span>
          </div>
          <div class="file-actions">
            <el-button v-if="!uploading" text size="small" @click="recognize">重新识别</el-button>
            <el-button text size="small" @click="clearFile">移除</el-button>
          </div>
        </div>

        <p class="upload-tip">
          <el-icon><Lock /></el-icon>
          报告仅用于提取指标，识别后请核对再保存。
        </p>
      </div>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        class="health-form"
      >
        <div class="field-grid">
          <el-form-item label="血糖" prop="blood_glucose">
            <el-input-number
              v-model="form.blood_glucose"
              class="full"
              :min="1"
              :max="30"
              :step="0.1"
              :precision="1"
              controls-position="right"
            />
            <span class="field-hint">mmol/L · 参考 3.9–6.1</span>
          </el-form-item>

          <el-form-item label="尿酸" prop="uric_acid">
            <el-input-number
              v-model="form.uric_acid"
              class="full"
              :min="50"
              :max="1000"
              :step="10"
              controls-position="right"
            />
            <span class="field-hint">μmol/L · 参考 208–428</span>
          </el-form-item>

          <el-form-item label="收缩压" prop="systolic_bp">
            <el-input-number
              v-model="form.systolic_bp"
              class="full"
              :min="60"
              :max="250"
              controls-position="right"
            />
            <span class="field-hint">mmHg · 参考 90–139</span>
          </el-form-item>

          <el-form-item label="舒张压" prop="diastolic_bp">
            <el-input-number
              v-model="form.diastolic_bp"
              class="full"
              :min="30"
              :max="150"
              controls-position="right"
            />
            <span class="field-hint">mmHg · 参考 60–89</span>
          </el-form-item>

          <el-form-item label="总胆固醇" prop="cholesterol">
            <el-input-number
              v-model="form.cholesterol"
              class="full"
              :min="0.5"
              :max="20"
              :step="0.1"
              :precision="1"
              controls-position="right"
            />
            <span class="field-hint">mmol/L · 参考 &lt; 5.2</span>
          </el-form-item>

          <el-form-item label="健康目标" prop="goals">
            <el-select v-model="form.goals" class="full">
              <el-option v-for="goal in goals" :key="goal" :label="goal" :value="goal" />
            </el-select>
            <span class="field-hint">会影响每日热量目标与营养配比</span>
          </el-form-item>
        </div>

        <div class="form-actions">
          <el-button type="primary" :loading="saving" @click="save">保存指标</el-button>
        </div>
      </el-form>
    </section>

    <aside class="side-stack">
      <div class="card ref-card">
        <div class="card-head">
          <h3 class="card-title">指标参考</h3>
        </div>
        <ul class="ref-list">
          <li><span>血糖</span><b>3.9 – 6.1 mmol/L</b></li>
          <li><span>收缩压</span><b>90 – 139 mmHg</b></li>
          <li><span>舒张压</span><b>60 – 89 mmHg</b></li>
          <li><span>尿酸</span><b>208 – 428 μmol/L</b></li>
          <li><span>总胆固醇</span><b>&lt; 5.2 mmol/L</b></li>
        </ul>
        <p class="ref-note">以上为常见参考范围，具体请以医生诊断为准。</p>
      </div>

      <div class="card privacy-card">
        <el-icon><Lock /></el-icon>
        <div>
          <strong>数据只用于生成计划</strong>
          <p>指标仅保存在你的账户中，不会公开展示。</p>
        </div>
      </div>
    </aside>
  </div>
</template>

<style scoped>
.health-grid {
  display: grid;
  grid-template-columns: 1.7fr 1fr;
  gap: 16px;
  align-items: start;
}

.health-form {
  padding: 18px 22px 22px;
}

.upload-block {
  margin: 0 22px;
  padding: 16px 0 16px;
  border-bottom: 1px solid var(--line);
}

.upload-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.upload-head h4 {
  font-size: 13.5px;
  font-weight: 650;
}

.upload-head p {
  margin-top: 3px;
  font-size: 11.5px;
  color: var(--muted);
}

.recognized-chip {
  flex: none;
  padding: 2px 9px;
  border-radius: 99px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 10.5px;
  font-weight: 600;
}

.drop-zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  margin-top: 12px;
  padding: 18px 16px 16px;
  border: 1.5px dashed #cfe2d8;
  border-radius: 14px;
  background: linear-gradient(180deg, #f9fcfa, #f3faf6);
  text-align: center;
  cursor: pointer;
  transition: border-color .18s ease, background .18s ease;
}

.drop-zone:hover,
.drop-zone.dragging {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.drop-icon {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  margin-bottom: 2px;
  border-radius: 50%;
  background: var(--surface);
  color: var(--primary-ink);
  font-size: 19px;
  box-shadow: 0 4px 12px rgba(16, 64, 47, .08);
}

.drop-zone strong {
  font-size: 12.5px;
  font-weight: 600;
}

.drop-zone small {
  font-size: 11px;
  color: var(--muted);
}

.upload-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
}

.file-card {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #f8fcf9;
}

.file-thumb {
  width: 46px;
  height: 46px;
  flex: none;
  display: grid;
  place-items: center;
  overflow: hidden;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary-ink);
  font-size: 20px;
}

.file-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.file-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.file-info strong {
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-info small {
  margin-top: 2px;
  font-size: 11px;
  color: var(--muted);
}

.file-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 3px;
  font-size: 11px;
  color: var(--warn);
}

.file-status.success {
  color: var(--primary-ink);
}

.file-actions {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.upload-tip {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 10px;
  font-size: 10.5px;
  color: #93a59a;
}

.field-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 18px;
}

.full {
  width: 100%;
}

.health-form :deep(.el-input-number .el-input__inner) {
  text-align: left;
  padding-left: 12px;
}

.field-hint {
  display: block;
  margin-top: 4px;
  font-size: 11px;
  line-height: 1.5;
  color: var(--muted);
}

.form-actions {
  margin-top: 4px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
}

.side-stack {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ref-list {
  margin: 10px 0 0;
  padding: 0 22px;
  list-style: none;
}

.ref-list li {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 9px 0;
  border-bottom: 1px dashed var(--line);
  font-size: 12.5px;
}

.ref-list li:last-child {
  border-bottom: 0;
}

.ref-list span {
  color: var(--muted);
}

.ref-list b {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.ref-note {
  margin: 4px 0 0;
  padding: 0 22px 18px;
  font-size: 11px;
  line-height: 1.7;
  color: #93a59a;
}

.privacy-card {
  display: flex;
  gap: 12px;
  padding: 18px 20px;
  background: var(--primary-soft);
  border-color: transparent;
  box-shadow: none;
}

.privacy-card .el-icon {
  margin-top: 2px;
  color: var(--primary-ink);
  font-size: 18px;
}

.privacy-card strong {
  font-size: 13px;
  font-weight: 650;
  color: var(--primary-ink);
}

.privacy-card p {
  margin-top: 3px;
  font-size: 11.5px;
  line-height: 1.7;
  color: #4d6b5f;
}

@media (max-width: 980px) {
  .health-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .field-grid {
    grid-template-columns: 1fr;
  }

  .health-form {
    padding: 18px 16px 18px;
  }

  .upload-block {
    margin: 0 16px;
  }
}
</style>
