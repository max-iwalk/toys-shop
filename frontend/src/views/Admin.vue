<template>
  <div class="admin-page">
    <!-- 未登录：登录卡片 -->
    <div v-if="!parent.isAuthed" class="login-card">
      <h1>家长登录 👨‍👩‍👧</h1>
      <p class="hint">这是孩子任务和奖励的管理后台。</p>
      <form @submit.prevent="doLogin">
        <input v-model="u" placeholder="用户名" autocomplete="username" class="input" required />
        <input v-model="p" type="password" placeholder="密码" autocomplete="current-password" class="input" required />
        <button class="btn" :disabled="loading">{{ loading ? '登录中…' : '登录' }}</button>
      </form>
      <p v-if="err" class="err">{{ err }}</p>
      <p class="back"><router-link to="/">← 回孩子主页</router-link></p>
    </div>

    <!-- 登录后：多 Tab 工作台 -->
    <div v-else class="workbench">
      <header class="wb-header">
        <h1>家长中心</h1>
        <div class="actions">
          <router-link to="/" class="link">← 孩子端</router-link>
          <button class="btn ghost" @click="parent.logout(); $router.push('/admin')">登出</button>
        </div>
      </header>

      <nav class="tab-bar">
        <button v-for="t in tabs" :key="t.id" :class="['tab', { on: tab === t.id }]"
                @click="tab = t.id">{{ t.icon }} {{ t.label }}</button>
      </nav>

      <section class="tab-body">
        <!-- 待审打卡 -->
        <div v-if="tab === 'pending'" class="pane">
          <h2>待审打卡（{{ parent.pending.length }}）</h2>
          <p class="empty" v-if="parent.pending.length === 0">没有待审打卡</p>
          <div v-for="c in parent.pending" :key="c.id" class="row">
            <div class="row-main">
              <strong>{{ c.child_name }}</strong> · {{ c.title }}
              <small>{{ c.date }}</small>
              <div v-if="c.note" class="note">备注：{{ c.note }}</div>
            </div>
            <div class="row-actions">
              <button class="btn success" @click="doApprove(c.id, true)">✓ 通过</button>
              <button class="btn danger" @click="doApprove(c.id, false)">✗ 驳回</button>
            </div>
          </div>
        </div>

        <!-- 习惯管理 -->
        <div v-if="tab === 'habits'" class="pane">
          <h2>习惯任务</h2>
          <div class="row-add">
            <input v-model="newHabit.title" placeholder="习惯标题" class="input" />
            <select v-model="newHabit.grade" class="input">
              <option v-for="g in 6" :key="g" :value="g">{{ g }}年级</option>
            </select>
            <select v-model="newHabit.difficulty" class="input">
              <option>简单</option><option>中等</option><option>困难</option>
            </select>
            <input v-model.number="newHabit.stars" type="number" min="1" max="10" placeholder="⭐" class="input narrow" />
            <input v-model="newHabit.icon" placeholder="图标 emoji" class="input narrow" />
            <button class="btn" @click="doCreateHabit">+ 添加</button>
          </div>
          <div v-for="h in parent.habits" :key="h.id" class="row">
            <div class="row-main">
              <span class="emoji">{{ h.icon }}</span>
              <strong>{{ h.title }}</strong>
              <span class="pill">{{ h.grade }}年级</span>
              <span class="pill">{{ h.difficulty }}</span>
              <span class="pill star">⭐{{ h.stars }}</span>
              <span class="pill" :class="{ off: !h.active }">{{ h.active ? '启用' : '停用' }}</span>
            </div>
            <div class="row-actions">
              <button class="btn ghost" @click="toggleHabit(h)">{{ h.active ? '停用' : '启用' }}</button>
              <button class="btn danger" @click="delHabit(h.id)">删除</button>
            </div>
          </div>
        </div>

        <!-- 玩具管理 -->
        <div v-if="tab === 'toys'" class="pane">
          <h2>玩具目录</h2>
          <div class="row-add">
            <ExcelImport @imported="parent.loadToyStats" />
            <router-link to="/admin/add" class="btn">+ 新增玩具</router-link>
          </div>
          <div class="stats-strip">
            <div class="stat"><span>{{ parent.stats.total || 0 }}</span><small>玩具总数</small></div>
            <div v-for="(cnt, g) in parent.stats.by_grade" :key="g" class="stat">
              <span>{{ cnt }}</span><small>{{ g }}年级</small>
            </div>
          </div>
          <AdminTable :toys="toys" @delete="handleDelete" />
        </div>

        <!-- 配额发放 -->
        <div v-if="tab === 'rewards'" class="pane">
          <h2>发放宝箱配额 🎁</h2>
          <p class="hint">宝箱会出现在孩子今日任务墙，打开随机得 1×~3× 星。</p>
          <button class="btn success" :disabled="rewarding" @click="grantChest">{{ rewarding ? '发送中…' : '🎁 发一个宝箱' }}</button>
          <p class="hint">每次发宝箱限频，避免过度刺激（家长节流）。</p>

          <h2 style="margin-top:24px">上架限定玩具 ✨</h2>
          <div class="row-add">
            <select v-model.number="limitedToyId" class="input">
              <option :value="null" disabled>选择玩具…</option>
              <option v-for="t in toys" :key="t.id" :value="t.id">{{ t.name }} ({{ t.grade }}年级)</option>
            </select>
            <button class="btn" :disabled="!limitedToyId" @click="makeLimited">上架限定</button>
          </div>
        </div>

        <!-- AI 行为日志 -->
        <div v-if="tab === 'ai-logs'" class="pane">
          <h2>AI 行为日志（最近 200 条）</h2>
          <p class="hint">所有 AI 通过语音触发的发星/打卡/验证提问都记在此处，可回看干预。</p>
          <table class="log-table">
            <thead><tr><th>时间</th><th>工具</th><th>内容</th><th>结果</th></tr></thead>
            <tbody>
              <tr v-for="a in parent.aiLogs" :key="a.id">
                <td>{{ a.created_at }}</td>
                <td><code>{{ a.tool }}</code></td>
                <td class="cell-pre">{{ a.payload_json }}</td>
                <td class="cell-pre">{{ a.result_json }}</td>
              </tr>
              <tr v-if="parent.aiLogs.length === 0"><td colspan="4" class="empty">暂无 AI 调用</td></tr>
            </tbody>
          </table>
        </div>

        <!-- 设备映射 -->
        <div v-if="tab === 'devices'" class="pane">
          <h2>设备映射 📡</h2>
          <p class="hint">将 ESP32 设备 id 绑定到某个孩子档案，AI 语音默认作用于该孩子。</p>
          <div class="row-add">
            <input v-model="devForm.device_id" placeholder="设备 id" class="input" />
            <select v-model.number="devForm.child_id" class="input">
              <option :value="null" disabled>选择孩子…</option>
              <option v-for="c in children" :key="c.id" :value="c.id">{{ c.name }} ({{ c.grade }}年级)</option>
            </select>
            <button class="btn" :disabled="!devForm.device_id || !devForm.child_id" @click="setDevMap">绑定</button>
          </div>
          <div v-for="d in devMap" :key="d.device_id" class="row">
            <div class="row-main"><code>{{ d.device_id }}</code> → <strong>{{ d.name }}</strong></div>
          </div>
        </div>

        <!-- AI 行为设置 -->
        <div v-if="tab === 'settings'" class="pane">
          <h2>AI 行为设置 ⚙️</h2>
          <p class="hint">控制 AI 语音桥的行为边界：发星权限、会话时长、冷却、每日上限。</p>
          <div class="settings-grid">
            <label class="setting-row">
              <span class="setting-label">AI 直接发星</span>
              <span class="setting-hint">关闭后 AI 验证通过仍会打卡/追问，但不会真正加分（仅口播鼓励）。</span>
              <input type="checkbox" v-model="settings.ai_award_enabled" />
            </label>
            <label class="setting-row">
              <span class="setting-label">单次会话最大时长（分钟）</span>
              <span class="setting-hint">超过后 AI 自动结束本次对话。</span>
              <input type="number" min="1" max="120" v-model.number="settings.session_max_minutes" class="input narrow" />
            </label>
            <label class="setting-row">
              <span class="setting-label">会话间冷却（分钟）</span>
              <span class="setting-hint">上次会话结束后多久才能再开。</span>
              <input type="number" min="0" max="120" v-model.number="settings.session_cooldown_minutes" class="input narrow" />
            </label>
            <label class="setting-row">
              <span class="setting-label">每日 LLM 调用上限</span>
              <span class="setting-hint">超过后 AI 会说"今天聊太多啦休息一下"。</span>
              <input type="number" min="1" max="1000" v-model.number="settings.daily_llm_cap" class="input narrow" />
            </label>
          </div>
          <button class="btn" :disabled="savingSettings" @click="saveSettings">
            {{ savingSettings ? '保存中…' : '保存设置' }}
          </button>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useParentStore } from '../stores/parent'
