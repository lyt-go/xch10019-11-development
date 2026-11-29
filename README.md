# 野生动物追踪与研究系统

生态学家、野外考察队员和数据分析师共同追踪野生动物活动轨迹，记录行为观测数据，分析种群迁徙规律后按研究周期汇总报告。

界面使用 Vue 3 + Vite + TypeScript，服务使用 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 物种登记 | `species_register` | 物种档案 | 物种名称、保护等级、分布区域 |
| 追踪设备 | `tracking_device` | 设备档案 | 设备编号、设备类型、佩戴对象 |
| 位置记录 | `location_record` | 位置数据 | 设备编号、经纬度、海拔高度 |
| 行为观测 | `behavior_observe` | 观测记录 | 观测对象、行为类型、起止时间 |
| 栖息地调查 | `habitat_survey` | 调查数据 | 调查区域、植被类型、水源距离 |
| 种群普查 | `population_census` | 普查记录 | 普查区域、目标物种、调查方法 |
| 迁徙路线 | `migration_track` | 迁徙路径 | 追踪个体、起点区域、途经区域 |
| 救护记录 | `rescue_record` | 救护档案 | 救护对象、发现地点、伤病情況 |
| 遗传样本 | `genetic_sample` | 样本档案 | 样本编号、母样编号、来源个体、样本类型（母样/分装件）、采集地点、所属区域、采集日期、采集点状态 |
| 巡护记录 | `patrol_record` | 巡护日志 | 巡护路线、巡护人员、发现情况 |
| 影像档案 | `photo_archive` | 影像记录 | 拍摄对象、拍摄地点、影像类型 |
| 研究成果 | `research_output` | 研究产出 | 成果标题、研究主题、作者团队、研究范围、证据清单（母样去重计数）、争议母样编号 |
| 威胁评估 | `threat_assessment` | 评估报告 | 评估对象、威胁类别、威胁程度 |
| 装备管理 | `equipment_mgmt` | 装备档案 | 装备名称、装备类型、购入日期 |
| 公众宣教 | `public_education` | 宣教资料 | 资料名称、宣教主题、目标受众 |
| 合作项目 | `cooperation_project` | 项目档案 | 项目名称、合作机构、项目周期 |
| 数据分析 | `data_analysis` | 分析记录 | 分析主题、数据来源、分析方法 |
| 年度总结 | `annual_summary` | 总结报告 | 报告年份、覆盖物种、主要发现 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 各模块的校验和状态流转位于对应的服务文件中。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

## 成果证据清单与采集点争议

研究成果不再脱离样本档案单独登记，作者先在「成果证据清单」确认采样证据：

- `GET /api/research_output/evidence` 按来源个体、采集日期、采集地点、区域追溯样本档案，
  按母样分组返回；同名个体按采集地点/区域分开，分装件继承母样采集点。
- 样本分**母样**与**分装件**：分装件必须挂已存在的母样编号，采集地点、区域、坐标与
  采集点状态均从母样继承。同一母样的两份分装都能被查到，但成果的母样证据数量按母样
  编号去重只算一次，服务端同时关联实际母样数量与分装编号。
- 登记成果（`POST /api/research_output`）通过 `证据样本编号` 挂接分装件，只能挂接
  已声明 `研究范围` 内的样本，范围外或不存在的编号会被拒绝。
- 母样动作 `采集点更正` 记录「本人现场登记」旧地点与「回传设备」新坐标；未确认二者
  为同一地点前母样进入 `争议中`，更正历史完整保留追查关系。档案员可用
  `确认同一地点` 解除异议。
- 争议来源的稿件**允许确认登记**并保留追查关系，但 `标记发表` 被门禁拦截；
  确认可用于发表的母样必须落在项目声明区域内且无未结异议。
- `GET /api/research_output/{id}/citation` 是发表后的引用详情，逐项核对每个母样
  登记时与当前的采集地点、坐标、争议状态和更正历史。
- 没有具体样本编号的旧成果不补证据门禁，研究主题与发表信息继续可读。
- 成果登记与采集点更正都走 SQLite `BEGIN IMMEDIATE` 写事务，两窗口并发触发时由
  数据库写锁串行化，不会出现锁异常或证据/更正历史丢失。
