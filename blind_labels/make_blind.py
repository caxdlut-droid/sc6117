"""Builds the blind-label sheet for the 13 end-to-end evaluation ideas (fixed shuffle, seed 6117).
Run from the repository root: python3 blind_labels/make_blind.py"""
import json, random
from pathlib import Path
OUT = Path(__file__).resolve().parent
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

IDEAS = [
 ("freelance_invoices", "自由职业的设计师和开发者", "客户经常拖欠发票，催款既尴尬又费时，每月要花好几个小时。", "开票工具：自动发送礼貌的催款提醒，并可加收滞纳金。"),
 ("flatmate_bills", "合租公寓的大学生", "室友之间分摊房租、水电和日用品很麻烦，还容易吵架。", "网页应用：记录共同开支，自动结算谁欠谁多少钱。"),
 ("cafe_forecast", "新加坡的独立咖啡店老板", "预测不了每天的客流和销量，容易多订易腐原料，最后扔掉。", "根据收银（POS）销售数据和天气做简单的需求预测，建议每天的订货量。"),
 ("pill_box", "照顾独居年迈父母的成年子女", "老人忘记吃药或重复吃药，家人往往事后才知道。", "联网药盒：漏服时向家人的手机 App 发提醒。"),
 ("clinic_noshow", "小型私人诊所和牙科诊所", "病人不取消就爽约，空出的时段浪费掉，损失收入。", "自动 WhatsApp 提醒，病人可一键改约，空出的时段由候补名单自动补上。"),
 ("pet_sitter", "在新加坡、经常临时出行的宠物主人", "临时找到可靠的宠物看护人很难，压力很大，有时根本找不到。", "平台：经过审核的社区看护人，24 小时内可预约。"),
 ("flaky_ci", "使用持续集成（CI）流水线的软件团队", "不稳定的测试（flaky tests）会随机失败，阻塞代码合并，开发者要反复重跑，浪费时间。", "工具：从 CI 历史记录中识别不稳定测试，并自动隔离它们。"),
 ("deposit_disputes", "在新加坡租房（整套或单间）的租客", "房东以模糊的“有损坏”为由扣押金，租客拿不出证据。", "入住和退租时的拍照清单 App，生成带时间戳的房屋状况报告。"),
 ("smart_juicer", "注重健康的上班族", "在家做鲜榨冷压果汁又脏又费时。", "Wi-Fi 联网的压榨机，用来压榨专用的预包装果蔬包。"),
 ("timezone_meetings", "跨时区协作的远程工作者", "几个时区的人约一次会议，要来回发很多消息才能定下时间。", "一个预约链接，自动提出对各方都公平的会议时间。"),
 ("tuition_admin", "新加坡有 2–10 位老师的小型补习中心", "在 WhatsApp 群和表格里跟踪出勤、补课和欠费，每周要花好几个小时，还常常漏收学费。", "简单的管理 App：记录出勤、安排补课、自动给家长发缴费提醒。"),
 ("api_doc_drift", "对外提供 REST API 的软件团队", "API 文档和真实接口逐渐对不上，接入方调用出错，客服工单越积越多。", "在 CI 中加一道检查：对比 OpenAPI 文档和真实流量，标出没写进文档或已经改变的接口。"),
 ("surplus_food", "新加坡有剩余食物的面包店和咖啡店", "店家每晚扔掉没卖完的食物，而附近有顾客愿意打折买。", "App：店家在打烊前上架剩余食物，附近用户预订后到店自取。"),
]
random.Random(6117).shuffle(IDEAS)
key = {f"E{i:02d}": x[0] for i, x in enumerate(IDEAS, 1)}

WRAP = Alignment(wrap_text=True, vertical="top")
BOLD = Font(bold=True)
HEAD = PatternFill("solid", fgColor="DDEBF7")
INPUT = PatternFill("solid", fgColor="FFF2CC")
ANNOT = ["A", "B", "C", "D", "E", "F（非盲）"]

