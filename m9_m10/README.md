# M9 落地页 · M10 路演网页

Startup Validator 的第三层：根据**已确认的想法**和它对应的**验证报告**（由 `m1_m5/` 生成），生成：

- **M9 客户落地页**：产品主张、目标客户的问题、方案、拟定价格和报名入口（响应式网页）
- **M10 浏览器路演页**：6 页幻灯片，依次是问题、方案、客户、竞品、创始人匹配、下一步，支持翻页、全屏、演讲备注和查看出处

模型只返回结构化内容，排版由模板完成。这个包只依赖 `pydantic`，不依赖 `m1_m5` 的内部代码。

## 防止模型编造

- **只能引用报告里真实存在的 ID**：条目 ID 对应一条用户原文；簇编号（如 `C001`）对应痛点层面的事实，包括作者数、评分、匹配、工时、竞品和价格。不存在的 ID 会被删掉，并记录在 `checks` 里
- **落地页**：价格一律显示为"假设，尚未验证"；没有证据支持的问题描述标注"待验证"；功能固定 3 个
- **路演页**：6 页按固定顺序排列；没有出处的数字自动标为假设
- **用户编辑**：编辑后的内容按同样的格式和规则校验
- **HTML 转义**：模型输出和用户原文都会转义，不能往页面里注入脚本

## 用法

```python
import m9_m10

content = m9_m10.generate(llm, "landing", confirmed, report)   # 或 "pitch"
html = m9_m10.render_landing(content, report, gen_id)          # m9_m10.render_pitch(content, report)
edited = m9_m10.validate_edit("landing", user_content, report) # 编辑后的内容按同样规则校验
```

参数说明：
- `llm`：任何带 `json(schema, system, user, purpose=...)` 方法的对象，返回 `schema` 的实例。`m1_m5` 里的 `sv.llm.LLM`（DeepSeek）就是这样的对象
- `confirmed`：`{"idea_version": 2, "idea": {"target_customer": ..., "problem": ..., "solution": ...}}`
- `report`：`m1_m5` 的报告快照 JSON（`GET /api/reports/{id}` 返回的 `report` 字段）

网页应用（`m1_m5/app.py`）通过 `POST /api/generations`、`GET`/`PUT /api/generations/{id}`、`GET /api/generations/{id}/html` 调用这个包。

## 文件

| 文件 | 内容 |
|---|---|
| `m9_m10/landing.py` | M9：生成、校验、落地页模板 |
| `m9_m10/pitch.py` | M10：生成、校验、路演页模板 |
| `m9_m10/common.py` | 报告摘要、可引用 ID、引用校验、出处展示、共用样式 |
| `m9_m10/schemas.py`、`m9_m10/prompts.py` | 输出结构和提示词 |
| `tests/test_m9_m10.py` | 离线测试（用假模型，不需要 key 或网络） |

## 页面样式

- **M9 落地页**：固定导航栏，渐变首屏（右侧是带来源链接的真实用户原话），报告数据栏（分析的帖子数、提到问题的人数、来源平台数、竞品数，都直接取自报告），带编号的痛点卡片，深色功能区，价格卡片（标注"假设"），报名区；有滚动渐入动画，适配手机
- **M10 路演页**：深色 16:9 幻灯片，自动缩放适配屏幕；新增封面页（产品名、一句话介绍、报告关键数字）；每页一个主题色，数字自动高亮，用户原话显示为引用卡片，点 Source 弹出原文；底部有进度条、演讲备注和全屏，支持键盘翻页、`#页码` 链接和打印
- 两个页面都是单个 HTML 文件（样式和脚本内联）；会加载 Google 的 Inter 字体，没网时自动用系统字体

不需要 key 和网络，就能用示例数据预览模板：

```bash
cd m9_m10
uv run python tools/render_demo.py      # 写出 preview/landing.html 和 preview/pitch.html
```

示例数据读自 `m1_m5/examples/web_demo/`（只读，不会改动那里的文件）。

## 预览始终对应当前想法

主页面上的 "Open preview" 链接在开新会话或修改想法后不会自动消失。为此，页面在由网页应用打开时（`/api/generations/<id>/html`）会先检查创始人当前会话确认的是哪个想法：

- 和这个页面对应的想法一致：正常显示
- 当前会话已确认了新想法：自动生成（或取出已有的）新想法的页面并跳转过去，生成期间显示提示
- 当前会话还没确认想法：页面顶部提示"这是之前想法的页面"，并说明要先在主页面确认
- 生成失败：提示原因，保留原页面

只用到已有接口（`/api/me`、`/api/sessions/{id}`、`/api/generations`），不改主页面代码；直接从硬盘打开 HTML 文件或带 `?version=` 查看历史版本时不做检查。

## 单独开发和测试

```bash
cd m9_m10
uv sync
uv run python -m unittest discover -s tests -v
```

在 `m1_m5/` 里运行 `uv sync` 时，会以本地路径依赖的方式安装这个包；改这里的代码，网页应用会直接生效，不需要重新安装。

真实运行的示例输出见 `m1_m5/examples/web_demo/landing.html` 和 `pitch.html`。
