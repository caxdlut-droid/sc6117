# SC6117 Group 03 · Startup Validator

帮早期创始人用**真实用户反馈**验证创业想法：先收集公开评论和帖子并做证据评分，再评估创始人是否适合做、扫描竞品，生成可追溯的验证报告并给出继续、转向或放弃的建议，最后生成客户落地页和路演网页。

> 规划和分工见 [`Startup_Validator_Project_Plan.md`](Startup_Validator_Project_Plan.md)。
> 四个文件夹合成**一个 agent、一个服务器**：
> - [`m1_m5/`](m1_m5/)：主程序。M1–M5 验证、报告、网页和接口，技术细节见 [`m1_m5/README.md`](m1_m5/README.md)
> - [`m9_m10/`](m9_m10/)：M9 落地页和 M10 路演页（Python 包），说明见 [`m9_m10/README.md`](m9_m10/README.md)
> - [`m6_m7/`](m6_m7/)：M6 市场规模和 M7 商业模式与定价（选做，Python 包），说明见 [`m6_m7/README.md`](m6_m7/README.md)
> - [`m11/`](m11/)：M11 继续 / 转向 / 放弃建议（Python 包 `sv11`，gpt-4.1-mini，冻结的提示词 v3），说明见 [`m11/README.md`](m11/README.md)
>
> `m1_m5` 通过本地路径依赖安装另外三个包，在同一个进程里调用：M9/M10 由 `/api/generations` 调用，M6/M7 由报告页的两个按钮调用（`/api/reports/{id}/market-size`、`/business-model`），M11 的路由（`/api/m11/*`，定义在 `m11/sv11/api.py`）直接挂在主程序上。`m11/app.py` 仍可单独运行，方便开发。

## 完成情况

| 层 | 模块 | 状态 | 代码 |
|---|---|---|---|
| 第一层：对话验证 | M1 创始人画像与想法：对话输入（追问、版本、修改），或上传创业计划书（PDF / Word / TXT / MD，每项附原文出处） | ✅ | `sv/m1_profile.py`、`sv/m1_idea.py`、`sv/m1_document.py` |
| | M2 痛点挖掘（HN、Reddit、Google Play、App Store、Product Hunt、文件导入；噪声过滤、抽取、引文校验、聚类、合并） | ✅ | `sv/m2_*.py` |
| | M2 自动采集：数据库不覆盖想法时，LLM 判断想法类型（App / B2B / 线下服务 / 硬件 / 平台）并给出搜索词，代码按类型选来源：HN、Google Play、App Store、Reddit（有 key 用官方接口，没有 key 用免费的 Reddit 公开归档：Arctic Shift，繁忙时改用 PullPush）、Stack Exchange、网页搜索（Tavily 免费额度或 DuckDuckGo，读论坛、Trustpilot 和普通网页的原文，搜索摘要不算证据）。最多 2 轮；不够就在报告注明“证据覆盖不足” | ✅ | `sv/m2_autocollect.py`、`sv/m2_web.py` |
| | M2 追问（agent 步骤）：第一轮分析后，LLM 读代码算好的证据摘要，提出最多 2 个待验证问题（人群、矛盾、付费、覆盖、时效），代码按问题定向采集、重跑分析，再只用该问题自己找到的已校验引文回答；找不到就写“未找到证据” | ✅ | `sv/m2_probe.py` |
| | M3 证据评分（频率、情绪、时效、付费；权重敏感性分析）；区分“用户本身的问题”和“对现有产品的抱怨”，前者排在前面，后者在报告里单列为竞品空白点 | ✅ | `sv/m3_score.py`、`sv/scoring.py` |
| | M4 创始人匹配（最精简 MVP、工时估算、0–4 分） | ✅ | `sv/m4_fit.py` |
| | M5 竞品扫描（价格须为页面原文、功能矩阵、空白点、相关性过滤） | ✅ | `sv/m5_competitors.py` |
| 第二层：用户决策 | 报告快照与 Markdown 下载、返回修改、确认想法、停在这里 | ✅ | `app.py`、`sv/sessions.py` |
| | M11 继续 / 转向 / 放弃建议（gpt-4.1-mini，3 次投票，引用必须在报告里；可用 `M11_ENABLED=0` 关闭） | ✅ | `m11/sv11/`，路由 `m11/sv11/api.py` |
| | 一键转向：M11 建议转向时，可编辑方向后一键生成新版本想法并重新验证，新报告附转向前后对比 | ✅ | `app.py`（`/api/sessions/{id}/pivot`）、`sv/m1_idea.py` |
| 体验 | 分析中实时显示已确认的痛点；同一搜索 24 小时内复用采集结果；中文想法先翻译成英文再匹配；报告页有两个版本并排对比、另存为 PDF、历史记录；电脑端（左侧步骤栏、报告右侧操作面板）和手机端（底部标签栏、每屏一个步骤）分别设计 | ✅ | `sv/pipeline.py`、`sv/m2_autocollect.py`、`sv/m1_idea.py`、`static/index.html` |
| | M7 商业模式与定价（选做）：从 M5 竞品原文价格算价格带，比较订阅、一次性、佣金、Freemium，结合 M3 付费信号推荐；单位经济（CAC、LTV、毛利）；与竞品基准做一致性检查 | ✅ | `m6_m7/m6_m7/pricing.py` |
| | M6 市场规模（选做）：自下而上（用户数 × 年价格）为主、自上而下交叉验证；TAM → SAM → SOM；数字来自统计局、世界银行、政府公开数据和报告，原文由代码校验，计算全部由 Python 完成，没有出处的数字标为“假设” | ✅ | `m6_m7/m6_m7/sizing.py` |
| | M8 | ⏸ 暂不做 | |
| 第三层：生成成果 | M9 客户落地页（编辑预览、报名入口） | ✅ | `m9_m10/m9_m10/landing.py` |
| | M10 浏览器路演页（6 页，翻页、全屏、查看出处） | ✅ | `m9_m10/m9_m10/pitch.py` |
| 接口与前端 | FastAPI 接口（规划第 3 节全部接口）和同源网页 | ✅ | `app.py`、`static/index.html` |
| 产品化基础 | 账号登录（邮箱 + 密码，可设邀请码）；每个用户独立的工作区数据库，互相看不到、互不影响；多个用户可以同时验证；服务器重启后中断的任务会标明原因；每人每天的 token、验证次数和 M11 次数上限 | ✅ | `m1_m5/sv/accounts.py`、`m1_m5/sv/workspaces.py`、`app.py` |
| 实网自检 | `run.py live-check`：每个数据源和模型各发一个真实请求，给出 PASS / FAIL / SKIP 和原因；`--full` 再完整验证一个示例想法 | ✅ | `m1_m5/sv/live_check.py` |
| 测试 | 离线测试，不需要 key 或网络（m1_m5 117 个、m6_m7 8 个、m9_m10 5 个、m11 22 个） | ✅ | `m1_m5/tests/`、`m6_m7/tests/`、`m9_m10/tests/`、`m11/tests/` |

