#!/usr/bin/env python3
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple


THEME_DIMS = [
    ("search_demand", "搜索需求"),
    ("comment_density", "评论求助密度"),
    ("dm_migration", "私信迁移可能"),
    ("offer_clarity", "产品化清晰度"),
    ("spreadability", "内容传播性"),
    ("stability", "复用稳定性"),
]


def load_case(path: Path) -> Dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def score_theme(theme: Dict[str, object]) -> Dict[str, object]:
    scores = theme.get("scores", {})
    total = sum(int(scores.get(key, 0)) for key, _ in THEME_DIMS)
    return {
        "name": theme["name"],
        "track": theme["track"],
        "why_fit": theme["why_fit"],
        "keywords": theme.get("keywords", []),
        "offers": theme.get("offers", []),
        "benchmarks": theme.get("benchmarks", []),
        "scores": scores,
        "total": total,
    }


def rank_themes(themes: List[Dict[str, object]]) -> List[Dict[str, object]]:
    ranked = [score_theme(theme) for theme in themes]
    ranked.sort(key=lambda item: item["total"], reverse=True)
    return ranked


def pick_theme(themes: List[Dict[str, object]]) -> Dict[str, object]:
    return rank_themes(themes)[0]


def theme_evidence(case: Dict[str, object], theme_name: str) -> Dict[str, int]:
    content_samples = len(case.get("traffic_samples", {}).get(theme_name, []))
    lead_samples = len(case.get("lead_samples", {}).get(theme_name, []))
    conversion_records = len(case.get("conversion_records", {}).get(theme_name, []))
    benchmarks = 0
    for theme in case.get("themes", []):
        if theme.get("name") == theme_name:
            benchmarks = len(theme.get("benchmarks", []))
            break
    return {
        "benchmarks": benchmarks,
        "content_samples": content_samples,
        "lead_samples": lead_samples,
        "conversion_records": conversion_records,
    }


def compare_theme(chosen: Dict[str, object], other: Dict[str, object]) -> str:
    gaps: List[Tuple[int, str]] = []
    for key, label in THEME_DIMS:
        gap = int(chosen["scores"].get(key, 0)) - int(other["scores"].get(key, 0))
        if gap > 0:
            gaps.append((gap, label))
    gaps.sort(reverse=True)
    if not gaps:
        return "这类主题并不差，但当前没有形成明显领先优势。"
    top_labels = "、".join(label for _, label in gaps[:2])
    return f"暂不优先原因：`{top_labels}` 明显弱于当前主选主题。"


def split_clauses(text: str) -> List[str]:
    return [segment.strip() for segment in re.split(r"[，。！？!?]", text) if segment.strip()]


