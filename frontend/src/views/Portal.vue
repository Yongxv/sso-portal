<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import client from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import SystemCard from '@/components/SystemCard.vue'
import BindDialog from '@/components/BindDialog.vue'
import AccountDialog from '@/components/AccountDialog.vue'
import ChangePasswordDialog from '@/components/ChangePasswordDialog.vue'
import UserManageDialog from '@/components/UserManageDialog.vue'
import AgentPanel from '@/components/AgentPanel.vue'

const router = useRouter()
const auth = useAuthStore()

const title = ref('统一门户')
const subtitle = ref('')
const systems = ref<any[]>([])
const loading = ref(true)

const bindVisible = ref(false)
const bindTarget = ref<any>(null)
const credVisible = ref(false)
const credTarget = ref<any>(null)
const pwdVisible = ref(false)
const userVisible = ref(false)

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '上午好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

async function load() {
  loading.value = true
  try {
    const { data } = await client.get('/systems')
    title.value = data.title || '统一门户'
    subtitle.value = data.subtitle || ''
    systems.value = data.systems || []
    document.title = title.value
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '加载系统列表失败')
  } finally {
    loading.value = false
  }
}

const launchUrl = (id: string) => `/api/sso/${encodeURIComponent(id)}/launch`

// 统一在浏览器新标签页打开目标系统（免登由 Cookie 生效，无需内嵌）；
// 账密速填类系统（SPA + 验证码）先弹「账号速填」面板，复制后手动登录。
function openSystem(system: any) {
  if (system.adapter === 'manual_fill') {
    credTarget.value = system
    credVisible.value = true
    return
  }
  window.open(launchUrl(system.id), '_blank')
}

function rebindFromCred(system: any) {
  credVisible.value = false
  openBind(system)
}

function openBind(system: any) {
  bindTarget.value = system
  bindVisible.value = true
}

async function afterBind(systemId: string) {
  await load()
  ElMessage.success('绑定完成，现在可以直接点开该卡片')
}

async function logout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '退出', { type: 'warning' })
  } catch {
    return
  }
  await auth.logout()
  router.replace('/login')
}

onMounted(load)
</script>

<template>
  <div class="portal">
    <header class="topbar">
      <div class="brand">
        <div class="logo">星</div>
        <div>
          <h1>{{ title }}</h1>
          <p v-if="subtitle">{{ subtitle }}</p>
        </div>
      </div>

      <div class="right">
        <span class="greet">{{ greeting }}，{{ auth.user?.display_name || auth.user?.username }}</span>
        <el-button v-if="auth.isAdmin" link @click="userVisible = true">用户管理</el-button>
        <el-button link @click="pwdVisible = true">修改密码</el-button>
        <el-button link type="danger" @click="logout">退出</el-button>
      </div>
    </header>

    <main class="content">
      <div class="section-head">
        <h2>业务系统</h2>
        <span class="count">共 {{ systems.length }} 个 · 点击卡片免登进入</span>
      </div>

      <div v-loading="loading" class="grid">
        <SystemCard
          v-for="s in systems"
          :key="s.id"
          :system="s"
          @open="openSystem"
          @bind="openBind"
        />
      </div>

      <div v-if="!loading && !systems.length" class="empty">
        还没有配置任何系统，请编辑 backend/config/systems.yaml 后重启后端
      </div>

      <p class="footnote">
        二期将上线「待办工作台」，把各系统未完成的任务汇总到这里。
      </p>
    </main>

    <BindDialog v-model:visible="bindVisible" :system="bindTarget" @saved="afterBind" />
    <AccountDialog v-model:visible="credVisible" :system="credTarget" @rebind="rebindFromCred" />
    <ChangePasswordDialog v-model:visible="pwdVisible" />
    <UserManageDialog v-model:visible="userVisible" />
    <AgentPanel />
  </div>
</template>

<style scoped>
.portal {
  min-height: 100%;
  background: #f5f7fb;
}

.topbar {
  height: 74px;
  padding: 0 40px;
  background: #fff;
  border-bottom: 1px solid #e8edf6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: sticky;
  top: 0;
  z-index: 10;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.logo {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: linear-gradient(135deg, #2563eb, #1e40af);
  color: #fff;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.brand h1 {
  margin: 0;
  font-size: 17px;
  letter-spacing: 0.5px;
}
.brand p {
  margin: 3px 0 0;
  font-size: 12px;
  color: #94a3b8;
}

.right {
  display: flex;
  align-items: center;
  gap: 6px;
}
.greet {
  font-size: 13px;
  color: #55647d;
  margin-right: 8px;
}

.content {
  max-width: 1180px;
  margin: 0 auto;
  padding: 32px 40px 60px;
}

.section-head {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 18px;
}
.section-head h2 {
  margin: 0;
  font-size: 18px;
}
.count {
  font-size: 12.5px;
  color: #94a3b8;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 18px;
  min-height: 120px;
}

.empty {
  padding: 40px;
  text-align: center;
  color: #94a3b8;
  font-size: 13.5px;
  background: #fff;
  border: 1px dashed #dfe6f2;
  border-radius: 14px;
}

.footnote {
  margin-top: 34px;
  font-size: 12.5px;
  color: #a8b4c8;
  text-align: center;
}
</style>
