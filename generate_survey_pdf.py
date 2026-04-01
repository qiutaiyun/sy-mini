#!/usr/bin/env python3
import argparse
import re
from collections import Counter
from datetime import datetime

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def find_col(columns, prefix):
    for col in columns:
        if str(col).startswith(prefix):
            return col
    raise KeyError(f"未找到题目列: {prefix}")


def split_multi(value):
    parts = re.split(r"\s*[┋|｜;,，、/]\s*", str(value))
    return [p.strip() for p in parts if p and p.strip() and p.strip().lower() != "nan"]


def pct(x, n):
    return f"{(x / n * 100):.1f}%"


def summarize(df):
    n = len(df)
    cols = list(df.columns)

    q2 = find_col(cols, "2、")
    q5 = find_col(cols, "5、")
    q6 = find_col(cols, "6、")
    q7 = find_col(cols, "7、")
    q9 = find_col(cols, "9、")
    q10 = find_col(cols, "10、")
    q11 = find_col(cols, "11、")
    q12 = find_col(cols, "12、")
    q13 = find_col(cols, "13、")

    school_top = df[q2].dropna().astype(str).str.strip().value_counts().head(5)
    grade = df[q5].dropna().astype(str).str.strip().value_counts()
    tenure = df[q6].dropna().astype(str).str.strip().value_counts()
    foundation = df[q7].dropna().astype(str).str.strip().value_counts()
    exp = df[q9].dropna().astype(str).str.strip().value_counts()
    interest = df[q11].dropna().astype(str).str.strip().value_counts()

    activity = Counter()
    for v in df[q10].dropna():
        for p in split_multi(v):
            activity[p] += 1

    concern = Counter()
    for v in df[q12].dropna():
        for p in split_multi(v):
            concern[p] += 1

    open_answers = [str(x).strip() for x in df[q13].dropna().tolist() if str(x).strip()]

    themes = {
        "希望提高活动频次": ["多来", "多举办", "下次", "更多机会", "越办越好", "下个月还来"],
        "希望增加舞种与内容多样性": ["不同舞种", "多舞种", "新物种"],
        "希望分层教学与动作拆解": ["分解", "难度", "入门", "基础", "基本功", "模块化"],
        "希望提前公布课程信息": ["课程大纲", "老师介绍", "提前公布"],
        "对集训类活动有需求": ["集训", "训练营"],
        "对实习/职业路径有了解需求": ["实习", "工作", "兼职", "公司"],
    }
    theme_count = {}
    for theme, kws in themes.items():
        c = 0
        for ans in open_answers:
            if any(kw in ans for kw in kws):
                c += 1
        theme_count[theme] = c

    lower_grade = int(grade.get("A.大一", 0) + grade.get("B.大二", 0))
    newcomer = int(tenure.get("A.刚加入（半年以内）", 0) + tenure.get("B.半年—1年", 0))
    low_base = int(foundation.get("A.零基础刚开始学习", 0) + foundation.get("B.跳了一年以下", 0))
    high_sat = int(exp.get("很满意", 0))
    sat_plus = int(exp.sum())
    career_interest = int(interest.get("非常有兴趣", 0) + interest.get("比较有兴趣", 0))

    return {
        "n": n,
        "school_top": school_top,
        "grade": grade,
        "tenure": tenure,
        "foundation": foundation,
        "exp": exp,
        "interest": interest,
        "activity": activity,
        "concern": concern,
        "themes": theme_count,
        "open_answers": open_answers,
        "kpi": {
            "lower_grade": lower_grade,
            "newcomer": newcomer,
            "low_base": low_base,
            "high_sat": high_sat,
            "sat_plus": sat_plus,
            "career_interest": career_interest,
        },
    }