import { useToast } from '../composables/useToast'
import { useUiStore } from '../stores/ui'
import { childApi_ } from '../api/child'
import { fetchToys, deleteToy } from '../api/toy'
import AdminTable from '../components/AdminTable.vue'
import ExcelImport from '../components/ExcelImport.vue'

const parent = useParentStore()
const ui = useUiStore()
const toast = useToast()

const tabs = [
  { id: 'pending', icon: '📥', label: '待审' },
  { id: 'habits', icon: '✅', label: '习惯' },
  { id: 'toys', icon: '🎁', label: '玩具' },
  { id: 'rewards', icon: '🎊', label: '配额' },
  { id: 'ai-logs', icon: '🤖', label: 'AI 日志' },
  { id: 'devices', icon: '📡', label: '设备' },
  { id: 'settings', icon: '⚙️', label: 'AI 设置' },
]
const tab = ref('pending')

const u = ref('')
const p = ref('')
const loading = ref(false)
const err = ref('')

const newHabit = reactive({ title: '', grade: 1, difficulty: '简单', stars: 2, icon: '✅' })
const rewarding = ref(false)
const limitedToyId = ref(null)
const devForm = reactive({ device_id: '', child_id: null })
const devMap = ref([])
const children = ref([])
const toys = ref([])
const settings = reactive({ ai_award_enabled: true, session_max_minutes: 15,
                            session_cooldown_minutes: 30, daily_llm_cap: 100 })
