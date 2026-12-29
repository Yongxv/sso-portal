<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import client from '@/api/client'

const props = defineProps<{ visible: boolean; system: any }>()
const emit = defineEmits<{ (e: 'update:visible', v: boolean): void; (e: 'saved', systemId: string): void }>()

const form = reactive({ account: '', password: '' })
const saving = ref(false)

watch(
  () => props.visible,
  (v) => {
    if (v) {
      form.account = ''
      form.password = ''
    }
  }
)

async function save() {
  if (!form.account.trim()) {
    ElMessage.warning('请填写该系统的登录账号')
    return
  }
  if (props.system?.bind_required && !form.password) {
    ElMessage.warning('该系统需要密码才能自动登录')
    return
  }
  saving.value = true
  try {
    await client.post('/bindings', {
      system_id: props.system.id,
      account: form.account.trim(),
      password: form.password
    })
    ElMessage.success('绑定成功')
    emit('saved', props.system.id)
    emit('update:visible', false)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '绑定失败')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="`绑定 ${system?.name || ''} 账号`"
    width="440px"
    @update:model-value="emit('update:visible', $event)"
  >
    <el-alert
      type="info"
      :closable="false"
      show-icon
      style="margin-bottom: 18px"
      title="密码加密保存在服务器；只有你本人点开「账号速填」时才会回显给自己。"
    />

    <el-form label-width="82px">
      <el-form-item label="系统账号">
        <el-input v-model="form.account" placeholder="该系统里的登录账号" />
      </el-form-item>
      <el-form-item label="密码">
        <el-input v-model="form.password" type="password" show-password placeholder="该系统登录密码" />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="save">保存绑定</el-button>
    </template>
  </el-dialog>
</template>
