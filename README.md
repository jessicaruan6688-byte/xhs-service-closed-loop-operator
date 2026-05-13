# xhs-service-closed-loop-operator

`小红书服务闭环操盘手`

This repo contains a reusable Skill for Xiaohongshu service creators who need more than copywriting help. It helps decide:

- which service theme to push first
- where high-intent traffic is coming from
- what offer to sell first
- which comments or DMs to prioritize
- what to amplify or fix in the next round

## What makes it different

This Skill uses a reverse service-loop architecture.

Instead of starting from "write a post", it works backward from:

1. what to sell first
2. where intent enters
3. what content to publish
4. who to reply to first
5. what to fix next round

The output is not just a report. It is an execution-ready operating sheet.

## Repo structure

- [SKILL.md](./SKILL.md): main Skill definition
- [scripts/run_loop.py](./scripts/run_loop.py): runnable loop engine
- [data/sample_case.json](./data/sample_case.json): sample input
- [references/](./references): workflow and decision references
- [样例输出-闭环结果.md](./样例输出-闭环结果.md): sample output
- [真实试跑-情感咨询闭环结果.md](./真实试跑-情感咨询闭环结果.md): migration validation example

## Run

```bash
python3 scripts/run_loop.py \
  --input data/sample_case.json \
  --output 样例输出-闭环结果.md
```

## Suitable use cases

- job-search coaching
- consulting
- template packs
- 陪跑 / light service delivery
- other consultation-heavy Xiaohongshu creator businesses

## Not for

- pure shelf e-commerce product selection
- single-step title polishing
- heat-only trend judgments without conversion logic

## Language

The Skill content and examples are primarily in Chinese because the target use case is Chinese Xiaohongshu content and conversion workflows.