核心原则：**LLM 只做抽取、归类和总结，不凭空生成事实。**
- 每条痛点都带来源链接和经代码校验的原文引文。
- 竞品价格必须是页面原文。
- 生成的页面里，每条事实都引用证据；价格和没有出处的数字标为"假设"。

## 快速开始

需要安装 Python 3.12 和 [uv](https://docs.astral.sh/uv/)。

```bash
cd m1_m5
uv sync
cp .env.example .env      # 在 .env 里填入 DEEPSEEK_API_KEY
```

运行网页应用：

```bash
uv run uvicorn app:create_app --factory --port 8000
```

打开 http://localhost:8000 ，先注册一个账号（每个账号的数据互相独立），再按三层流程使用。只在自己电脑上一个人用、不想登录，可以在 `.env` 里设 `SV_AUTH=0`（这时用的是命令行那个数据库，不要开放给别人）。数据库为空或证据不覆盖你的想法时，点 Validate 会先自动采集（进度条显示采集轮次和各来源数量），再分析。第一步可以对话回答，也可以直接上传创业计划书（PDF、Word、TXT、Markdown），缺的信息会再追问。接口文档在 http://localhost:8000/docs 。

在自己电脑上检查每个真实数据源能不能用（测试都是离线的，查不出网络问题）：

```bash
uv run python run.py live-check          # 每个来源发一个小请求，几乎不花钱
uv run python run.py live-check --full   # 再用临时数据库完整验证一个示例想法（会用 DeepSeek token）
```

部署到服务器时，key 放在平台的密钥 / 环境变量里，不要放文件；开 HTTPS 并设 `SV_SECURE_COOKIES=1`；`data/` 放在持久磁盘上。详见 [`m1_m5/README.md`](m1_m5/README.md) 的 "Web app and API" 一节。

只跑测试（不需要 key）：

```bash
uv run python -m unittest discover -s tests -v
```

M6 / M7、M9 / M10 和 M11 的测试分别在 `m6_m7/`、`m9_m10/`、`m11/` 里运行（`uv run python -m unittest discover -s tests`）。

M11 需要 OpenAI key：在 `m1_m5/.env` 里加 `OPENAI_API_KEY=...`（不要提交）。没有 key 时建议按钮显示“暂不可用”，其他功能照常。

命令行逐步运行（采集 → 抽取 → 聚类 → 评分 → 匹配 → 竞品 → 报告）：见 [`m1_m5/README.md`](m1_m5/README.md) 的 "Run" 一节，或者在仓库根目录运行 `uv run --project m1_m5 python main.py --help`。

第一次运行会下载本地向量模型 BGE（约 70 MB）。所有 LLM 调用都缓存在 `m1_m5/data/sv.db`，重跑不再花钱。

## 示例结果（真实数据）

984 条公开帖子和评论：Hacker News，以及 Splitwise、Tricount、Settle Up 的应用商店评论。模型为 DeepSeek `deepseek-chat`。**创始人画像是演示数据。**

| 文件 | 内容 |
|---|---|
| [`m1_m5/examples/web_demo/report.md`](m1_m5/examples/web_demo/report.md) | 通过网页应用生成的完整验证报告 |
| [`m1_m5/examples/web_demo/landing.html`](m1_m5/examples/web_demo/landing.html) | M9 落地页（下载后用浏览器打开） |
| [`m1_m5/examples/web_demo/pitch.html`](m1_m5/examples/web_demo/pitch.html) | M10 路演页（方向键翻页，按 f 全屏） |
| [`m1_m5/examples/web_demo/generated.json`](m1_m5/examples/web_demo/generated.json) | M11 建议和 M9 / M10 的结构化内容 |
| [`m1_m5/examples/report_ntu_shared_bills_2026-12-01.md`](m1_m5/examples/report_ntu_shared_bills_2026-12-01.md) | 命令行一键验证的报告（1,177 条数据） |
| [`m1_m5/examples/report_bill_splitting_demo.md`](m1_m5/examples/report_bill_splitting_demo.md) | 早期版本（只有 M1–M5）的报告 |

结论摘要：
- 最强的痛点是"核心功能被付费订阅或免费版额度限制"，185 位独立作者，覆盖 3 个平台。
- 反证：185 位作者中有 143 位没有任何付费信号，而方案是一个没有收入模式的免费应用。

## 给队友：交接说明

- **M9 / M10（B 席）：** 代码独立在 `m9_m10/`，可以单独开发和测试（`cd m9_m10 && uv sync && uv run python -m unittest discover -s tests`）。
- **前端（A、B 席）：** `static/index.html` 是一个能用的完整流程，可以作为参考，或直接替换成 Vue。接口清单见 `m1_m5/README.md` 的 "Web app and API" 一节。
- **后端（C 席）：** 接口在 `app.py`，会话、报告快照、确认记录和生成版本在 `sv/sessions.py`，后端可调用的函数在 `sv/pipeline.py`。
- **数据（D 席）：** 采集入口是 `run.py collect` 和 `run.py import`（可导入人工整理的 G2 / Trustpilot 样本，或 Amazon、Yelp 数据集）。
- **评估（E、F 席）：**
  - `run.py stats` 输出漏斗和 token 用量。
  - `run.py eval` 做整体评估：`eval/ideas.json` 里的每个想法都跑一遍完整系统和一个纯 LLM 基线，输出 `summary.md`、`failures.md` 和盲评用的 `labels.csv`（见 `m1_m5/README.md` 的 "Evaluation helpers"）。
  - `run.py eval-m2` 计算 P/R/F1，`run.py eval-m3` 计算 Spearman/Kendall 相关性。
  - 合并判断的审计记录在数据库的 `merge_log` 表里。
  - 落地页的报名统计见 `GET /api/generations/{id}/signups`。

## 已知限制

- 演示用的创始人画像是编的，正式提交前请换成组员的真实画像，重跑 M4 和 M5。
- 证据库由所有会话共享，验证按顺序排队执行；会话数据存在 SQLite 中，部署时需要持久化磁盘。
- 还没有实际部署（Render 步骤见 `m1_m5/README.md`）。前端没有用规划建议的 Vue。
- M4 匹配分对提示词措辞敏感（约 ±0.06），合并置信度目前不能区分合并与否，只记录、不用于过滤。
- 云端沙箱里网页搜索不可用，竞品只查了应用商店；本地可以正常使用网页搜索。
- 请不要把 `.env`（API key）提交到仓库，它已在 `.gitignore` 中。
