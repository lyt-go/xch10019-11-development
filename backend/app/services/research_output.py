"""研究成果领域服务。

作者通过「成果证据清单」从遗传样本里检索分装件并确认采样证据，再登记成果：
- 成果只能挂接已声明研究范围（区域）内的样本，范围外样本在登记时被拒绝；
- 同一母样的多份分装可同时挂接，母样证据数量按母样编号去重只算一次；
- 母样采集点存在未结异议时，成果可以登记，但不能标记发表；
- 旧成果没有具体样本编号时，研究主题与发表信息继续可读，不强制补证据。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.services.genetic_sample import GeneticSampleService
from app.store import store


class ResearchOutputService(BaseModuleService):
    MODULE = "research_output"
    ENTITY = "研究产出"
    OPERATION_TERM = "确认登记"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "成果标题", "研究主题", "作者团队", "发表渠道", "发表年份",
        "引用次数", "登记人", "研究范围", "备注说明",
    ]
    REQUIRED_FIELDS = ["成果标题", "研究主题", "作者团队", "研究范围"]
    STATUS_ORDER = ["待登记", "已登记", "已发表", "已引用"]
    ACTION_RULES = {"确认登记": "已登记", "标记发表": "已发表", "记录引用": "已引用"}
    NEGATIVE_ACTIONS = []

    def __init__(self) -> None:
        self.samples = GeneticSampleService()

    # ---------- 证据清单 ----------

    def evidence_list(
        self,
        *,
        source_individual: str | None = None,
        collect_date: str | None = None,
        collect_place: str | None = None,
        region: str | None = None,
        research_scope: str | None = None,
    ) -> dict[str, Any]:
        """返回可挂接的证据清单，按母样分组并标注范围与争议状态。"""
        candidates = self.samples.evidence_candidates(
            source_individual=source_individual,
            collect_date=collect_date,
            collect_place=collect_place,
            region=region,
        )
        groups: dict[str, dict[str, Any]] = {}
        for row in candidates:
            mother_code = (
                row.get("母样编号") if row.get("样本类型") == "分装件" else row.get("样本编号")
            )
            group = groups.setdefault(mother_code, {
                "母样编号": mother_code,
                "来源个体": row.get("来源个体", ""),
                "采集地点": row.get("采集地点", ""),
                "所属区域": row.get("所属区域", ""),
                "采集日期": row.get("采集日期", ""),
                "采集坐标": row.get("采集坐标", ""),
                "采集点状态": row.get("采集点状态", "正常"),
                "异议说明": row.get("异议说明", ""),
                "分装件": [],
            })
            if row.get("样本类型") == "分装件":
                group["分装件"].append({
                    "样本编号": row.get("样本编号"),
                    "样本类型": row.get("样本类型"),
                    "样本状态": row.get("status"),
                })
        scope_key = (research_scope or "").casefold()
        items = []
        for group in groups.values():
            in_scope = (
                not scope_key
                or scope_key in str(group["所属区域"]).casefold()
            )
            group["在研究范围内"] = in_scope
            group["可挂接"] = in_scope
            group["采集点有争议"] = group["采集点状态"] == "争议中"
            items.append(group)
        items.sort(key=lambda g: str(g["母样编号"]))
        return {
            "items": items,
            "total": len(items),
            "research_scope": research_scope or "",
            "disputed_mother_codes": [g["母样编号"] for g in items if g["采集点有争议"]],
        }

    def _resolve_evidence(self, sample_codes: list[str], research_scope: str):
        """把作者选定的分装（或母样）编号解析成母样证据，做范围与去重校验。"""
        rows = store.rows(self.samples.MODULE)
        by_code = {row.get("样本编号"): row for row in rows}
        mothers: dict[str, dict[str, Any]] = {}
        aliquot_codes: list[str] = []
        out_of_scope: list[str] = []
        unknown: list[str] = []
        for raw in sample_codes:
            code = str(raw or "").strip()
            if not code:
                continue
            row = by_code.get(code)
            if row is None:
                unknown.append(code)
                continue
            aliquot_codes.append(code)
            mother_code = (
                row.get("母样编号") if row.get("样本类型") == "分装件" else row.get("样本编号")
            )
            mother = self.samples.find_mother(mother_code)
            if mother is None:
                unknown.append(code)
                continue
            decorated = self.samples.decorate(mother)
            if research_scope.casefold() not in str(decorated.get("所属区域", "")).casefold():
                out_of_scope.append(code)
                continue
            mothers.setdefault(mother_code, {
                "母样编号": mother_code,
                "来源个体": decorated.get("来源个体", ""),
                "采集地点": decorated.get("采集地点", ""),
                "所属区域": decorated.get("所属区域", ""),
                "采集日期": decorated.get("采集日期", ""),
                "采集坐标": decorated.get("采集坐标", ""),
                "采集点状态": decorated.get("采集点状态", "正常"),
                "异议说明": decorated.get("异议说明", ""),
                "分装编号": [],
            })
            mothers[mother_code]["分装编号"].append(code)
        return mothers, aliquot_codes, out_of_scope, unknown

    # ---------- 登记 ----------

    def create_entry(self, values: dict[str, Any]):
        with store.edit(self.MODULE):
            return self._create_entry(values)

    def _create_entry(self, values: dict[str, Any]):
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing
        research_scope = str(values.get("研究范围") or "").strip()
        sample_codes = values.get("证据样本编号") or []
        if isinstance(sample_codes, str):
            sample_codes = [part.strip() for part in sample_codes.split(",") if part.strip()]
        if not sample_codes:
            return None, ["证据样本编号"]

        mothers, aliquot_codes, out_of_scope, unknown = self._resolve_evidence(
            sample_codes, research_scope)
        if unknown:
            return None, [f"证据样本编号（不存在：{'、'.join(unknown)}）"]
        if out_of_scope:
            return None, [
                f"证据样本编号（以下样本不在已声明研究范围「{research_scope}」内，不可挂接："
                f"{'、'.join(out_of_scope)}）"
            ]
        if not mothers:
            return None, ["证据样本编号（研究范围内没有可挂接的样本）"]

        rows = store.rows(self.MODULE)
        entry: dict[str, Any] = {
            "id": max((int(row.get("id", 0)) for row in rows), default=0) + 1,
        }
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        evidence = list(mothers.values())
        disputed = [item["母样编号"] for item in evidence if item["采集点状态"] == "争议中"]
        entry["证据样本编号"] = sorted(set(aliquot_codes))
        entry["证据清单"] = evidence
        entry["母样证据数量"] = len(evidence)
        entry["分装件数量"] = len(entry["证据样本编号"])
        entry["争议母样编号"] = disputed
        entry["登记时可发表"] = not disputed
        entry["发表结论"] = (
            "全部母样采集点均在研究范围内且无未结异议，登记后可直接标记发表"
            if not disputed
            else "存在采集点异议未结的母样，可先登记为有争议来源稿件，异议解除前不可发表"
        )
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = bool(disputed)
        rows.append(entry)
        return entry, []

    # ---------- 动作门禁 ----------

    def _run_action(self, entry_id: int, action: str, values: dict[str, Any] | None = None):
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"

        # 有争议来源的稿件允许确认登记并保留追查关系；只有发表受门禁约束。
        if action == "标记发表":
            gate = self._publication_gate(entry)
            if gate is not None:
                return None, gate
        result_entry, message = super()._run_action(entry_id, action, values)
        # 动作后按母样实时状态刷新争议快照，让列表标记与证据清单一致。
        if result_entry is not None and result_entry.get("证据清单"):
            disputed = self._live_disputed_mothers(result_entry)
            result_entry["争议母样编号"] = disputed
            result_entry["登记时可发表"] = not disputed
            result_entry["abnormal"] = bool(disputed)
        return result_entry, message

    def _live_disputed_mothers(self, entry: dict[str, Any]) -> list[str]:
        disputed: list[str] = []
        for item in entry.get("证据清单", []):
            mother = self.samples.find_mother(item["母样编号"])
            if mother is not None and self.samples.decorate(mother).get("采集点状态") == "争议中":
                disputed.append(item["母样编号"])
        return disputed

    def _publication_gate(self, entry: dict[str, Any]) -> str | None:
        """重新读取母样实时状态：异议解除后自动恢复可发表，新增异议会拦下发表。"""
        evidence = entry.get("证据清单")
        if not evidence:
            # 旧成果没有具体样本编号：研究主题与发表信息可读，不补证据门禁。
            return None
        research_scope = str(entry.get("研究范围") or "")
        disputed: list[str] = []
        outside: list[str] = []
        for item in evidence:
            mother = self.samples.find_mother(item["母样编号"])
            if mother is None:
                continue
            decorated = self.samples.decorate(mother)
            if research_scope.casefold() not in str(decorated.get("所属区域", "")).casefold():
                outside.append(item["母样编号"])
            if decorated.get("采集点状态") == "争议中":
                disputed.append(item["母样编号"])
        if outside:
            return (
                f"母样 {'、'.join(outside)} 已不在项目声明的研究范围「{research_scope}」内，"
                "确认可用于发表的母样必须落在声明区域内"
            )
        if disputed:
            return (
                f"母样 {'、'.join(disputed)} 的采集点异议尚未结案，"
                "本成果可保留追查关系并登记，但异议解除前不能标记发表"
            )
        return None

    def citation_detail(self, entry_id: int) -> dict[str, Any] | None:
        """发表后打开引用详情：仍可逐项核对采集地点与争议状态。"""
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None
        evidence = []
        for item in entry.get("证据清单", []):
            mother = self.samples.find_mother(item["母样编号"])
            live = self.samples.decorate(mother) if mother else {}
            evidence.append({
                "母样编号": item["母样编号"],
                "来源个体": item.get("来源个体", ""),
                "分装编号": item.get("分装编号", []),
                "登记时采集地点": item.get("采集地点", ""),
                "当前采集地点": live.get("采集地点", item.get("采集地点", "")),
                "当前所属区域": live.get("所属区域", item.get("所属区域", "")),
                "当前采集坐标": live.get("采集坐标", item.get("采集坐标", "")),
                "采集点状态": live.get("采集点状态", item.get("采集点状态", "正常")),
                "异议说明": live.get("异议说明", item.get("异议说明", "")),
                "更正历史": live.get("更正历史", []),
            })
        return {
            "成果标题": entry.get("成果标题"),
            "研究主题": entry.get("研究主题"),
            "作者团队": entry.get("作者团队"),
            "发表渠道": entry.get("发表渠道"),
            "发表年份": entry.get("发表年份"),
            "研究范围": entry.get("研究范围"),
            "母样证据数量": entry.get("母样证据数量", 0),
            "分装件数量": entry.get("分装件数量", 0),
            "证据明细": evidence,
        }
