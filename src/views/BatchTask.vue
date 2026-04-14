<template>
  <div class="batch-task">
    <el-card class="panel">
      <template #header>
        <div class="card-header">
          <el-icon><FolderOpened /></el-icon>
          <span>批量验证码识别</span>
        </div>
      </template>

      <div class="form-row">
        <label>任务名称：</label>
        <el-input v-model="taskName" placeholder="例如：2025-01 登录验证码批量识别" />
      </div>

      <div class="form-row">
        <label>任务描述：</label>
        <el-input v-model="taskDesc" type="textarea" rows="3" placeholder="简要说明验证码来源等" />
      </div>

      <div class="upload-area">
        <label>选择图片（可多选）：</label>
        <el-upload
            ref="uploadRef"
            v-model:file-list="fileList"
            action="#"
            :auto-upload="false"
            :multiple="true"
            accept="image/*"
            list-type="picture-card"
            :on-preview="handlePreview"
            :on-remove="handleRemove"
        >
          <el-icon><Plus /></el-icon>
          <template #file="{ file }">
            <div>
              <img class="el-upload-list__item-thumbnail" :src="file.url" alt="" />
              <span class="el-upload-list__item-actions">
                <span class="el-upload-list__item-preview" @click="handlePreview(file)">
                  <el-icon><ZoomIn /></el-icon>
                </span>
                <span class="el-upload-list__item-delete" @click="handleRemove(file)">
                  <el-icon><Delete /></el-icon>
                </span>
              </span>
            </div>
          </template>
        </el-upload>
      </div>

      <div class="actions">
        <el-button type="primary" @click="handleCreateTask" :loading="creating" :disabled="fileList.length === 0">
          开始批量识别
        </el-button>
        <el-button @click="reset" :disabled="creating">重置</el-button>
      </div>

      <!-- 任务创建后显示进度 -->
      <div v-if="createdTask" class="task-progress">
        <el-card shadow="never">
          <div class="progress-header">
            <span class="task-name">{{ createdTask.taskName }}</span>
            <el-tag :type="taskStatusTag(createdTask.status)">{{ taskStatusText(createdTask.status) }}</el-tag>
          </div>
          <div class="progress-stats">
            <div>已处理：{{ taskProgress.processed }} / {{ taskProgress.total }}</div>
            <el-progress :percentage="taskProgress.percentage" :status="taskProgress.status" />
          </div>
          <div class="progress-detail">
            <span>成功：{{ taskProgress.success }}</span>
            <span>失败：{{ taskProgress.fail }}</span>
          </div>
          <div v-if="createdTask.status === 2" class="progress-footer">
            <el-button type="primary" @click="viewBatchLogs">查看该批次日志</el-button>
          </div>
        </el-card>
      </div>

      <!-- 任务创建结果 -->
      <div v-if="createdTask" class="result">
        <el-alert type="success" :closable="false">
          <p>任务创建成功！</p>
          <p>任务名称：{{ createdTask.taskName }}</p>
          <p>批次号：{{ createdTask.batchId }}</p>
          <p>状态：{{ taskStatusText(createdTask.status) }}</p>
          <p>处理结果：将在后台进行，可稍后查看 <el-link type="primary" @click="viewBatchLogs">查看该批次日志</el-link></p>
        </el-alert>
      </div>

      <el-alert v-if="errorMsg" :title="errorMsg" type="error" :closable="false" />
    </el-card>
  </div>
</template>

<script setup>
import {onUnmounted, ref} from 'vue'
import { ElMessage, ElUpload } from 'element-plus'
import { Plus, Delete, ZoomIn, FolderOpened } from '@element-plus/icons-vue'
import { uploadBatchTask, getBatchDetail } from '@/api/captcha'

const taskName = ref('')
const taskDesc = ref('')
const fileList = ref([])
const creating = ref(false)
const createdTask = ref(null)
const errorMsg = ref('')
const uploadRef = ref()

const handleRemove = (file) => {
  const index = fileList.value.findIndex(f => f.uid === file.uid)
  if (index !== -1) fileList.value.splice(index, 1)
}

const handlePreview = (file) => {
  // 预览图片
  window.open(file.url, '_blank')
}

