<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import client from '@/api/client'

const props = defineProps<{ visible: boolean; system: any }>()
const emit = defineEmits<{
  (e: 'update:visible', v: boolean): void
  (e: 'rebind', system: any): void
}>()

const account = ref('')
const password = ref('')
const showPwd = ref(false)
const loading = ref(false)

const masked = computed(() =>
  showPwd.value ? password.value : '•'.repeat(Math.min(password.value.length || 6, 12))
)

const steps = computed(() => [
  '复制账号和密码',
  '点「打开登录页」进入系统',
  '粘贴账号密码，输入验证码完成登录'
])

watch(
  () => props.visible,
  async (v) => {
    if (!v) return
    loading.value = true
    showPwd.value = false
    account.value = ''
    password.value = ''
    try {
      const { data } = await client.get(`/bindings/${props.system.id}/credentials`)
      account.value = data.account || ''
      password.value = data.password || ''
    } catch (e: any) {
      ElMessage.warning(e?.response?.data?.detail || '读取账号失败，请重新绑定')
    } finally {
      loading.value = false
    }
  }
)

async function copy(text: string, label: string) {
  if (!text) {
    ElMessage.warning('没有可复制的内容')
    return
  }
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success(`${label}已复制`)
  } catch {
    ElMessage.warning('浏览器不允许自动复制，请手动选中后复制')
  }
}

async function copyBoth() {
  await copy(`账号：${account.value}\n密码：${password.value}`, '账号密码')
}

function openSite() {
  window.open(`/api/sso/${encodeURIComponent(props.system.id)}/launch`, '_blank')
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="`${system?.name || ''} · 账号速填`"
    width="460px"
    @update:model-value="emit('update:visible', $event)"
  >
    <div v-loading="loading" class="body">
      <div class="row">
        <span class="k">账号</span>
        <span class="v">{{ account || '—' }}</span>
        <el-button size="small" @click="copy(account, '账号')">复制</el-button>
      </div>

      <div class="row">
        <span class="k">密码</span>
        <span class="v mono">{{ masked }}</span>
        <el-button size="small" link @click="showPwd = !showPwd">{{ showPwd ? '隐藏' : '显示' }}</el-button>
        <el-button size="small" @click="copy(password, '密码')">复制</el-button>
      </div>

      <div class="tip">
        <p class="tip-title">登录步骤</p>
        <ol>
          <li v-for="(s, i) in steps" :key="i">{{ s }}</li>
        </ol>
      </div>

      <p class="hint">
        该系统的登录页是前端应用、带图形验证码，门户没法替你自动提交，所以用「一键复制 + 粘贴」的方式最快。
      </p>
    </div>

    <template #footer>
      <div class="footer">
        <el-button link type="primary" @click="emit('rebind', system)">换绑账号</el-button>
        <span class="spacer" />
        <el-button @click="copyBoth">复制账号+密码</el-button>
        <el-button type="primary" @click="openSite">打开登录页</el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.body {
  min-height: 120px;
}
.row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid #f1f4fa;
}
.k {
  flex: 0 0 42px;
  font-size: 13px;
  color: #7b8aa5;
}
.v {
  flex: 1;
  font-size: 14px;
  color: #1f2d3d;
  word-break: break-all;
}
.v.mono {
  font-family: Consolas, Menlo, monospace;
  letter-spacing: 1px;
}
.tip {
  margin-top: 14px;
  background: #f7f9fe;
  border: 1px solid #e8edf6;
  border-radius: 10px;
  padding: 12px 14px;
}
.tip-title {
  margin: 0 0 6px;
  font-size: 12.5px;
  color: #55647d;
  font-weight: 600;
}
.tip ol {
  margin: 0;
  padding-left: 18px;
  font-size: 12.5px;
  color: #6b7a94;
  line-height: 1.9;
}
.hint {
  margin: 12px 0 0;
  font-size: 12px;
  color: #a3afc4;
  line-height: 1.7;
}
.footer {
  display: flex;
  align-items: center;
  gap: 8px;
}
.spacer {
  flex: 1;
}
</style>