const savingSettings = ref(false)

async function doLogin() {
  loading.value = true; err.value = ''
  try {
    await parent.login(u.value, p.value)
    toast.success('登录成功')
    await loadData()
  } catch (e) {
    err.value = e.response?.data?.error || '登录失败'
  } finally {
    loading.value = false
  }
}

async function loadData() {
  if (!parent.isAuthed) return
  await Promise.all([
    parent.loadPending(),
    parent.loadHabits(),
    parent.loadAiLogs(),
    parent.loadToyStats(),
    (async () => { toys.value = (await fetchToys()).data })(),
    (async () => { children.value = await parentApi_children() })(),
    (async () => { devMap.value = await parentApi_deviceMap() })(),
    (async () => {
      try {
        const { parentApi_ } = await import('../api/child')
        const s = await parentApi_.settings()
        Object.assign(settings, s)
      } catch (e) { /* ignore */ }
    })(),
  ])
}

async function saveSettings() {
  savingSettings.value = true
  try {
    const { parentApi_ } = await import('../api/child')
    const updated = await parentApi_.saveSettings({ ...settings })
    Object.assign(settings, updated)
    toast.success('已保存')
  } catch (e) {
    toast.error(e.response?.data?.error || '保存失败')
  } finally {
    savingSettings.value = false
  }
}

async function parentApi_children() {
  const { parentApi_ } = await import('../api/child')
  return parentApi_.children()
}
async function parentApi_deviceMap() {
  const { parentApi_ } = await import('../api/child')
  return parentApi_.deviceMap()
}

async function doApprove(cid, approve) {
  try {
    const res = await parent.approve(cid, approve)
    toast.success(approve ? `通过，发 ${res.awarded} ⭐` : '已驳回')
  } catch (e) { toast.error(e.response?.data?.error || '失败') }
}

async function doCreateHabit() {
  if (!newHabit.title) { toast.warn('请填标题'); return }
  try {
    await parent.createHabit({ ...newHabit })
    newHabit.title = ''; newHabit.icon = '✅'
    toast.success('习惯已创建')
  } catch (e) { toast.error('失败') }
}

async function toggleHabit(h) {
  try {
    await parent.updateHabit(h.id, { ...h, active: h.active ? 0 : 1 })
    toast.info(`习惯已${h.active ? '停用' : '启用'}`)
  } catch (e) { toast.error('失败') }
}

async function delHabit(id) {
  const ok = await ui.confirm({ title: '删除习惯', message: '确认删除该习惯？', kind: 'danger' })
  if (!ok) return
  try { await parent.deleteHabit(id); toast.success('已删除') } catch { toast.error('失败') }
}

async function handleDelete(id) {
  const ok = await ui.confirm({ title: '删除玩具', message: '确认删除该玩具？', kind: 'danger' })
  if (!ok) return
  try { await deleteToy(id); await loadToys(); parent.loadToyStats(); toast.success('已删除') }
  catch { toast.error('删除失败') }
}

async function loadToys() {
  toys.value = (await fetchToys()).data
}

async function grantChest() {
  rewarding.value = true
  try {
    await parent.grantTreasure()
    toast.star('已为孩子发一个宝箱 🎁')
  } catch { toast.error('失败') }
  finally { rewarding.value = false }
}

async function makeLimited() {
  try {
    const { parentApi_ } = await import('../api/child')
    await parentApi_.limitedOffer(limitedToyId.value)
    toast.info('已上架为限定')
  } catch { toast.error('失败') }
  limitedToyId.value = null
}

async function setDevMap() {
  try {
    const { parentApi_ } = await import('../api/child')
    await parentApi_.setDeviceMap(devForm.device_id, devForm.child_id)
    devMap.value = await parentApi_deviceMap()
    toast.success('绑定成功')
    devForm.device_id = ''
  } catch { toast.error('失败') }
}

