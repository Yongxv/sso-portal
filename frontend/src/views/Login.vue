<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const errorMsg = ref('')

async function submit() {
  if (!form.username || !form.password) {
    errorMsg.value = '请输入账号和密码'
    return
  }
  errorMsg.value = ''
  loading.value = true
  try {
    const data = await auth.login(form.username.trim(), form.password)
    if (data?.must_change_password) {
      ElMessage.warning('检测到初始密码，请尽快在门户右上角修改密码')
    }
    const redirect = (route.query.redirect as string) || '/portal'
    router.replace(redirect)
  } catch (e: any) {
    errorMsg.value = e?.response?.data?.detail || '登录失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="bg-orb orb-1"></div>
    <div class="bg-orb orb-2"></div>

    <div class="login-card">
      <div class="brand">
        <div class="brand-logo">星</div>
        <div class="brand-text">
          <h1>统一门户</h1>
          <p>一次登录 · 通行各业务系统</p>
        </div>
      </div>

      <el-form class="login-form" @submit.prevent="submit">
        <el-input
          v-model="form.username"
          size="large"
          placeholder="门户账号"
          autocomplete="username"
          @keyup.enter="submit"
        >
          <template #prefix><span class="input-icon">👤</span></template>
        </el-input>

        <el-input
          v-model="form.password"
          type="password"
          size="large"
          placeholder="密码"
          show-password
          autocomplete="current-password"
          @keyup.enter="submit"
        >
          <template #prefix><span class="input-icon">🔒</span></template>
        </el-input>

        <p v-if="errorMsg" class="error-tip">{{ errorMsg }}</p>

        <el-button class="submit-btn" type="primary" size="large" :loading="loading" @click="submit">
          登 录
        </el-button>
      </el-form>

      <p class="footer-tip">账号由门户管理员分配 · 登录后可免登进入 NC / CRM / SRM</p>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0f2557 0%, #1b3f8f 45%, #2563eb 100%);
  overflow: hidden;
}

.bg-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(60px);
  opacity: 0.45;
}
.orb-1 {
  width: 420px;
  height: 420px;
  background: #60a5fa;
  top: -120px;
  right: -80px;
}
.orb-2 {
  width: 360px;
  height: 360px;
  background: #22d3ee;
  bottom: -140px;
  left: -100px;
}

.login-card {
  position: relative;
  z-index: 1;
  width: 400px;
  padding: 42px 40px 32px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.97);
  box-shadow: 0 24px 60px rgba(4, 18, 56, 0.35);
}

.brand {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 30px;
}
.brand-logo {
  width: 46px;
  height: 46px;
  border-radius: 12px;
  background: linear-gradient(135deg, #2563eb, #1e40af);
  color: #fff;
  font-size: 22px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.brand-text h1 {
  margin: 0;
  font-size: 21px;
  letter-spacing: 1px;
}
.brand-text p {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: #7a8aa5;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.input-icon {
  font-size: 14px;
  opacity: 0.6;
}

.submit-btn {
  margin-top: 6px;
  height: 46px;
  font-size: 15.5px;
  letter-spacing: 4px;
  border-radius: 10px;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  border: none;
}

.error-tip {
  margin: -4px 0 0;
  font-size: 13px;
  color: #e04a4a;
}

.footer-tip {
  margin: 24px 0 0;
  text-align: center;
  font-size: 12px;
  color: #9aa8bd;
}
</style>
