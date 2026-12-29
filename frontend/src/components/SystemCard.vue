<script setup lang="ts">
interface PortalSystem {
  id: string
  name: string
  desc: string
  icon: string
  color: string
  adapter: string
  bind_required: boolean
  bind_optional: boolean
  bound: boolean
  ready?: boolean
}

const props = defineProps<{ system: PortalSystem }>()
const emit = defineEmits<{
  (e: 'open', system: PortalSystem): void
  (e: 'bind', system: PortalSystem): void
}>()

const adapterLabel: Record<string, string> = {
  nc_sso: '官方免登',
  token_redirect: '免登跳转',
  form_forward: '账密代填',
  direct_link: '直接打开',
  client_app: '客户端',
  manual_fill: '账密速填'
}

function onOpen() {
  if (props.system.bind_required && !props.system.bound) {
    emit('bind', props.system)
    return
  }
  emit('open', props.system)
}
</script>

<template>
  <div class="card" @click="onOpen">
    <div class="card-top">
      <div
        class="icon"
        :style="{ background: system.color, fontSize: system.icon.length > 3 ? '12px' : '15px' }"
      >{{ system.icon }}</div>
      <span class="tag">{{ adapterLabel[system.adapter] || system.adapter }}</span>
    </div>

    <h3>{{ system.name }}</h3>
    <p>{{ system.desc }}</p>

    <div class="card-bottom">
      <span v-if="!system.ready" class="state warn">待配置地址</span>
      <span v-else-if="system.adapter === 'client_app'" class="state">查看连接信息</span>
      <span v-else-if="system.bind_required && !system.bound" class="state warn">未绑定账号</span>
      <span v-else-if="system.bound" class="state ok">已绑定</span>
      <span v-else class="state">点击打开</span>

      <div class="links">
        <span
          v-if="system.bind_optional"
          class="bind-link"
          @click.stop="emit('bind', system)"
        >{{ system.bound ? '改绑定' : '绑定账号' }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.card {
  position: relative;
  padding: 22px 22px 18px;
  border-radius: 14px;
  background: #fff;
  border: 1px solid #e8edf6;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}
.card:hover {
  transform: translateY(-4px);
  border-color: #c7d7f5;
  box-shadow: 0 14px 30px rgba(24, 60, 140, 0.12);
}

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}
.icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  color: #fff;
  font-weight: 700;
  font-size: 15px;
  display: flex;
  align-items: center;
  justify-content: center;
  letter-spacing: 0.5px;
}
.tag {
  font-size: 11.5px;
  color: #7a8aa5;
  background: #f3f6fc;
  border-radius: 20px;
  padding: 3px 10px;
}

h3 {
  margin: 0 0 6px;
  font-size: 16.5px;
}
p {
  margin: 0 0 16px;
  font-size: 13px;
  color: #7a8aa5;
  min-height: 19px;
}

.card-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px solid #f0f3f9;
  padding-top: 12px;
}
.state {
  font-size: 12.5px;
  color: #9aa8bd;
}
.state.ok {
  color: #0f9d58;
}
.state.warn {
  color: #e08a1e;
}
.links {
  display: flex;
  align-items: center;
  gap: 12px;
}
.bind-link {
  font-size: 12.5px;
  color: #2563eb;
}
.bind-link:hover {
  text-decoration: underline;
}
</style>