onMounted(async () => {
  if (parent.isAuthed) await loadData()
})
</script>

<style scoped>
.admin-page { padding: clamp(16px, 3vw, 40px); max-width: 1200px; margin: 0 auto; }

/* 登录卡片 */
.login-card {
  max-width: 420px; margin: 80px auto;
  padding: 40px; background: var(--c-card);
  border-radius: var(--radius); box-shadow: var(--shadow-lg);
  text-align: center; animation: pop 0.3s;
}
.login-card h1 { font-size: var(--fs-xl); margin-bottom: 12px; }
.hint { color: var(--c-text-soft); margin-bottom: 16px; font-size: 0.95em; }
.login-card form { display: flex; flex-direction: column; gap: 12px; margin-top: 24px; }
.input {
  width: 100%; padding: 12px 18px;
  border: 2px solid var(--c-border); border-radius: 10px;
  font-size: var(--fs-base); font-family: inherit;
}
.input:focus { outline: none; border-color: var(--c-primary); }
.input.narrow { max-width: 90px; }
.err { color: var(--c-danger); margin-top: 12px; }
.back { margin-top: 20px; }
.back a { color: var(--c-primary); }

/* 工作台 */
.wb-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 12px; }
.wb-header h1 { font-size: var(--fs-xl); }
.actions { display: flex; gap: 12px; align-items: center; }
.link { color: var(--c-primary); font-weight: 600; }

.tab-bar {
  display: flex; gap: 6px; padding: 6px;
  background: var(--c-card); border-radius: 999px; box-shadow: var(--shadow);
  overflow-x: auto; margin-bottom: var(--gap);
}
.tab {
  flex: 1; min-width: max-content;
  padding: 10px 18px; border: none; background: transparent;
  border-radius: 999px; font-size: var(--fs-base); font-weight: 600;
  color: var(--c-text-soft); transition: all var(--t-fast);
}
.tab.on { background: var(--c-primary); color: #fff; }

.tab-body { background: var(--c-card); border-radius: var(--radius); padding: var(--gap); box-shadow: var(--shadow); min-height: 360px; }
.pane { animation: pop 0.25s; }
.pane h2 { font-size: var(--fs-lg); margin-bottom: 12px; }
.empty { color: var(--c-text-soft); padding: 30px; text-align: center; }

.row {
  display: flex; justify-content: space-between; align-items: center; gap: 12px;
  padding: 14px 16px; border: 1px solid var(--c-border); border-radius: 12px;
  margin-bottom: 10px; flex-wrap: wrap;
}
.row-main { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.row-main small { color: var(--c-text-soft); margin-left: 8px; }
.row-main .note { width: 100%; color: var(--c-text-soft); font-size: 0.9em; }
.row-actions { display: flex; gap: 8px; }
.row-add { display: flex; gap: 10px; margin-bottom: 18px; flex-wrap: wrap; }
.row-add .input { flex: 1; min-width: 140px; }

.emoji { font-size: 1.4em; }
.pill.star { background: #fff7d6; color: #8a5a00; }
.pill.off { background: #eee; color: #aaa; }

.stats-strip { display: flex; gap: 12px; flex-wrap: wrap; margin: 14px 0; }
.stat { padding: 10px 18px; background: #f4f7fb; border-radius: 10px; text-align: center; }
.stat span { font-size: var(--fs-xl); font-weight: 800; color: var(--c-primary); display: block; }
.stat small { color: var(--c-text-soft); }

.log-table { width: 100%; border-collapse: collapse; }
.log-table th { text-align: left; padding: 10px; background: #f4f7fb; }
.log-table td { padding: 10px; border-top: 1px solid var(--c-border); vertical-align: top; }
.cell-pre { font-family: monospace; font-size: 0.85em; max-width: 320px; overflow-x: auto; white-space: pre-wrap; }
code { background: #f0f4f9; padding: 2px 6px; border-radius: 4px; }

/* AI 设置面板 */
.settings-grid { display: flex; flex-direction: column; gap: 14px; margin-bottom: 18px; }
.setting-row {
  display: grid; grid-template-columns: 1fr 2fr auto;
  gap: 16px; align-items: center;
  padding: 14px 16px; border: 1px solid var(--c-border); border-radius: 12px;
  cursor: pointer;
}
.setting-label { font-weight: 600; }
.setting-hint { color: var(--c-text-soft); font-size: 0.9em; }
.setting-row input[type="checkbox"] { width: 28px; height: 28px; cursor: pointer; justify-self: end; }
.setting-row .input.narrow { justify-self: end; max-width: 100px; }
</style>