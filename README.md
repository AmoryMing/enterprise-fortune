# Enterprise Fortune -- AI-Powered Business Insight Generator

# 企业占卜师 -- AI 驱动的企业命理分析

> 输入公司名称和注册日期，用中国传统命理体系（八字、五行、六十四卦、姓名数理）生成企业运势分析报告。

## Demo

![screenshot](https://img.shields.io/badge/status-prototype-orange)

输入任意公司名 + 注册日期，即可获得：

- **八字四柱** -- 基于注册日期推算年柱、月柱、日柱
- **五行分布** -- 金木水火土占比可视化
- **六十四卦** -- 笔画 + 日期推演卦象，附商业解读
- **姓名数理** -- 逐字笔画分析、五行流转、81 数理吉凶
- **行业五行** -- 自动识别公司所属行业的五行属性
- **流年运势** -- 当年天干地支与企业日主的生克关系

## Tech Stack

- **Backend**: Python / Flask
- **Frontend**: Single-file HTML (embedded in Flask, no build step)
- **Algorithm**: Pure Python, no external API required (Type B mode)

## Quick Start

```bash
# 1. Install dependencies
pip install flask

# 2. Run
python app.py

# 3. Open browser
# http://localhost:5000
```

No API keys needed for the default Type B (traditional metaphysics) mode.

Type A (data-driven analysis with search API) is planned but not yet implemented.

## Project Structure

```
app.py            # Flask backend + all fortune-telling algorithms
prototype.html    # A/B comparison prototype (standalone)
```

## How It Works

The core algorithm combines several traditional Chinese metaphysics systems:

1. **Bazi (Eight Characters)**: Converts the company registration date into Four Pillars using the Heavenly Stems and Earthly Branches cycle
2. **Wuxing (Five Elements)**: Counts element distribution from the Bazi and identifies imbalances
3. **I Ching Hexagram**: Derives one of 64 hexagrams from the company name stroke count and registration date
4. **Name Numerology**: Analyzes each character's stroke count, maps to Five Elements, and checks inter-character element flow
5. **Annual Fortune**: Compares the current year's element with the company's Day Master element

All calculations are deterministic -- same input always produces the same output.

## License

[Apache License 2.0](LICENSE) -- Copyright 2026 Ming Mu
