# M9 落地页 · M10 路演网页

Startup Validator 的第三层：根据**已确认的想法**和它对应的**验证报告**（由 `m1_m5/` 生成），生成：

- **M9 客户落地页**：产品主张、目标客户的问题、方案、拟定价格和报名入口（响应式网页）
- **M10 浏览器路演页**：3 页投资人幻灯片，依次是问题与需求、竞品与差异、创始人匹配与下一步，支持翻页、全屏、演讲备注和查看出处

模型只返回结构化内容，排版由模板完成。这个包只依赖 `pydantic`，不依赖 `m1_m5` 的内部代码。

## 风格选择与生成校验

两种成果从同一份确认想法和报告选用 Studio、Operations、Community 或 Field。优先读取与想法相符的痛点簇，结合 M4 MVP 形态及描述、M1 客户与方案、M2 用户反馈、M3 相关痛点、M5 竞品与差异。创始人背景仅作弱信号。报告页和生成界面都会显示参与选择的模块与匹配特征，信号不足时使用 Studio。

M9 根据报告选择不同结构：Studio 在首屏并排呈现主张与问题证据，Operations 展示横向流程板，Community 用居中首屏和独立服务卡片，Field 用高对比首屏搭配操作清单。每种结构绑定不同的中英文字体栈和首屏摄影方向。报告页显示所选字体和摄影方向。所有结构使用同样的内容校验和登记接口。

模型多次返回不合格结构时，首次生成可用确认想法创建可编辑的草稿。重新生成失败时，已有成果仍可预览和编辑。

- **只能引用报告里真实存在的 ID**：条目 ID 对应一条用户原文；簇编号（如 `C001`）对应痛点层面的事实，包括作者数、评分、匹配、工时、竞品和价格。不存在的 ID 会被删掉，并记录在 `checks` 里
- **落地页**：价格一律显示为"假设，尚未验证"；没有证据支持的问题描述标注"待验证"；最多展示 3 条有效功能描述
- **路演页**：保留 6 类结构化内容，渲染成 3 页。图表取自报告，包括痛点作者数、证据漏斗、M5 竞品矩阵、M4 工时和付费信号。缺少出处的主张标为假设
- **用户编辑**：编辑后的内容按同样的格式和规则校验
- **HTML 转义**：模型输出和用户原文都会转义，不能往页面里注入脚本

## M9 证据与导航

生成页把产品主张、登记按钮、主视觉和可追溯的用户原话放到首屏，接着展示适合的访客、可体验的方案及与当前想法匹配的待验证需求。缺少相关字段就省略对应内容。缺少图片时可以仅展示已引用的用户原话。固定导航链接到痛点、方案和价格，登记与商品设置沿用原有接口。

## 主视觉

在 M1–M5 应用环境配置 `OPENAI_API_KEY` 与 `M9_IMAGE_MODEL=gpt-image-2` 后，M9 生成结果会提供「生成主视觉」按钮。图片提示取自已确认的目标用户、问题、方案和报告风格线索。图像保存在原成果中，重复点击会复用已有图片。也可以在商品素材设置填写 `hero_image` 的 URL 和替代文本。实际商品图库优先展示。

## 商品页扩展

在落地页的「商品素材与转化设置」中，可以填写公告、上级导航、商品图片 URL 和替代文本、购买链接、已确认的优惠、品牌差异、联系方式和 FAQ。空项不会显示。购买链接使用已存在的商品或结账页面，默认 CTA 仍连接试用登记。重新生成文案会保留这些配置。下载后，图片仍通过配置的 URL 加载，表单仍需连接项目服务。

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
| `m9_m10/style.py`、`m9_m10/drafts.py` | 视觉与文案风格、缺失内容草稿 |
| `m9_m10/schemas.py`、`m9_m10/prompts.py` | 输出结构和提示词 |
| `tests/test_m9_m10.py` | 离线测试（用假模型，不需要 key 或网络） |

## 单独开发和测试

```bash
cd m9_m10
uv sync
uv run python -m unittest discover -s tests -v
```

在 `m1_m5/` 里运行 `uv sync` 时，会以本地路径依赖的方式安装这个包；改这里的代码，网页应用会直接生效，不需要重新安装。

真实运行的示例输出见 `m1_m5/examples/web_demo/landing.html` 和 `pitch.html`。
