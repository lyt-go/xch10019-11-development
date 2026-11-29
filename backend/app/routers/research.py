"""研究成果专用接口：成果证据清单检索与发表后的引用详情核对。

固定路径必须在通用资源路由 /api/{module} 之前注册，否则会被动态路径抢先匹配。
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from app.services.research_output import ResearchOutputService

router = APIRouter(prefix="/api/research_output", tags=["研究成果证据"])

service = ResearchOutputService()


@router.get("/evidence")
def evidence_list(
    source_individual: str | None = Query(default=None),
    collect_date: str | None = Query(default=None),
    collect_place: str | None = Query(default=None),
    region: str | None = Query(default=None),
    research_scope: str | None = Query(default=None),
) -> dict[str, Any]:
    """成果证据清单：按来源个体、采集日期、采集地点追溯样本档案，按母样分组。"""
    return service.evidence_list(
        source_individual=source_individual,
        collect_date=collect_date,
        collect_place=collect_place,
        region=region,
        research_scope=research_scope,
    )


@router.get("/{entry_id}/citation")
def citation_detail(entry_id: int) -> dict[str, Any]:
    """引用详情：发表后仍可逐项核对每个母样当前的采集地点与争议状态。"""
    detail = service.citation_detail(entry_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"研究产出 {entry_id} 不存在或已归档")
    return detail
