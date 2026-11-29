/** 工作台的记录、分页结果与操作回执。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean | unknown[] | Record<string, unknown>
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  hold?: { action: string; source: string; match_field: string; source_status: string; message: string } | null
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
  entry?: EntryRow | null
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

/** 成果证据清单：分装件条目。 */
export type EvidenceAliquot = {
  样本编号: string
  样本类型: string
  样本状态: string
}

/** 成果证据清单：按母样分组的证据。 */
export type EvidenceGroup = {
  母样编号: string
  来源个体: string
  采集地点: string
  所属区域: string
  采集日期: string
  采集坐标: string
  采集点状态: string
  异议说明: string
  分装件: EvidenceAliquot[]
  在研究范围内: boolean
  可挂接: boolean
  采集点有争议: boolean
}

export type EvidenceList = {
  items: EvidenceGroup[]
  total: number
  research_scope: string
  disputed_mother_codes: string[]
}

/** 成果引用详情里的单个母样证据。 */
export type CitationEvidence = {
  母样编号: string
  来源个体: string
  分装编号: string[]
  登记时采集地点: string
  当前采集地点: string
  当前所属区域: string
  当前采集坐标: string
  采集点状态: string
  异议说明: string
  更正历史: {
    原采集地点: string
    原采集坐标: string
    新采集地点: string
    新采集坐标: string
    数据来源: string
    登记来源: string
  }[]
}

export type CitationDetail = {
  成果标题: string
  研究主题: string
  作者团队: string
  发表渠道: string
  发表年份: string
  研究范围: string
  母样证据数量: number
  分装件数量: number
  证据明细: CitationEvidence[]
}
