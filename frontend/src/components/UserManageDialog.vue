<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import client from '@/api/client'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ (e: 'update:visible', v: boolean): void }>()

const users = ref<any[]>([])
const loading = ref(false)
const showAdd = ref(false)
const saving = ref(false)

const form = reactive({ username: '', display_name: '', password: '', role: 'user' })

async function load() {
  loading.value = true
  try {
    const { data } = await client.get('/users')
    users.value = data.items || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '加载用户失败')
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (v) => { if (v) load() })

async function addUser() {
  if (!form.username.trim() || form.password.length < 8) {
    ElMessage.warning('账号必填，密码至少 8 位')
    return
  }
  saving.value = true
  try {
    await client.post('/users', {
      username: form.username.trim(),
      display_name: form.display_name.trim(),
      password: form.password,
      role: form.role
    })
    ElMessage.success('已创建，用户首次登录后需改密')
    form.username = ''
    form.display_name = ''
    form.password = ''
    form.role = 'user'
    showAdd.value = false
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '创建失败')
  } finally {
    saving.value = false
  }
}

async function resetPassword(row: any) {
  try {
    const { value } = await ElMessageBox.prompt(`为 ${row.username} 设置新密码（至少 8 位）`, '重置密码', {
      inputType: 'password',
      inputPattern: /^.{8,}$/,
      inputErrorMessage: '至少 8 位'
    })
    await client.patch(`/users/${row.id}`, { password: value })
    ElMessage.success('密码已重置，该用户下次登录需改密')
    await load()
  } catch {
    /* 用户取消 */
  }
}

async function toggleActive(row: any) {
  try {
    await client.patch(`/users/${row.id}`, { is_active: !row.is_active })
    ElMessage.success(row.is_active ? '已停用' : '已启用')
    await load()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '操作失败')
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="用户管理"
    width="720px"
    @update:model-value="emit('update:visible', $event)"
  >
    <div class="toolbar">
      <span class="hint">仅管理员可见：新增账号、重置密码、启用停用</span>
      <el-button type="primary" size="small" @click="showAdd = !showAdd">
        {{ showAdd ? '收起' : '新增用户' }}
      </el-button>
    </div>

    <el-form v-if="showAdd" class="add-form" inline @submit.prevent="addUser">
      <el-form-item label="账号">
        <el-input v-model="form.username" style="width: 130px" />
      </el-form-item>
      <el-form-item label="姓名">
        <el-input v-model="form.display_name" style="width: 120px" />
      </el-form-item>
      <el-form-item label="初始密码">
        <el-input v-model="form.password" type="password" show-password style="width: 140px" />
      </el-form-item>
      <el-form-item label="角色">
        <el-select v-model="form.role" style="width: 96px">
          <el-option label="普通" value="user" />
          <el-option label="管理员" value="admin" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" @click="addUser">创建</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="users" size="small" max-height="360">
      <el-table-column prop="username" label="账号" width="130" />
      <el-table-column prop="display_name" label="姓名" width="120" />
      <el-table-column prop="role" label="角色" width="90">
        <template #default="{ row }">{{ row.role === 'admin' ? '管理员' : '普通' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
            {{ row.is_active ? '正常' : '已停用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="resetPassword(row)">重置密码</el-button>
          <el-button link :type="row.is_active ? 'danger' : 'success'" size="small" @click="toggleActive(row)">
            {{ row.is_active ? '停用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-dialog>
</template>

<style scoped>
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}
.hint {
  font-size: 12.5px;
  color: #8b9ab3;
}
.add-form {
  background: #f7f9fe;
  border: 1px solid #e8edf6;
  border-radius: 10px;
  padding: 14px 14px 0;
  margin-bottom: 14px;
}
</style>
