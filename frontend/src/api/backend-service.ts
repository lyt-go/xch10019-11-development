import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type {
  ActionResult,
  CitationDetail,
  EntryRow,
  EvidenceList,
  OverviewResult,
  PageResult,
} from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, unknown>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
  values: Record<string, unknown> = {},
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action, values }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

/** 成果证据清单：按来源个体、采集日期、采集地点追溯样本，按母样分组返回。 */
export async function loadEvidence(
  filters: Record<string, string>,
): Promise<EvidenceList> {
  const query = new URLSearchParams(
    Object.fromEntries(Object.entries(filters).filter(([, value]) => value?.trim())),
  )
  const response = await request(`/api/research_output/evidence?${query}`)
  if (!response.ok) throw new Error('成果证据清单读取失败')
  return await response.json()
}

/** 发表后打开引用详情：逐项核对母样当前采集地点与争议状态。 */
export async function loadCitation(id: number): Promise<CitationDetail> {
  const response = await request(`/api/research_output/${id}/citation`)
  if (!response.ok) throw new Error('引用详情读取失败')
  return await response.json()
}
