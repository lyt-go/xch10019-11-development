<template>
  <section class="page" :data-module="meta.key">
    <header class="page-head">
      <div>
        <h2>{{ meta.name }}</h2>
        <p class="page-desc">{{ meta.desc }}</p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记{{ meta.entity }}
        </button>
        <button class="btn" data-testid="export" type="button" @click="exportRows">
          导出{{ meta.name }}清单
        </button>
      </div>
    </header>

    <div class="stat-row">
      <article v-for="item in stats" :key="item.label" class="stat-card">
        <span class="stat-label">{{ item.label }}</span>
        <strong class="stat-value">{{ item.value }}</strong>
      </article>
    </div>

    <p class="status-legend">
      <span v-for="item in statusSummary" :key="item.status" class="legend-item">
        {{ item.status }}：{{ item.count }}
      </span>
    </p>

    <!-- 研究成果：成果证据清单，作者先确认采样证据再登记 -->
    <section v-if="isResearch" class="evidence-panel" data-testid="evidence-panel">
      <header class="evidence-head">
        <h3>成果证据清单</h3>
        <p class="page-desc">按来源个体、采集日期、采集地点追溯样本档案；同名个体按采集地点分开，仅研究范围内母样可挂接。</p>
      </header>
      <form class="filter-bar evidence-filter" @submit.prevent="reloadEvidence">
        <label class="filter-item">
          <span>来源个体</span>
          <input v-model="evidenceFilters.source_individual" data-testid="filter-evidence-individual" placeholder="按来源个体检索，如 雪豹-雪岚" />
        </label>
        <label class="filter-item">
          <span>采集日期</span>
          <input v-model="evidenceFilters.collect_date" data-testid="filter-evidence-date" type="date" />
        </label>
        <label class="filter-item">
          <span>采集地点</span>
          <input v-model="evidenceFilters.collect_place" data-testid="filter-evidence-place" placeholder="按采集地点检索" />
        </label>
        <label class="filter-item">
          <span>所属区域</span>
          <input v-model="evidenceFilters.region" data-testid="filter-evidence-region" placeholder="按区域过滤，如 A区" />
        </label>
        <label class="filter-item">
          <span>研究范围（成果声明）</span>
          <input v-model="evidenceFilters.research_scope" data-testid="filter-evidence-scope" placeholder="如 A区" />
        </label>
        <button class="btn primary" data-testid="evidence-query" type="submit">追溯样本</button>
        <button class="btn ghost" type="button" @click="resetEvidence">重置条件</button>
      </form>

      <div class="table-scroll">
        <table class="data-table evidence-table">
          <thead>
            <tr>
              <th>选择分装</th>
              <th>母样编号</th>
              <th>来源个体</th>
              <th>采集地点 / 坐标</th>
              <th>所属区域</th>
              <th>采集日期</th>
              <th>分装件</th>
              <th>采集点状态</th>
              <th>研究范围</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="group in evidence.items" :key="group.母样编号" :data-testid="`evidence-row-${group.母样编号}`"
                :class="{ 'disputed-row': group.采集点有争议, 'out-scope-row': !group.在研究范围内 }">
              <td>
                <label v-for="aliquot in group.分装件" :key="aliquot.样本编号" class="aliquot-pick">
                  <input
                    type="checkbox"
                    :value="aliquot.样本编号"
                    :disabled="!group.在研究范围内"
                    :data-testid="`pick-${aliquot.样本编号}`"
                    v-model="selectedAliquots"
                  />
                  {{ aliquot.样本编号 }}
                </label>
                <span v-if="!group.分装件.length" class="muted">无分装件</span>
              </td>
              <td>{{ group.母样编号 }}</td>
              <td>{{ group.来源个体 }}</td>
              <td>
                {{ group.采集地点 }}
                <small class="muted">{{ group.采集坐标 }}</small>
              </td>
              <td>{{ group.所属区域 }}</td>
              <td>{{ group.采集日期 }}</td>
              <td>{{ group.分装件.length }} 份</td>
              <td>
                <span :class="['badge', group.采集点有争议 ? 'badge-danger' : 'badge-ok']"
                      :data-testid="`dispute-badge-${group.母样编号}`">
                  {{ group.采集点状态 }}
                </span>
                <small v-if="group.采集点有争议" class="danger-text">{{ group.异议说明 }}</small>
              </td>
              <td>
                <span :class="['badge', group.在研究范围内 ? 'badge-ok' : 'badge-muted']">
                  {{ group.在研究范围内 ? '范围内可挂接' : '范围外不可挂接' }}
                </span>
              </td>
            </tr>
            <tr v-if="!evidence.items.length">
              <td colspan="9" class="empty-state">未追溯到样本档案，请调整检索条件</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="evidence-summary" data-testid="evidence-summary">
        <span>已选分装件：<strong>{{ selectedAliquots.length }}</strong> 件</span>
        <span>去重母样：<strong data-testid="selected-mother-count">{{ selectedMotherCount }}</strong> 个（母样证据只算一次）</span>
        <span v-if="selectedDisputed.length" class="danger-text">
          争议母样：{{ selectedDisputed.join('、') }}（可登记为有争议来源稿件，异议解除前不可发表）
        </span>
        <button class="btn primary" data-testid="use-evidence" type="button" :disabled="!selectedAliquots.length"
                @click="prefillCreateFromEvidence">
          持证据清单去登记成果
        </button>
      </div>
    </section>

    <form class="filter-bar" @submit.prevent="reload">
      <label v-for="field in filterFields" :key="field" class="filter-item">
        <span>{{ field }}</span>
        <input v-model="filters[field]" :data-testid="`filter-${field}`" :placeholder="`按${field}检索`" />
      </label>
      <button class="btn" data-testid="query" type="submit">查询</button>
      <button class="btn ghost" data-testid="reset" type="button" @click="resetFilters">重置条件</button>
    </form>

    <div class="table-scroll"><table class="data-table">
      <thead>
        <tr>
          <th v-for="column in meta.fields" :key="column">{{ column }}</th>
          <th>当前状态</th>
          <th>可执行动作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="String(row.id)" :data-testid="`row-${row.id}`"
            :data-status="String(row.status)" :class="{ 'abnormal-row': row.abnormal }">
          <td v-for="column in meta.fields" :key="column">
            {{ displayCell(row, column) }}
            <span v-if="column === '样本编号' && isSample && row['采集点状态'] === '争议中'" class="badge badge-danger">
              采集点争议中
            </span>
            <span v-if="isResearch && column === '成果标题' && Array.isArray(row['争议母样编号']) && (row['争议母样编号'] as string[]).length"
                  class="badge badge-danger" data-testid="output-dispute-tag">
              有争议来源
            </span>
          </td>
          <td>{{ row.status }}</td>
          <td class="row-actions">
            <template v-for="action in meta.actions" :key="action">
              <button
                v-if="action !== '采集点更正' || (isSample && row['样本类型'] === '母样')"
                class="link"
                type="button"
                :data-testid="`action-${row.id}-${action}`"
                @click="runAction(action, row)"
              >
                {{ action }}
              </button>
            </template>
            <button v-if="isResearch" class="link" type="button"
                    :data-testid="`citation-${row.id}`" @click="openCitation(row)">
              引用详情
            </button>
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="meta.fields.length + 2" class="empty-state">
            暂无{{ meta.name }}数据，可先登记{{ meta.entity }}
          </td>
        </tr>
      </tbody>
    </table></div>

    <!-- 通用登记弹窗 -->
    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记{{ meta.entity }}</h3>
        <label v-for="field in meta.fields" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`"
                 :required="meta.fields.slice(0, 3).includes(field)" />
        </label>
        <div v-if="isResearch" class="create-evidence" data-testid="create-evidence">
          <span class="create-field-label">证据样本编号（从遗传样本检索列表选定分装件）</span>
          <textarea v-model="evidenceSampleText" data-testid="create-evidence-samples" rows="2"
                    placeholder="多个编号用逗号分隔，如 GENE-A01-01,GENE-A01-02"></textarea>
          <small class="muted">同一母样的多份分装都可填写，服务端按母样去重计数，并校验研究范围。</small>
          <p v-if="evidenceHint" class="danger-text">{{ evidenceHint }}</p>
        </div>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="creating">
            {{ creating ? '提交中…' : '确认登记' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 采集点更正弹窗 -->
    <div v-if="showCorrect" class="modal-backdrop" data-testid="correct-modal">
      <form class="modal" @submit.prevent="submitCorrect">
        <h3>母样采集点更正</h3>
        <p class="page-desc">
          母样 {{ correctTarget?.['样本编号'] }} 原采集点：
          {{ correctTarget?.['采集地点'] }}（{{ correctTarget?.['采集坐标'] || '无坐标' }}），
          原记录来自本人现场登记。
        </p>
        <label class="create-field">
          <span>新采集地点</span>
          <input v-model="correctForm.新采集地点" data-testid="correct-place" required placeholder="如 A区边界附近山脊" />
        </label>
        <label class="create-field">
          <span>新采集坐标（回传设备）</span>
          <input v-model="correctForm.新采集坐标" data-testid="correct-coord" required placeholder="经度,纬度" />
        </label>
        <label class="create-field">
          <span>数据来源</span>
          <input v-model="correctForm.数据来源" data-testid="correct-source" />
        </label>
        <p class="danger-text">提交后若尚未确认现场登记与设备回传为同一地点，母样进入「争议中」，相关成果不可标记发表。</p>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCorrect = false">取消</button>
          <button class="btn primary" data-testid="submit-correct" type="submit" :disabled="creating">提交更正</button>
        </div>
      </form>
    </div>

    <!-- 引用详情弹窗 -->
    <div v-if="citation" class="modal-backdrop" data-testid="citation-modal">
      <div class="modal modal-wide">
        <h3>引用详情 · {{ citation.成果标题 }}</h3>
        <dl class="citation-meta">
          <dt>研究主题</dt><dd>{{ citation.研究主题 || '—' }}</dd>
          <dt>作者团队</dt><dd>{{ citation.作者团队 || '—' }}</dd>
          <dt>发表渠道 / 年份</dt><dd>{{ citation.发表渠道 || '—' }} / {{ citation.发表年份 || '—' }}</dd>
          <dt>研究范围</dt><dd>{{ citation.研究范围 || '—' }}</dd>
          <dt>母样证据数量</dt><dd>{{ citation.母样证据数量 }}（分装 {{ citation.分装件数量 }} 件）</dd>
        </dl>
        <div v-if="citation.证据明细.length" class="table-scroll">
          <table class="data-table">
            <thead>
              <tr><th>母样编号</th><th>来源个体</th><th>分装编号</th><th>登记时采集地点</th><th>当前采集地点</th><th>采集点状态</th><th>更正记录</th></tr>
            </thead>
            <tbody>
              <tr v-for="item in citation.证据明细" :key="item.母样编号"
                  :class="{ 'disputed-row': item.采集点状态 === '争议中' }">
                <td>{{ item.母样编号 }}</td>
                <td>{{ item.来源个体 }}</td>
                <td>{{ item.分装编号.join('、') }}</td>
                <td>{{ item.登记时采集地点 }}</td>
                <td>{{ item.当前采集地点 }}<small class="muted">{{ item.当前采集坐标 }}</small></td>
                <td><span :class="['badge', item.采集点状态 === '争议中' ? 'badge-danger' : 'badge-ok']">{{ item.采集点状态 }}</span></td>
                <td>{{ item.更正历史.length }} 条</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="muted">旧成果未留存具体样本编号，研究主题与发表信息按历史档案保留可读。</p>
        <div class="page-actions">
          <button class="btn primary" type="button" @click="citation = null">关闭</button>
        </div>
      </div>
    </div>

    <footer class="page-foot">
      <span>共 {{ total }} 条{{ meta.name }}记录</span>
      <span v-if="errorMessage" class="error-text">{{ errorMessage }}</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import {
  createEntry,
  downloadEntries,
  listEntries,
  loadCitation,
  loadEvidence,
  moduleMeta,
  runAction as applyAction,
} from '@/api/backend-service'
import type {
  ActionResult,
  CitationDetail,
  EntryRow,
  EvidenceGroup,
  EvidenceList,
} from '@/data/types'

const props = defineProps<{ moduleKey: string }>()
const meta = moduleMeta(props.moduleKey)
const isSample = props.moduleKey === 'genetic_sample'
const isResearch = props.moduleKey === 'research_output'

const rows = ref<EntryRow[]>([])
const total = ref(0)
const errorMessage = ref('')
const filters = ref<Record<string, string>>({})
const customFilterFields: Record<string, string[]> = {
  genetic_sample: ['来源个体', '采集日期', '采集地点', '所属区域'],
  research_output: ['成果标题', '研究主题', '研究范围'],
}
const filterFields = customFilterFields[props.moduleKey] ?? meta.fields.slice(0, 3)
const showCreate = ref(false)
const creating = ref(false)
const createValues = ref<Record<string, string>>({})
const evidenceSampleText = ref('')
const evidenceHint = ref('')

// 成果证据清单状态
const evidence = ref<EvidenceList>({ items: [], total: 0, research_scope: '', disputed_mother_codes: [] })
const evidenceFilters = ref<Record<string, string>>({
  source_individual: '', collect_date: '', collect_place: '', region: '', research_scope: '',
})
const selectedAliquots = ref<string[]>([])

// 采集点更正 / 引用详情弹窗
const showCorrect = ref(false)
const correctTarget = ref<EntryRow | null>(null)
const correctForm = ref({ 新采集地点: '', 新采集坐标: '', 数据来源: '回传设备' })
const citation = ref<CitationDetail | null>(null)

const stats = computed(() => {
  const cards = [
    { label: meta.metrics[0], value: total.value },
    isResearch
      ? {
          label: meta.metrics[1],
          value: rows.value.filter((row) => ['已发表', '已引用'].includes(String(row.status))).length,
        }
      : { label: meta.metrics[1], value: rows.value.filter((row) => row.status === meta.statuses[1]).length },
  ]
  if (isSample) {
    cards.push({
      label: meta.metrics[2],
      value: new Set(
        rows.value.filter((row) => row['采集点状态'] === '争议中').map((row) => String(row['样本编号'])),
      ).size,
    })
  } else if (isResearch) {
    cards.push({
      label: meta.metrics[2],
      value: rows.value.filter((row) => Array.isArray(row['争议母样编号'])
        && (row['争议母样编号'] as string[]).length > 0).length,
    })
  } else {
    cards.push({
      label: meta.metrics[2],
      value: rows.value.filter((row) => row.status === (meta.statuses.includes('已确认') ? '已确认' : meta.statuses[meta.statuses.length - 1])).length,
    })
  }
  return cards
})
const statusSummary = computed(() =>
  meta.statuses.map((status) => ({
    status,
    count: rows.value.filter((row) => String(row.status) === status).length,
  })),
)

const selectedGroups = computed<EvidenceGroup[]>(() =>
  evidence.value.items.filter((group) =>
    group.分装件.some((aliquot) => selectedAliquots.value.includes(aliquot.样本编号))),
)
const selectedMotherCount = computed(() => new Set(selectedGroups.value.map((group) => group.母样编号)).size)
const selectedDisputed = computed(() =>
  selectedGroups.value.filter((group) => group.采集点有争议).map((group) => group.母样编号))

function displayCell(row: EntryRow, column: string): string {
  const value = row[column]
  if (Array.isArray(value)) return value.join('、')
  if (value === null || value === undefined || value === '') return '—'
  return String(value)
}

function resetFilters() {
  filters.value = {}
  void reload()
}

async function exportRows() {
  errorMessage.value = ''
  try {
    await downloadEntries(meta.key, filters.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '导出失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(meta.fields.map((field) => [field, '']))
  evidenceSampleText.value = ''
  evidenceHint.value = ''
  errorMessage.value = ''
  showCreate.value = true
}

function prefillCreateFromEvidence() {
  const scope = evidenceFilters.value.research_scope.trim()
  openCreate()
  evidenceSampleText.value = selectedAliquots.value.join(',')
  if (scope) createValues.value['研究范围'] = scope
  evidenceHint.value = selectedDisputed.value.length
    ? `选中母样 ${selectedDisputed.value.join('、')} 采集点异议未结：可登记为有争议来源稿件，后续不能直接发表。`
    : '选中母样均在研究范围内且无未结异议，登记后可直接标记发表。'
}

async function submitCreate() {
  creating.value = true
  errorMessage.value = ''
  try {
    const payload: Record<string, unknown> = { ...createValues.value }
    if (isResearch) {
      payload['证据样本编号'] = evidenceSampleText.value
        .split(',').map((code) => code.trim()).filter(Boolean)
    }
    const result: ActionResult = await createEntry(meta.key, payload)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    await reload()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '登记失败'
  } finally {
    creating.value = false
  }
}

async function reloadEvidence() {
  errorMessage.value = ''
  try {
    evidence.value = await loadEvidence(evidenceFilters.value)
    const valid = new Set(evidence.value.items.flatMap((group) =>
      group.在研究范围内 ? group.分装件.map((aliquot) => aliquot.样本编号) : []))
    selectedAliquots.value = selectedAliquots.value.filter((code) => valid.has(code))
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '证据清单读取失败'
  }
}

function resetEvidence() {
  evidenceFilters.value = {
    source_individual: '', collect_date: '', collect_place: '', region: '', research_scope: '',
  }
  selectedAliquots.value = []
  void reloadEvidence()
}

function openCorrect(row: EntryRow) {
  correctTarget.value = row
  correctForm.value = { 新采集地点: '', 新采集坐标: '', 数据来源: '回传设备' }
  showCorrect.value = true
}

async function submitCorrect() {
  if (!correctTarget.value) return
  creating.value = true
  errorMessage.value = ''
  try {
    const result = await applyAction(meta.key, Number(correctTarget.value.id), '采集点更正', { ...correctForm.value })
    if (!result.ok) throw new Error(result.message)
    showCorrect.value = false
    await reload()
    if (isResearch) await reloadEvidence()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '采集点更正失败'
  } finally {
    creating.value = false
  }
}

async function openCitation(row: EntryRow) {
  errorMessage.value = ''
  try {
    citation.value = await loadCitation(Number(row.id))
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '引用详情读取失败'
  }
}

async function runAction(action: string, row: EntryRow) {
  errorMessage.value = ''
  try {
    if (action === '采集点更正') {
      openCorrect(row)
      return
    }
    const result = await applyAction(meta.key, Number(row.id), action)
    if (!result.ok) throw new Error(result.message)
    await reload()
    if (isResearch) await reloadEvidence()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  }
}

let requestNumber = 0
async function reload() {
  const current = ++requestNumber
  errorMessage.value = ''
  try {
    const payload = await listEntries(meta.key, filters.value)
    if (current !== requestNumber) return
    rows.value = payload.items
    total.value = payload.total
  } catch (error) {
    if (current === requestNumber) errorMessage.value = error instanceof Error ? error.message : '业务列表读取失败'
  }
}

onMounted(() => {
  void reload()
  if (isResearch) void reloadEvidence()
})
</script>
