"""遗传样本领域服务。

样本分两类：
- 母样（样本类型=母样）：持有采集地点、区域、坐标与采集点争议状态；
- 分装件（样本类型=分装件）：通过「母样编号」挂在母样下，自身不保存采集点，
  查询时从母样继承地点、区域、坐标与争议状态。

同一原始样本的多份分装都能被检索到，但成果证据按母样编号去重计数。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store


class GeneticSampleService(BaseModuleService):
    MODULE = "genetic_sample"
    ENTITY = "样本档案"
    OPERATION_TERM = "登记样本"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "样本编号", "母样编号", "来源个体", "样本类型", "采集地点", "所属区域",
        "采集日期", "采集方法", "保存条件", "采集人", "备注说明",
    ]
    REQUIRED_FIELDS = ["样本编号", "来源个体", "样本类型", "采集地点", "所属区域", "采集日期"]
    STATUS_ORDER = ["待采集", "已采集", "已入库", "已送检"]
    ACTION_RULES = {
        "登记样本": "已采集",
        "样本入库": "已入库",
        "送检分析": "已送检",
        "确认同一地点": "已入库",
    }
    NEGATIVE_ACTIONS = []

    # ---------- 母样 / 分装件解析 ----------

    def mother_rows(self) -> list[dict[str, Any]]:
        return [row for row in store.rows(self.MODULE) if row.get("样本类型") == "母样"]

    def find_mother(self, mother_code: str) -> dict[str, Any] | None:
        return next(
            (row for row in self.mother_rows() if row.get("样本编号") == mother_code),
            None,
        )

    def aliquots_of(self, mother_code: str) -> list[dict[str, Any]]:
        return [
            row for row in store.rows(self.MODULE)
            if row.get("样本类型") == "分装件" and row.get("母样编号") == mother_code
        ]

    def decorate(self, row: dict[str, Any]) -> dict[str, Any]:
        """补全派生字段：分装件继承母样的采集点、区域、坐标和争议状态。"""
        view = dict(row)
        if view.get("样本类型") == "分装件":
            mother = self.find_mother(view.get("母样编号", ""))
            if mother is not None:
                view.setdefault("母样编号", mother.get("样本编号"))
                view["采集地点"] = mother.get("采集地点", "")
                view["所属区域"] = mother.get("所属区域", "")
                view["采集坐标"] = mother.get("采集坐标", "")
                view["采集点状态"] = mother.get("采集点状态", "正常")
                view["异议说明"] = mother.get("异议说明", "")
                view["更正历史"] = mother.get("更正历史", [])
        view.setdefault("采集坐标", "")
        view.setdefault("采集点状态", "正常")
        view.setdefault("异议说明", "")
        view.setdefault("更正历史", [])
        return view

    def list_entries(self, *, filters=None, keyword=None, status=None, page=1, size=20):
        rows, total = super().list_entries(
            filters=filters, keyword=keyword, status=status, page=page, size=size)
        return [self.decorate(row) for row in rows], total

    def get_entry(self, entry_id: int):
        entry = super().get_entry(entry_id)
        return self.decorate(entry) if entry else None

    # ---------- 登记 ----------

    def _create_entry(self, values):
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing
        rows = store.rows(self.MODULE)
        sample_type = str(values.get("样本类型") or "").strip()
        sample_code = str(values.get("样本编号") or "").strip()
        if any(row.get("样本编号") == sample_code for row in rows):
            return None, ["样本编号"]
        entry: dict[str, Any] = {
            "id": max((int(row.get("id", 0)) for row in rows), default=0) + 1,
        }
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        if sample_type == "分装件":
            mother = self.find_mother(str(values.get("母样编号") or "").strip())
            if mother is None:
                return None, ["母样编号"]
            # 分装件不单独持有采集点，统一继承母样，避免两份数据不一致。
            entry["采集地点"] = mother.get("采集地点", "")
            entry["所属区域"] = mother.get("所属区域", "")
            entry["采集坐标"] = mother.get("采集坐标", "")
        else:
            entry["样本类型"] = sample_type or "母样"
            entry["采集坐标"] = values.get("采集坐标", "")
        entry["采集点状态"] = "正常"
        entry["异议说明"] = ""
        entry["更正历史"] = []
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        rows.append(entry)
        return entry, []

    # ---------- 动作：采集点更正 / 异议处理 ----------

    def run_action(self, entry_id: int, action: str, values: dict[str, Any] | None = None):
        with store.edit(self.MODULE):
            return self._run_action(entry_id, action, values or {})

    def _run_action(self, entry_id: int, action: str, values: dict[str, Any]):
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"

        if action == "采集点更正":
            return self._correct_location(entry, values)
        if action == "确认同一地点":
            return self._confirm_same_place(entry)

        return super()._run_action(entry_id, action)

    def _correct_location(self, entry: dict[str, Any], values: dict[str, Any]):
        if entry.get("样本类型") != "母样":
            return None, "只有母样可以发起采集点更正，分装件的采集点随母样同步"
        new_place = str(values.get("新采集地点") or "").strip()
        new_coord = str(values.get("新采集坐标") or "").strip()
        if not new_place or not new_coord:
            return None, "采集点更正需要填写新采集地点和新采集坐标"
        history = entry.setdefault("更正历史", [])
        history.append({
            "原采集地点": entry.get("采集地点", ""),
            "原采集坐标": entry.get("采集坐标", ""),
            "新采集地点": new_place,
            "新采集坐标": new_coord,
            "数据来源": str(values.get("数据来源") or "回传设备"),
            "登记来源": "本人现场登记",
        })
        # 现场登记与设备回传尚未确认指向同一地点：保留追查关系，挂起异议。
        entry["采集地点"] = new_place
        entry["采集坐标"] = new_coord
        entry["采集点状态"] = "争议中"
        entry["异议说明"] = (
            "现场登记地点与回传设备坐标是否为同一地点尚未确认，"
            "更正已挂起，争议期间相关成果不可标记发表"
        )
        entry["abnormal"] = True
        return entry, "采集点更正已登记为争议记录，等待确认是否同一地点"

    def _confirm_same_place(self, entry: dict[str, Any]):
        if entry.get("样本类型") != "母样":
            return None, "只有母样可以确认采集点"
        if entry.get("采集点状态") != "争议中":
            return None, "该母样没有待处理的采集点异议"
        entry["采集点状态"] = "已确认"
        entry["异议说明"] = "已确认现场登记与设备回传指向同一地点，异议解除"
        entry["abnormal"] = False
        return entry, "采集点异议已解除，母样恢复可用于发表"

    # ---------- 成果证据检索 ----------

    def evidence_candidates(
        self,
        *,
        source_individual: str | None = None,
        collect_date: str | None = None,
        collect_place: str | None = None,
        region: str | None = None,
    ) -> list[dict[str, Any]]:
        """供成果证据清单检索：母样与分装件均可命中，分装件继承母样采集点。"""
        rows = [self.decorate(row) for row in store.rows(self.MODULE)]
        if source_individual:
            key = source_individual.casefold()
            rows = [r for r in rows if key in str(r.get("来源个体", "")).casefold()]
        if collect_date:
            rows = [r for r in rows if str(r.get("采集日期", "")) == collect_date]
        if collect_place:
            key = collect_place.casefold()
            rows = [r for r in rows if key in str(r.get("采集地点", "")).casefold()]
        if region:
            key = region.casefold()
            rows = [r for r in rows if key in str(r.get("所属区域", "")).casefold()]
        return rows