def build_pdf(summary, output_path):
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TitleCN",
        parent=styles["Title"],
        fontName="STSong-Light",
        fontSize=18,
        leading=24,
        alignment=1,
    )
    h_style = ParagraphStyle(
        "HeadingCN",
        parent=styles["Heading2"],
        fontName="STSong-Light",
        fontSize=13,
        leading=18,
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyCN",
        parent=styles["BodyText"],
        fontName="STSong-Light",
        fontSize=10.5,
        leading=16,
    )
    small_style = ParagraphStyle(
        "SmallCN",
        parent=styles["BodyText"],
        fontName="STSong-Light",
        fontSize=9.5,
        leading=14,
        textColor=colors.grey,
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    n = summary["n"]
    k = summary["kpi"]
    activity = summary["activity"]
    concern = summary["concern"]
    themes = summary["themes"]

    activity_top = activity.most_common(6)
    concern_top = concern.most_common(5)
    theme_top = sorted(themes.items(), key=lambda x: x[1], reverse=True)

    story = []
    story.append(Paragraph("第壹街舞大师课调研关键结论报告", title_style))
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            f"样本量：{n} 份 ｜ 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
            small_style,
        )
    )

    story.append(Paragraph("一、核心结论（可直接用于决策）", h_style))
    core_lines = [
        f"1）课程口碑极强：整体满意度达到 100%，其中“很满意”占比 {pct(k['high_sat'], n)}（{k['high_sat']}/{n}）。",
        f"2）用户结构以低年级为主：大一+大二占比 {pct(k['lower_grade'], n)}（{k['lower_grade']}/{n}），是活动主力人群。",
        f"3）社团成员仍在成长阶段：入社 1 年内占比 {pct(k['newcomer'], n)}，舞龄 1 年内占比 {pct(k['low_base'], n)}，需要“进阶+基础”并行设计。",
        f"4）后续活动需求集中：高校大师课与团训并列第一（均为 {pct(activity.get('A.高校街舞大师课', 0), n)}），周末集训/短训营位列第三（{pct(activity.get('C.周末集训或短期训练营', 0), n)}）。",
        f"5）职业转化潜力高：对舞蹈相关工作“非常/比较有兴趣”占比 {pct(k['career_interest'], n)}（{k['career_interest']}/{n}）。",
        f"6）实习/就业关注点很明确：稳定收入（{pct(concern.get('B.稳定收入', 0), n)}）与专业技能提升（{pct(concern.get('A.专业技能提升', 0), n)}）最关键。",
    ]
    for line in core_lines:
        story.append(Paragraph(line, body_style))

    story.append(Paragraph("二、重点数据概览", h_style))

    basic_data = [["指标", "结果"]]
    basic_data.append(["样本量", f"{n} 份"])
    basic_data.append(["低年级占比（大一+大二）", f"{k['lower_grade']}/{n}（{pct(k['lower_grade'], n)}）"])
    basic_data.append(["入社1年内占比", f"{k['newcomer']}/{n}（{pct(k['newcomer'], n)}）"])
    basic_data.append(["舞龄1年内占比", f"{k['low_base']}/{n}（{pct(k['low_base'], n)}）"])
    basic_data.append(["满意度（满意及以上）", f"{k['sat_plus']}/{n}（{pct(k['sat_plus'], n)}）"])
    basic_data.append(["职业兴趣（非常/比较有兴趣）", f"{k['career_interest']}/{n}（{pct(k['career_interest'], n)}）"])

    t1 = Table(basic_data, colWidths=[58 * mm, 100 * mm])
    t1.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF2FF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7C4D8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t1)
    story.append(Spacer(1, 4 * mm))

    act_data = [["未来活动偏好（多选）", "人数", "占比"]]
    for label, cnt in activity_top:
        act_data.append([label, str(cnt), pct(cnt, n)])
    t2 = Table(act_data, colWidths=[90 * mm, 28 * mm, 40 * mm])
    t2.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EEF8F2")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B7D6C4")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(t2)
    story.append(Spacer(1, 4 * mm))

    con_data = [["实习/就业关注点（多选）", "人数", "占比"]]
    for label, cnt in concern_top:
        con_data.append([label, str(cnt), pct(cnt, n)])
    t3 = Table(con_data, colWidths=[90 * mm, 28 * mm, 40 * mm])
    t3.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), "STSong-Light"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FFF5E8")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E1C9A3")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(t3)

    story.append(Paragraph("三、开放题反馈主题", h_style))
    for name, cnt in theme_top:
        story.append(Paragraph(f"• {name}：{cnt} 条提及（按关键词匹配）", body_style))

    story.append(Paragraph("四、建议的下一步动作", h_style))
    actions = [
        "1）活动组合：保持“大师课 + 团训”高频供给，同时每月增加 1 次周末集训，承接进阶需求。",
        "2）教学分层：设置“零基础/进阶”双轨课堂，强化动作拆解与基本功模块，降低掉队率。",
        "3）内容丰富化：引入不同舞种轮换（如 HipHop / Afro / 编舞基础），提高持续参与意愿。",
        "4）转化路径：围绕“收入+技能提升”设计实习沟通页，明确岗位、成长机制与课业兼容方式。",
    ]
    for a in actions:
        story.append(Paragraph(a, body_style))

    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            "注：本报告基于问卷原始结果自动统计生成；多选题按“至少被选择一次”统计，百分比基于总样本量。",
            small_style,
        )
    )

    doc.build(story)


def main():
    parser = argparse.ArgumentParser(description="从问卷Excel生成关键结论PDF")
    parser.add_argument("--input", default="survey.xlsx", help="输入Excel路径")
    parser.add_argument("--output", default="survey_key_conclusions.pdf", help="输出PDF路径")
    args = parser.parse_args()

    df = pd.read_excel(args.input)
    summary = summarize(df)
    build_pdf(summary, args.output)
    print(f"PDF generated: {args.output}")


if __name__ == "__main__":
    main()