wb = Workbook()
ws = wb.active; ws.title = "说明"
guide = [
 ("评估想法盲标说明", True),
 ("你要做的：读每个创业想法，判断一个早期创始人此刻应该怎么做。只在自己的「标注人」页填写。共 13 个想法，预计 20–30 分钟。", False),
 ("这些想法是 Startup Validator 端到端评估用的。你们的多数结论会作为评估的“预期结论”，用来检验系统（M11）的判断，所以请独立、认真地判断。", False),
 ("", False),
 ("创始人背景（所有想法相同）", True),
 ("预算约 S$800，每周 12 小时，会 Python、网页开发和数据分析，人在新加坡，认识一些 NTU 同学和几位新加坡中小企业老板。", False),
 ("", False),
 ("三种结论（和 M11 盲标表的定义相同）", True),
 ("建议推进：需求真实存在（很多人有这个痛点、有人已经在付费或在用替代办法），新进入者有机会，值得进入下一步做落地页或访谈。拿不准但方向不坏的，也选推进，置信度填“低”。", False),
 ("建议转向：痛点是真的，但当前的方案、目标人群或收费方式不对，你能想到更好的方向。选转向时，在最后一列用几个关键词写出方向（如“换人群：代理公司”）。", False),
 ("建议放弃：用户不觉得这是问题，或免费 / 现有方案已被普遍接受，看不到值得转去的方向。", False),
 ("", False),
 ("置信度 = 你有多确定自己的结论是对的（不是评价想法好坏）。高：几乎想象不到认真的组员会选别的；中：主要理由支持你，但另一个结论也说得通；低：你是在两个结论之间勉强选的。", False),
 ("", False),
 ("规则（请务必遵守）", True),
 ("1. 独立完成：标完之前不要和组员讨论，也不要打开其他人的「标注人」页。", False),
 ("2. 不要看系统的结果：不要打开 outputs/eval 里的报告、summary.md 或 M11 的结论，也不要看 eval/ideas.json 里写的 acceptable / why。", False),
 ("3. 凭自己的常识判断。可以快速搜一下有没有同类产品（每个想法不超过 2 分钟），但不要借助 AI 工具。", False),
 ("4. 拿不准也要选一个，用置信度表达不确定。理由列写一句话即可。", False),
 ("5. 标注人分配：A–E 为盲标；F 留给已经看过系统结果的组员，单独一列，权重较低。具体由谁填哪一页，请在群里认领。", False),
 ("", False),
 ("先用这 3 个虚构例子校准（不计分）", True),
 ("练习 1：面向 1–2 人小型牙科诊所的预约提醒短信服务。老板们抱怨爽约率 15–20%，目前用通用短信工具手工发；专用工具每月 $300 起，对小诊所太贵。→ 建议推进（中）。", False),
 ("练习 2：面向大学生的付费笔记共享平台。学生普遍免费互相分享笔记，不会为笔记付钱；但助教和补习老师愿意为整理好的题库付费。→ 建议转向：需求在另一群人身上。", False),
 ("练习 3：给上班族的付费喝水提醒 App。应用商店有大量免费同类产品且评分很高，手机自带提醒就够了。→ 建议放弃：没有未被满足的痛点。", False),
]
for i, (t, b) in enumerate(guide, 1):
    c = ws.cell(i, 1, t); c.alignment = WRAP
    if b: c.font = Font(bold=True, size=12 if i > 1 else 14)
ws.column_dimensions["A"].width = 110

cs = wb.create_sheet("案例")
cols = ["编号", "目标客户", "问题", "方案"]
cs.append(cols)
for eid, (_, who, prob, sol) in zip(key, IDEAS):
    cs.append([eid, who, prob, sol])
for c in cs[1]: c.font = BOLD; c.fill = HEAD
for col, w in zip("ABCD", (8, 30, 50, 50)): cs.column_dimensions[col].width = w
for row in cs.iter_rows(min_row=2):
    for c in row: c.alignment = WRAP
cs.freeze_panes = "B2"

n = len(IDEAS)
for a in ANNOT:
    s = wb.create_sheet(f"标注人 {a}")
    s.append(["编号", "目标客户", "问题", "方案", "你的结论", "置信度", "转向方向（仅转向时填）", "一句话理由"])
    for eid, (_, who, prob, sol) in zip(key, IDEAS):
        s.append([eid, who, prob, sol, None, None, None, None])
    for c in s[1]: c.font = BOLD; c.fill = HEAD
    for col, w in zip("ABCDEFGH", (8, 26, 42, 42, 13, 9, 26, 36)): s.column_dimensions[col].width = w
    for row in s.iter_rows(min_row=2):
        for c in row: c.alignment = WRAP
        for c in row[4:]: c.fill = INPUT
    dv = DataValidation(type="list", formula1='"建议推进,建议转向,建议放弃"', allow_blank=True)
    dc = DataValidation(type="list", formula1='"高,中,低"', allow_blank=True)
    s.add_data_validation(dv); s.add_data_validation(dc)
    dv.add(f"E2:E{n + 1}"); dc.add(f"F2:F{n + 1}")
    s.freeze_panes = "B2"

sm = wb.create_sheet("汇总")
sm.append(["权重（可改）"] + [a for a in ANNOT])
sm.append(["权重", 1, 1, 1, 1, 1, 0.5])
sm.append([])
sm.append(["编号", "A", "B", "C", "D", "E", "F", "推进得分", "转向得分", "放弃得分", "多数结论", "平票", "已标权重", "一致度"])
for i, eid in enumerate(key, start=2):
    r = i + 3
    row = [eid] + [f"=IF('标注人 {a}'!E{i}=\"\",\"\",'标注人 {a}'!E{i})" for a in ANNOT]
    row += [f'=SUMPRODUCT(($B{r}:$G{r}="{v}")*$B$2:$G$2)' for v in ("建议推进", "建议转向", "建议放弃")]
    row += [f'=IF(M{r}=0,"",CHOOSE(MATCH(MAX(H{r}:J{r}),H{r}:J{r},0),"建议推进","建议转向","建议放弃"))',
            f'=IF(M{r}=0,"",IF(COUNTIF(H{r}:J{r},MAX(H{r}:J{r}))>1,"平票",""))',
            f'=SUMPRODUCT(($B{r}:$G{r}<>"")*$B$2:$G$2)',
            f'=IF(M{r}=0,"",MAX(H{r}:J{r})/M{r})']
    sm.append(row)
for rr in (1, 4):
    for c in sm[rr]: c.font = BOLD; c.fill = HEAD
sm.column_dimensions["A"].width = 12
for col in "BCDEFG": sm.column_dimensions[col].width = 11
sm.column_dimensions["K"].width = 12
sm.freeze_panes = "B5"

wb.save(OUT / "评估想法盲标表.xlsx")
json.dump(key, open(OUT / "key_不要给标注人看.json", "w"), ensure_ascii=False, indent=1)
print(key)
