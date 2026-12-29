<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import client from '@/api/client'

interface Action {
  type: string
  system_id: string
  name?: string
  url: string
}
interface Msg {
  role: 'user' | 'assistant'
  content: string
  actions?: Action[]
}

const open = ref(false) // 默认收起，只在右下角保留「AI 助手」入口
const unread = ref(false)
const input = ref('')
const sending = ref(false)
const llmEnabled = ref(false)
const listRef = ref<HTMLElement | null>(null)

const messages = ref<Msg[]>([
  {
    role: 'assistant',
    content: '你好，我是门户 AI 助手，可以帮你查待办、看已接入的系统，或直接打开某个系统。'
  }
])

const quickAsk = ['今天要处理什么', '有哪些系统', '打开NC']

onMounted(async () => {
  try {
    const { data } = await client.get('/chat/status')
    llmEnabled.value = !!data.llm_enabled
  } catch {
    /* 取不到状态按本地应答展示 */
  }
})

async function scrollBottom() {
  await nextTick()
  if (listRef.value) listRef.value.scrollTop = listRef.value.scrollHeight
}

function toggle() {
  open.value = !open.value
  if (open.value) {
    unread.value = false
    scrollBottom()
  }
}

async function send(text?: string) {
  const content = (text ?? input.value).trim()
  if (!content || sending.value) return
  input.value = ''
  messages.value.push({ role: 'user', content })
  sending.value = true
  await scrollBottom()

  try {
    const history = messages.value
      .slice(0, -1)
      .map((m) => ({ role: m.role, content: m.content }))

    const { data } = await client.post('/chat', { message: content, history })
    messages.value.push({
      role: 'assistant',
      content: data.reply || '（没有返回内容）',
      actions: data.actions || []
    })
    if (!open.value) unread.value = true
  } catch (e: any) {
    messages.value.push({
      role: 'assistant',
      content: e?.response?.data?.detail || '助手暂时不可用，请稍后再试'
    })
  } finally {
    sending.value = false
    await scrollBottom()
  }
}

function openAction(action: Action) {
  window.open(action.url, '_blank')
}
</script>

<template>
  <!-- 右下角入口：默认收起，明确标注是 AI 智能助手 -->
  <button
    class="fab"
    :class="{ active: open }"
    :title="open ? '收起 AI 助手' : '打开 AI 助手'"
    @click="toggle"
  >
    <span class="emoji">🤖</span>
    <span class="label">{{ open ? '收起助手' : 'AI 智能助手' }}</span>
    <span v-if="unread && !open" class="dot"></span>
  </button>

  <!-- 展开状态：圆钮上方小窗 -->
  <section v-if="open" class="win">
    <header class="head">
      <span class="title">🤖 AI 智能助手</span>
      <div class="ops">
        <el-tag :type="llmEnabled ? 'success' : 'info'" size="small">
          {{ llmEnabled ? '大模型' : '本地应答' }}
        </el-tag>
        <button class="close" title="收起" @click="toggle">×</button>
      </div>
    </header>

    <div ref="listRef" class="chat">
      <div v-for="(m, i) in messages" :key="i" class="row" :class="m.role">
        <div class="bubble">
          <p class="text">{{ m.content }}</p>
          <div v-if="m.actions?.length" class="actions">
            <el-button
              v-for="a in m.actions"
              :key="a.system_id"
              type="primary"
              size="small"
              @click="openAction(a)"
            >
              打开 {{ a.name || a.system_id }}
            </el-button>
          </div>
        </div>
      </div>
      <div v-if="sending" class="row assistant">
        <div class="bubble typing">正在查询…</div>
      </div>
    </div>

    <div class="quick">
      <el-button v-for="q in quickAsk" :key="q" size="small" round @click="send(q)">{{ q }}</el-button>
    </div>

    <div class="input-row">
      <el-input
        v-model="input"
        size="small"
        placeholder="问点什么…"
        :disabled="sending"
        @keyup.enter="send()"
      />
      <el-button type="primary" size="small" :loading="sending" @click="send()">发送</el-button>
    </div>
  </section>
</template>

<style scoped>
.fab {
  position: fixed;
  right: 24px;
  bottom: 24px;
  height: 46px;
  padding: 0 16px 0 13px;
  display: flex;
  align-items: center;
  gap: 8px;
  border-radius: 23px;
  border: none;
  background: #2563eb;
  color: #fff;
  cursor: pointer;
  box-shadow: 0 8px 24px rgba(37, 99, 235, 0.35);
  z-index: 3001;
  transition: transform 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
}
.fab:hover {
  transform: translateY(-2px);
}
.fab.active {
  background: #1d4ed8;
  box-shadow: 0 8px 24px rgba(37, 99, 235, 0.45), 0 0 0 4px rgba(37, 99, 235, 0.15);
}
.emoji {
  font-size: 20px;
  line-height: 1;
}
.label {
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.3px;
  white-space: nowrap;
}
.dot {
  position: absolute;
  top: 2px;
  right: 4px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #ef4444;
  border: 2px solid #fff;
}

.win {
  position: fixed;
  right: 24px;
  bottom: 84px;
  width: min(336px, calc(100vw - 48px));
  height: min(460px, calc(100vh - 150px));
  display: flex;
  flex-direction: column;
  background: #fff;
  border: 1px solid #e8edf6;
  border-radius: 14px;
  padding: 12px 14px 12px;
  box-shadow: 0 18px 48px rgba(15, 30, 60, 0.18);
  z-index: 3000;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 9px;
  border-bottom: 1px solid #f0f3f9;
}
.title {
  font-size: 14px;
  font-weight: 600;
}
.ops {
  display: flex;
  align-items: center;
  gap: 8px;
}
.close {
  width: 22px;
  height: 22px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #94a3b8;
  font-size: 17px;
  line-height: 1;
  cursor: pointer;
}
.close:hover {
  background: #f1f5f9;
  color: #334155;
}

.chat {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}
.row {
  display: flex;
  margin: 7px 0;
}
.row.user {
  justify-content: flex-end;
}
.bubble {
  max-width: 86%;
  padding: 8px 11px;
  border-radius: 12px;
  background: #f5f7fb;
  font-size: 12.5px;
  line-height: 1.62;
}
.row.user .bubble {
  background: #2563eb;
  color: #fff;
}
.text {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
.typing {
  color: #8b9ab3;
}
.actions {
  margin-top: 7px;
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.quick {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
  padding: 8px 0 7px;
  border-top: 1px solid #f0f3f9;
}
.quick :deep(.el-button) {
  font-size: 11.5px;
  padding: 5px 9px;
  height: auto;
}

.input-row {
  display: flex;
  gap: 6px;
}
</style>