// 新增响应式数据
const taskProgress = ref({
  processed: 0,
  total: 0,
  percentage: 0,
  success: 0,
  fail: 0,
  status: 'primary' // 进度条状态：primary/success/exception
})
const pollingTimer = ref(null)

// 轮询任务详情
const startPolling = (batchId) => {
  if (pollingTimer.value) clearInterval(pollingTimer.value)
  pollingTimer.value = setInterval(async () => {
    try {
      const resp = await getBatchDetail(batchId)
      if (resp.data.code === 200) {
        const task = resp.data.data
        // 更新 createdTask 对象
        createdTask.value = task
        // 更新进度信息
        const total = task.totalNum || 0
        const processed = (task.successNum || 0) + (task.failNum || 0)
        const percentage = total > 0 ? Math.round((processed / total) * 100) : 0
        taskProgress.value = {
          processed,
          total,
          percentage,
          success: task.successNum || 0,
          fail: task.failNum || 0,
          status: percentage === 100 ? 'success' : 'primary'
        }
        // 如果任务已完成或已终止，停止轮询
        if (task.status === 2 || task.status === 3) {
          clearInterval(pollingTimer.value)
          pollingTimer.value = null
        }
      }
    } catch (e) {
      console.error('轮询任务详情失败', e)
    }
  }, 2000) // 每2秒轮询一次
}

const handleCreateTask = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请至少选择一个图片文件')
    return
  }

  const formData = new FormData()
  if (taskName.value) formData.append('taskName', taskName.value)
  if (taskDesc.value) formData.append('taskDesc', taskDesc.value)
  fileList.value.forEach(file => {
    formData.append('files', file.raw)
  })

  creating.value = true
  errorMsg.value = ''
  createdTask.value = null

  try {
    const resp = await uploadBatchTask(formData)
    if (resp.data.code === 200) {
      createdTask.value = resp.data.data
      // 初始化进度
      taskProgress.value = {
        processed: 0,
        total: createdTask.value.totalNum || 0,
        percentage: 0,
        success: 0,
        fail: 0,
        status: 'primary'
      }
      ElMessage.success('任务创建成功，正在后台处理')
      // 清空已选文件列表
      fileList.value = []
      uploadRef.value?.clearFiles()
      // 开始轮询进度
      startPolling(createdTask.value.batchId)
    } else {
      errorMsg.value = resp.data.msg || '创建失败'
    }
  } catch (e) {
    console.error(e)
    errorMsg.value = '请求失败，请检查后端服务'
  } finally {
    creating.value = false
  }
}

const reset = () => {
  taskName.value = ''
  taskDesc.value = ''
  fileList.value = []
  uploadRef.value?.clearFiles()
  createdTask.value = null
  errorMsg.value = ''
}

// 组件卸载时清除定时器
onUnmounted(() => {
  if (pollingTimer.value) {
    clearInterval(pollingTimer.value)
  }
})

// 辅助方法
const taskStatusTag = (status) => {
  const map = ['待执行', '执行中', '已完成', '已终止']
  return map[status] || '未知'
}

const taskStatusText = (status) => {
  const map = ['待执行', '执行中', '已完成', '已终止']
  return map[status] || '未知'
}

const viewBatchLogs = () => {
  // 可跳转到在线识别页面并传入批次号过滤，这里简单提示
  ElMessage.info('功能开发中，请稍后查看日志接口')
}
</script>

<style scoped>
.task-progress {
  margin-top: 20px;
}
.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.task-name {
  font-weight: 500;
}
.progress-stats {
  margin-bottom: 8px;
}
.progress-detail {
  display: flex;
  gap: 20px;
  font-size: 13px;
  color: #606266;
  margin-top: 8px;
}
.progress-footer {
  margin-top: 16px;
  text-align: right;
}
.batch-task {
  padding: 20px;
  max-width: 800px;
  margin: 0 auto;
}
.form-row {
  margin-bottom: 16px;
}
.form-row label {
  display: block;
  margin-bottom: 6px;
  font-weight: 500;
}
.upload-area {
  margin-bottom: 16px;
}
.actions {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}
.result {
  margin-top: 16px;
}
</style>