def shorten_text(text: str, limit: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rstrip()


def infer_cover_title(keywords: List[str], angle: str) -> str:
    if any("简历" in keyword for keyword in keywords) and any("面试" in keyword for keyword in keywords):
        return "简历没回音"
    if any("离开还是继续" in keyword for keyword in keywords):
        return "离开还是继续"
    if any("关系判断" in keyword for keyword in keywords):
        return "关系到底怎么判断"
    if any("缺爱" in keyword for keyword in keywords):
        return "总觉得自己不被爱"
    first_keyword = keywords[0] if keywords else angle
    return shorten_text(first_keyword, 12)


def infer_cover_subtitle(angle: str, hook: str, chosen_theme: Dict[str, object]) -> str:
    if "而是" in angle:
        angle_parts = [part.strip() for part in angle.split("而是") if part.strip()]
        if len(angle_parts) >= 2:
            return shorten_text(f"而是{angle_parts[-1]}", 14)
    clauses = split_clauses(hook)
    if len(clauses) >= 2:
        return shorten_text(clauses[1], 12)
    return shorten_text(chosen_theme["why_fit"], 12)


def build_title_candidates(chosen_theme: Dict[str, object], angle: str, hook: str, keywords: List[str]) -> List[str]:
    lead_keyword = keywords[0] if keywords else chosen_theme["name"]
    second_keyword = keywords[1] if len(keywords) > 1 else lead_keyword
    titles = [
        shorten_text(angle, 20),
        shorten_text(f"{lead_keyword}卡住时，很多人第一步就做反了", 20),
        shorten_text(f"别急着解决{second_keyword}，先判断问题卡在哪", 20),
        shorten_text(split_clauses(hook)[0] if split_clauses(hook) else hook, 20),
    ]
    deduped: List[str] = []
    for title in titles:
        if title and title not in deduped:
            deduped.append(title)
    return deduped[:3]


def build_first_screen_lines(hook: str, chosen_theme: Dict[str, object]) -> List[str]:
    clauses = split_clauses(hook)
    lines = clauses[:2]
    if len(lines) < 2:
        lines.append(shorten_text(chosen_theme["why_fit"], 14))
    lines.append("先别急着下结论")
    return [shorten_text(line, 30) for line in lines[:3]]


def build_page_plan(outline: List[str]) -> List[str]:
    pages = ["封面：问题或结果直接打脸"]
    for index, step in enumerate(outline[:4], start=1):
        pages.append(f"第 {index} 页：{step}")
    pages.append("最后一页：CTA + 评论区关键词 + 私信承接")
    return pages


def build_body_rules() -> List[str]:
    return [
        "每段 1 到 3 句，优先短句，少写大段解释。",
        "先写真实困境，再给判断，再给一个可执行动作。",
        "多用“你”“我”“很多人”“其实”这类活人口吻，少用空洞总结。",
        "前 100 字不要讲大道理，先让读者感觉‘这就是在说我’。",
        "结尾只保留一个主 CTA，不要同时让用户点赞、收藏、私信、加群。",
    ]


def build_content_plan(case: Dict[str, object], chosen_theme: Dict[str, object]) -> Dict[str, object]:
    content_bank = case.get("content_bank", {})
    theme_name = chosen_theme["name"]
    theme_bank = content_bank.get(theme_name, {})
    top_keywords = theme_bank.get("top_keywords", chosen_theme.get("keywords", []))[:6]
    top_angles = theme_bank.get("angles", [])[:4]
    cta = theme_bank.get("cta", "评论区留关键词 -> 私信领取")
    hooks = theme_bank.get("hooks", [])[:3]
    outline = theme_bank.get("outline", [])
    primary_angle = top_angles[0] if top_angles else chosen_theme["name"]
    primary_hook = hooks[0] if hooks else chosen_theme["why_fit"]
    title_candidates = build_title_candidates(chosen_theme, primary_angle, primary_hook, top_keywords)
    cover_title = infer_cover_title(top_keywords, primary_angle)
    cover_subtitle = infer_cover_subtitle(primary_angle, primary_hook, chosen_theme)
    publish_title = title_candidates[0] if title_candidates else primary_angle
    return {
        "keywords": top_keywords,
        "angles": top_angles,
        "hooks": hooks,
        "cta": cta,
        "outline": outline,
        "title_candidates": title_candidates,
        "publish_title": publish_title,
        "cover_title": cover_title,
        "cover_subtitle": cover_subtitle,
        "first_screen_lines": build_first_screen_lines(primary_hook, chosen_theme),
        "body_rules": build_body_rules(),
        "page_plan": build_page_plan(outline),
        "hashtags": [f"#{keyword}" for keyword in top_keywords[:5]],
    }


def summarize_entrances(case: Dict[str, object], theme_name: str) -> Dict[str, object]:
    samples = case.get("traffic_samples", {}).get(theme_name, [])
    entrance_counter = Counter()
    entrance_signal = defaultdict(int)
    for sample in samples:
        entrance = sample["primary_entrance"]
        entrance_counter[entrance] += 1
        entrance_signal[entrance] += int(sample.get("high_intent_signals", 0))
    ranked = sorted(
        entrance_counter.keys(),
        key=lambda item: (entrance_signal[item], entrance_counter[item]),
        reverse=True,
    )
    return {
        "sample_count": len(samples),
        "entrance_counter": entrance_counter,
        "entrance_signal": entrance_signal,
        "ranked": ranked,
    }


def score_lead(lead: Dict[str, object]) -> Tuple[int, str, str, str, str]:
    score = 0
    reasons: List[str] = []
    if lead.get("urgency") == "high":
        score += 10
        reasons.append("有明确时间窗口")
    elif lead.get("urgency") == "medium":
        score += 6
    else:
        score += 2

    if lead.get("intent") == "high":
        score += 10
        reasons.append("主动推进下一步")
    elif lead.get("intent") == "medium":
        score += 6
    else:
        score += 2

    if lead.get("offer_fit") == "high":
        score += 10
        reasons.append("和当前承接物高度匹配")
    elif lead.get("offer_fit") == "medium":
        score += 6
    else:
        score += 2

    if lead.get("price_signal"):
        score += 10
        reasons.append("有预算或价格信号")
    elif lead.get("willingness") == "high":
        score += 8
        reasons.append("愿意快速尝试")
    elif lead.get("willingness") == "medium":
        score += 4
    else:
        score += 1

    total = min(score, 40)
    if total >= 30:
        tier = "A"
    elif total >= 20:
        tier = "B"
    else:
        tier = "C"

    offer_type = lead["recommended_offer"]
    if offer_type == "template":
        opener = "你这个问题适合先用模板或清单快速落地，我先给你拆最关键的一步，看你要不要直接拿现成版本。"
    elif offer_type == "diagnosis":
        opener = "你现在卡的不是信息不够，而是没有把问题拆成可执行动作。我可以先帮你做一版诊断，再决定要不要继续深入。"
    elif offer_type == "coaching":
        opener = "你这个更适合边做边改，不是一份资料就能解决。我建议先按你的时间窗口做一次短陪跑。"
    else:
        opener = "这个需求已经比较明确了，可以直接往交付方案和价格区间推进。"

    next_action = {
        "template": "先推模板/清单，再看是否升级诊断",
        "diagnosis": "推进到诊断预约或问题清单梳理",
        "coaching": "推进到短陪跑或专项咨询",
        "done_for_you": "推进到范围确认和报价",
    }[offer_type]

    return total, tier, opener, next_action, "，".join(reasons) if reasons else "信号较弱"


def build_conversion(case: Dict[str, object], theme_name: str) -> Dict[str, object]:
    leads = case.get("lead_samples", {}).get(theme_name, [])
    enriched = []
    for lead in leads:
        score, tier, opener, next_action, reason = score_lead(lead)
        enriched.append(
            {
                **lead,
                "score": score,
                "tier": tier,
                "opener": opener,
                "next_action": next_action,
                "reason": reason,
            }
        )
    enriched.sort(key=lambda item: item["score"], reverse=True)
    route_counter = Counter(item["recommended_offer"] for item in enriched if item["tier"] == "A")
    return {"leads": enriched, "route_counter": route_counter}


def build_iteration(case: Dict[str, object], theme_name: str) -> Dict[str, object]:
    records = case.get("conversion_records", {}).get(theme_name, [])
    success_counter = Counter()
    fail_counter = Counter()
    for record in records:
        if record["result"] == "won":
            success_counter[record["offer"]] += 1
        else:
            fail_counter[record["loss_reason"]] += 1
    return {
        "records": records,
        "success_counter": success_counter,
        "fail_counter": fail_counter,
    }


def pick_primary_offer(chosen: Dict[str, object], conversion: Dict[str, object], iteration: Dict[str, object]) -> str:
    if conversion["route_counter"]:
        return conversion["route_counter"].most_common(1)[0][0]
    if iteration["success_counter"]:
        return iteration["success_counter"].most_common(1)[0][0]
    offers = chosen.get("offers", [])
    return offers[0] if offers else "diagnosis"


def entrance_playbook(entrance: str, keywords: List[str]) -> str:
    top_keywords = " / ".join(keywords[:2]) if keywords else "核心关键词"
    mapping = {
        "搜索": f"标题和首屏直接打 `{top_keywords}`，优先做能被搜索命中的问题型内容。",
        "评论区": "正文里先放真实困境，再把 CTA 收到评论区，优先激发长文本倾诉和追问。",
        "私信": "内容里直接抛出判断题或时间窗口，目标是把明确需求导向私信。",
        "推荐流": "开头先给强冲突或强误区，争取先拿停留和互动，再把高意图人群导到评论或私信。",
        "主页": "连续发同主题内容，强化主页连续感，让用户进主页后二跳咨询。",
    }
    return mapping.get(entrance, "先做最小内容验证，再观察高意图信号往哪里集中。")


def build_execution_plan(
    chosen: Dict[str, object],
    ranked: List[Dict[str, object]],
    content: Dict[str, object],
    entrances: Dict[str, object],
    conversion: Dict[str, object],
    iteration: Dict[str, object],
) -> Dict[str, object]:
    primary_entrance = entrances["ranked"][0] if entrances["ranked"] else "搜索"
    primary_offer = pick_primary_offer(chosen, conversion, iteration)
    lead_priority: List[Dict[str, object]] = []
    for tier in ["A", "B"]:
        tier_leads = [lead for lead in conversion["leads"] if lead["tier"] == tier]
        lead_priority.extend(tier_leads)
    lead_priority = lead_priority[:3]
    fallback_theme = ranked[1]["name"] if len(ranked) > 1 else "当前主选主题"
    top_loss_reason = iteration["fail_counter"].most_common(1)[0][0] if iteration["fail_counter"] else "暂无明显流失原因"
    metrics = [
        f"3 天内至少新增 2 条 A 类或高 B 类线索，证明 `{chosen['name']}` 还值得继续放大。",
        f"重点观察 `{primary_entrance}` 入口是否继续贡献最高意图信号，至少新增 8 个以上高意图反馈。",
        f"本轮至少拿到 1 个 `{primary_offer}` 的明确咨询、预约或报价推进。",
    ]
    switch_rule = (
        f"如果连续 3 天没有新增 A 类线索，且 `{primary_offer}` 没有出现明确咨询推进，"
        f"就切到备选主题 `{fallback_theme}` 做下一轮验证。"
    )
    return {
        "theme_name": chosen["name"],
        "title": content["title_candidates"][0] if content.get("title_candidates") else (content["angles"][0] if content["angles"] else chosen["name"]),
        "hook": content["hooks"][0] if content["hooks"] else chosen["why_fit"],
        "cta": content["cta"],
        "primary_entrance": primary_entrance,
        "entrance_hint": entrance_playbook(primary_entrance, content.get("keywords", [])),
        "primary_offer": primary_offer,
        "lead_priority": lead_priority,
        "metrics": metrics,
        "switch_rule": switch_rule,
        "top_loss_reason": top_loss_reason,
    }


def render_execution_section(plan: Dict[str, object]) -> List[str]:
    lines = ["## 第零段：本轮操盘单", ""]
    lines.append(f"- 今天先打的主题：`{plan['theme_name']}`")
    lines.append(f"- 今天先发这条：`{plan['title']}`")
    lines.append(f"- 开头先用这句：{plan['hook']}")
    lines.append(f"- 结尾 CTA 直接用：{plan['cta']}")
    lines.append(f"- 这轮优先放大的入口：`{plan['primary_entrance']}`")
    lines.append(f"- 入口打法：{plan['entrance_hint']}")
    lines.append(f"- 这轮先卖的承接物：`{plan['primary_offer']}`")
    lines.append(f"- 当前最该先修的流失点：`{plan['top_loss_reason']}`")
    lines.append("- 今天先回这 3 条线索：")
    for index, lead in enumerate(plan["lead_priority"], start=1):
        lines.append(
            f"  - {index}. `{lead['tier']}` 类 / `{lead['recommended_offer']}` / {lead['source']}：{lead['text']}"
        )
        lines.append(f"    - 首句回复：{lead['opener']}")
        lines.append(f"    - 下一步：{lead['next_action']}")
    lines.append("- 这轮先看这 3 个指标：")
    for metric in plan["metrics"]:
        lines.append(f"  - {metric}")
    lines.append(f"- 切换条件：{plan['switch_rule']}")
    lines.append("")
    return lines


def render_theme_section(case: Dict[str, object], chosen: Dict[str, object], ranked: List[Dict[str, object]]) -> List[str]:
    evidence = theme_evidence(case, chosen["name"])
    lines = ["## 第一段：选主题", ""]
    lines.append(f"- 当前选中主题：`{chosen['name']}`")
    lines.append(f"- 赛道归类：{chosen['track']}")
    lines.append(f"- 选择理由：{chosen['why_fit']}")
    lines.append(
        f"- 本轮判断依据：看了 {evidence['benchmarks']} 个对标样本 / {evidence['content_samples']} 条内容与流量样本 / {evidence['lead_samples']} 条咨询线索 / {evidence['conversion_records']} 条成交复盘"
    )
    for key, label in THEME_DIMS:
        lines.append(f"- {label}：{chosen['scores'].get(key, 0)}/10")
    lines.append(f"- 综合得分：{chosen['total']}/60")
    lines.append(f"- 当前候选承接物：{', '.join(chosen['offers'])}")
    if len(ranked) > 1:
        lines.append("- 为什么不是其他主题：")
        for other in ranked[1:3]:
            lines.append(
                f"  - `{other['name']}`：{other['total']}/60。{compare_theme(chosen, other)}"
            )
    lines.append("")
    return lines


def render_content_section(plan: Dict[str, object]) -> List[str]:
    lines = ["## 第二段：做内容", ""]
    lines.append("- 标题备选：")
    for title in plan["title_candidates"]:
        lines.append(f"  - {title}")
    lines.append(f"- 发布标题：{plan['publish_title']}")
    lines.append(f"- 封面主标题：{plan['cover_title']}")
    lines.append(f"- 封面副标题：{plan['cover_subtitle']}")
    lines.append("- 首屏三句：")
    for line in plan["first_screen_lines"]:
        lines.append(f"  - {line}")
    lines.append(f"- 关键词池：{', '.join(plan['keywords'])}")
    lines.append("- 内容角度：")
    for angle in plan["angles"]:
        lines.append(f"  - {angle}")
    lines.append("- 开头钩子：")
    for hook in plan["hooks"]:
        lines.append(f"  - {hook}")
    lines.append("- 正文结构：")
    for step in plan["outline"]:
        lines.append(f"  - {step}")
    lines.append("- 图文页数组成：")
    for page in plan["page_plan"]:
        lines.append(f"  - {page}")
    lines.append("- 文字阅读写法：")
    for rule in plan["body_rules"]:
        lines.append(f"  - {rule}")
    lines.append(f"- CTA：{plan['cta']}")
    lines.append(f"- 标签建议：{' '.join(plan['hashtags'])}")
    lines.append("- 封面使用建议：图文封面和视频封面都优先复用同一套主副标题，主标题打问题，副标题打判断或结果。")
    lines.append("")
    return lines


def render_entrance_section(summary: Dict[str, object]) -> List[str]:
    lines = ["## 第三段：看入口", ""]
    lines.append(f"- 内容样本数：{summary['sample_count']}")
    for entrance in summary["ranked"]:
        lines.append(
            f"- {entrance}：样本 {summary['entrance_counter'][entrance]} 条，高意图信号 {summary['entrance_signal'][entrance]} 条"
        )
    if summary["ranked"]:
        lines.append(f"- 当前最强入口：`{summary['ranked'][0]}`")
    lines.append("")
    return lines


def render_conversion_section(conversion: Dict[str, object]) -> List[str]:
    lines = ["## 第四段：转成交", ""]
    a_leads = [lead for lead in conversion["leads"] if lead["tier"] == "A"]
    b_leads = [lead for lead in conversion["leads"] if lead["tier"] == "B"]
    c_leads = [lead for lead in conversion["leads"] if lead["tier"] == "C"]
    lines.append(f"- A 类 {len(a_leads)} 条 / B 类 {len(b_leads)} 条 / C 类 {len(c_leads)} 条")
    if conversion["route_counter"]:
        best_offer = conversion["route_counter"].most_common(1)[0][0]
        lines.append(f"- 当前最适合主打的承接物：`{best_offer}`")
    lines.append("")
    for title, bucket in [("A 类：优先推进", a_leads[:4]), ("B 类：先轻承接", b_leads[:3]), ("C 类：暂缓", c_leads[:2])]:
        lines.append(f"### {title}")
        if not bucket:
            lines.append("- 暂无")
        for lead in bucket:
            lines.append(f"- {lead['text']}")
            lines.append(f"  - 分数：{lead['score']}/40")
            lines.append(f"  - 来源：{lead['source']}")
            lines.append(f"  - 推荐承接：{lead['recommended_offer']}")
            lines.append(f"  - 判断依据：{lead['reason']}")
            lines.append(f"  - 首句回复：{lead['opener']}")
            lines.append(f"  - 下一步：{lead['next_action']}")
        lines.append("")
    return lines


def render_iteration_section(iteration: Dict[str, object], chosen: Dict[str, object], entrances: Dict[str, object]) -> List[str]:
    lines = ["## 第五段：做复盘", ""]
    if iteration["success_counter"]:
        top_success = iteration["success_counter"].most_common(1)[0]
        lines.append(f"- 当前成交最多的承接物：`{top_success[0]}`，共 {top_success[1]} 单")
    if iteration["fail_counter"]:
        lines.append("- 高频流失原因：")
        for reason, count in iteration["fail_counter"].most_common(3):
            lines.append(f"  - {reason}：{count} 次")
    lines.append("- 下一轮动作：")
    if entrances["ranked"]:
        lines.append(f"  - 继续放大 `{entrances['ranked'][0]}` 入口上的内容，因为它当前带来最多高意图信号。")
    lines.append(f"  - 围绕 `{chosen['name']}` 继续发内容，不再平均分散到其他主题。")
    lines.append("  - 对 A 类线索优先卖当前主打承接物，对 B 类线索先卖轻量模板或诊断。")
    if iteration["fail_counter"]:
        top_reason = iteration["fail_counter"].most_common(1)[0][0]
        lines.append(f"  - 下一轮优先解决 `{top_reason}` 这个流失原因。")
    lines.append("")
    return lines


def render_report(case: Dict[str, object], chosen: Dict[str, object], ranked: List[Dict[str, object]], content: Dict[str, object], entrances: Dict[str, object], conversion: Dict[str, object], iteration: Dict[str, object]) -> str:
    execution = build_execution_plan(chosen, ranked, content, entrances, conversion, iteration)
    lines: List[str] = []
    lines.append("# 小红书服务闭环结果")
    lines.append("")
    lines.append(f"- 业务身份：{case['business_identity']}")
    lines.append(f"- 总目标：{case['goal']}")
    lines.append(f"- 候选主题数量：{len(case['themes'])}")
    lines.append("")
    lines.extend(render_execution_section(execution))
    lines.extend(render_theme_section(case, chosen, ranked))
    lines.extend(render_content_section(content))
    lines.extend(render_entrance_section(entrances))
    lines.extend(render_conversion_section(conversion))
    lines.extend(render_iteration_section(iteration, chosen, entrances))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="根据小红书服务型业务样本，输出五段闭环结果")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    case = load_case(Path(args.input))
    ranked = rank_themes(case["themes"])
    chosen = ranked[0]
    content = build_content_plan(case, chosen)
    entrances = summarize_entrances(case, chosen["name"])
    conversion = build_conversion(case, chosen["name"])
    iteration = build_iteration(case, chosen["name"])
    report = render_report(case, chosen, ranked, content, entrances, conversion, iteration)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"写入 {output_path}")


if __name__ == "__main__":
    main()
