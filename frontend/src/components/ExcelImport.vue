<template>
  <div class="excel-import">
    <button class="btn btn-secondary" @click="showModal = true">Excel导入</button>
    <a :href="templateUrl" download="玩具导入模板.xlsx" class="btn btn-outline">下载模板</a>

    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal">
        <div class="modal-header">
          <h3>Excel批量导入</h3>
          <button class="close-btn" @click="showModal = false">&times;</button>
        </div>
        <div class="modal-body">
          <div class="upload-area" @click="triggerUpload" @drop.prevent="handleDrop" @dragover.prevent>
            <input ref="fileInput" type="file" accept=".xlsx" @change="handleFileChange" hidden />
            <div v-if="!selectedFile" class="upload-placeholder">
              <span class="upload-icon">+</span>
              <p>点击或拖拽Excel文件到这里</p>
              <p class="upload-hint">仅支持 .xlsx 格式</p>
            </div>
            <div v-else class="file-info">
              <span class="file-name">{{ selectedFile.name }}</span>
              <button class="remove-file" @click.stop="selectedFile = null">&times;</button>
            </div>
          </div>
          <div v-if="importing" class="importing">导入中，请稍候...</div>
          <div v-if="result" class="result" :class="{ error: result.error_count > 0 }">
            <p>{{ result.message }}</p>
            <ul v-if="result.errors && result.errors.length">
              <li v-for="(err, i) in result.errors" :key="i">{{ err }}</li>
            </ul>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-cancel" @click="showModal = false">取消</button>
          <button class="btn btn-primary" @click="handleImport" :disabled="!selectedFile || importing">
            {{ importing ? '导入中...' : '开始导入' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { importToys } from '../api/toy'

const emit = defineEmits(['imported'])

const showModal = ref(false)
const selectedFile = ref(null)
const importing = ref(false)
const result = ref(null)
const fileInput = ref(null)
const templateUrl = '/api/template/download'

function triggerUpload() {
  fileInput.value.click()
}

function handleFileChange(e) {
  selectedFile.value = e.target.files[0]
  result.value = null
}

function handleDrop(e) {
  const file = e.dataTransfer.files[0]
  if (file && file.name.endsWith('.xlsx')) {
    selectedFile.value = file
    result.value = null
  }
}

async function handleImport() {
  if (!selectedFile.value) return
  importing.value = true
  result.value = null
  try {
    const { data } = await importToys(selectedFile.value)
    result.value = data
    if (data.error_count === 0) {
      emit('imported')
    }
  } catch (e) {
    result.value = { message: '导入失败: ' + (e.response?.data?.error || e.message), error_count: 1, errors: [] }
  } finally {
    importing.value = false
  }
}
</script>

<style scoped>
.excel-import { display: flex; gap: 10px; align-items: center; }
.btn {
  padding: 10px 18px;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  text-decoration: none;
}
.btn-primary { background: #4a90d9; color: #fff; }
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { background: #27ae60; color: #fff; }
.btn-secondary:hover { opacity: 0.85; }
.btn-outline { background: #fff; color: #4a90d9; border: 1px solid #4a90d9; }
.btn-outline:hover { background: #f0f7ff; }
.btn-cancel { background: #f0f0f0; color: #666; }

.modal-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0,0,0,0.4);
  z-index: 300;
  display: flex;
  align-items: center;
  justify-content: center;
}
.modal {
  background: #fff;
  border-radius: 12px;
  width: 480px;
  box-shadow: 0 10px 40px rgba(0,0,0,0.15);
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 24px;
  border-bottom: 1px solid #eee;
}
.modal-header h3 { font-size: 17px; }
.close-btn { background: none; border: none; font-size: 22px; cursor: pointer; color: #999; }
.modal-body { padding: 24px; }
.upload-area {
  border: 2px dashed #ddd;
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.2s;
}
.upload-area:hover { border-color: #4a90d9; }
.upload-icon { font-size: 36px; color: #ccc; }
.upload-placeholder p { color: #999; margin-top: 8px; }
.upload-hint { font-size: 12px; }
.file-info {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}
.file-name { font-size: 14px; color: #333; }
.remove-file { background: none; border: none; font-size: 20px; cursor: pointer; color: #999; }
.importing { text-align: center; color: #4a90d9; margin-top: 16px; }
.result { margin-top: 16px; padding: 12px; background: #f0fff0; border-radius: 6px; }
.result.error { background: #fff0f0; }
.result ul { margin-top: 8px; padding-left: 18px; font-size: 13px; color: #e74c3c; }
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  padding: 16px 24px;
  border-top: 1px solid #eee;
}
</style>
