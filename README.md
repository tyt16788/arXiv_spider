# arXiv Spider —— 基于 arXiv API 的论文批量爬取工具

[![PyPI](https://img.shields.io/pypi/v/arxiv)](https://pypi.org/project/arxiv/)[![Python Version](https://img.shields.io/pypi/pyversions/arxiv)](https://pypi.org/project/arxiv/)[![arXiv API](https://img.shields.io/badge/arXiv-API-blue)](https://arxiv.org/help/api/index)

---

> **🇨🇳 中文版本** · **🇬🇧 English Version**（点击下方目录跳转）

- [🇨🇳 中文说明](#-中文说明)
  - [项目简介](#项目简介)
  - [功能特点](#功能特点)
  - [安装与依赖](#安装与依赖)
  - [配置说明](#配置说明)
  - [运行方法](#运行方法)
  - [输出说明](#输出说明)
  - [注意事项](#注意事项)
- [🇬🇧 English Guide](#-english-guide)
  - [Introduction](#introduction)
  - [Features](#features)
  - [Installation & Dependencies](#installation--dependencies)
  - [Configuration](#configuration)
  - [How to Run](#how-to-run)
  - [Output](#output)
  - [Notes](#notes)

---

## 🇨🇳 中文说明

### 项目简介

本项目基于官方 Python 库 [`arxiv.py`](https://github.com/lukasschwab/arxiv.py) 进行了二次开发，增加了 **按提交日期（`submittedDate`）** 过滤和 **按月分段爬取** 的功能，有效规避了 arXiv API 单次查询最多返回 10,000 条结果的限制，从而可以完整获取大型关键词（如 “LLM”、“Diffusion”）在指定时间范围内的全部论文元数据。

### 功能特点

- 🔍 **自定义关键词**：支持 `all`、`title`、`author`、`abstract`、`category` 等字段检索，并可组合多个条件。
- 📅 **精确时间窗**：通过 `submittedDate` 过滤器限定起始和结束日期，支持逐月分段，突破单次 1 万条上限。
- 📊 **自动获取总数**：利用 `requests` + `BeautifulSoup` 解析 arXiv 高级搜索页面，准确获取每个时间窗内的论文总数。
- 💾 **批量持久化存储**：每 1000 条追加写入 CSV 文件，避免内存溢出，并自动去重。
- 📁 **结构化输出**：每个关键词单独建立文件夹，按月生成 CSV 文件，便于后期合并分析。
- 📝 **日志记录**：详细记录每次请求和写入进度，便于调试和监控。

### 安装与依赖

确保 Python 版本 ≥ 3.8，然后安装所需依赖：

```bash
pip install arxiv pandas requests beautifulsoup4 lxml openpyxl
```
`arxiv.py` 库会自动处理 API 请求，但需注意其默认的 `delay_seconds` 参数。

### 配置说明

主要参数集中在 `1.py` 的开头部分，你可以按需修改：

| 参数 | 说明 | 示例 |
|------|------|------|
| `query_list` | 要检索的关键词列表（支持短语，用双引号包裹） | `['"LLM"', '"Diffusion"']` |
| `QUERY_end` | 附加的搜索条件，通常用于限定学科分类 | `AND (cat:cs.AI OR cat:cs.LG ...)` |
| `MAX_RESULTS` | **每个时间窗（月）** 最大获取数量（≤ 10000） | `10000` |
| `PAGE_SIZE` | 每次 API 请求返回的条目数 | `200` |
| `DELAY` | 两次请求之间的间隔（秒） | `3.0` |
| `start_date` / `end_date` | 全局起止日期（格式 `YYYY-MM-DD`） | `'2025-01-01'` / `'2026-05-31'` |
| `data_root` | 输出根目录 | `'data'` |

其中 `query_list` 与 `QUERY_end` 可自由编辑，参照以下：

| 前缀 | 搜索范围 | 示例 |
|------|----------|------|
| `all:` | 所有字段 | `all:transformer+attention` |
| `ti:` | 标题 | `ti:large+language+models` |
| `au:` | 作者 | `au:vaswani` |
| `abs:` | 摘要 | `abs:reinforcement+learning` |
| `cat:` | 类别 | `cat:cs.AI` |
| `co:` | 评论 | `co:accepted+NeurIPS` |
| `submittedDate` | 提交时间（非官方说明） | `submittedDate:202607160000 TO 202607162359` |

**注意**：`QUERY_end` 中的 `cat:` 前缀代表分类，可参考 [arXiv 分类列表](https://arxiv.org/category_taxonomy)。
### 运行方法
直接执行主脚本
```bash
python 1.py
```
程序将自动完成以下步骤：

1. 解析 `start_date` 和 `end_date`，按自然月拆分成多个时间区间。
2. 对每个关键词，依次遍历所有月份，构建带有 `submittedDate` 限制的查询语句。
3. 通过高级搜索页面获取该月实际论文总数（用于显示）。
4. 调用 arXiv API 爬取该月的论文数据，每 1000 条追加写入 CSV。
5. 所有月份完成后，该关键词的所有数据保存在 `data/关键词名/` 下。

### 输出说明
每个关键词生成一个独立的子文件夹（名称由关键词去除引号、空格替换为下划线）。

每个月份生成一个独立的 CSV 文件，命名格式为：

`关键词_起始日期_to_结束日期.csv`（例如 `LLM_20230101_to_20230131.csv`）。

CSV 包含的字段：

- `entry_id`：论文唯一 ID
- `title`：标题
- `summary`：摘要
- `published`：首次提交日期
- `updated`：最后更新日期
- `authors`：作者列表（逗号分隔）
- `categories`：所有分类
- `primary_category`：主分类
- `comment`：评论/备注
- `journal_ref`：期刊引用
- `doi`：DOI
- `links`：相关链接

### 注意事项

- ⚠️ **API 速率限制**：arXiv 官方要求合理控制请求频率，本脚本默认延迟 3 秒，请勿随意调低。
- ⚠️ **逐月拆分原因**：单次 API 查询最多返回 10,000 条结果，但一个大关键词（如 "LLM"）一年可能远超此数，因此必须按月拆分才能获取全部数据。
- ⚠️ **网络稳定性**：若某个月份爬取失败，脚本会记录日志并继续下一个月，建议结束后人工补爬。
- ⚠️ **去重处理**：本脚本未自动去重，但你可以使用 `pandas` 根据 `entry_id` 去重合并。
- ✅ **灵活性**：你可以修改 `query_list` 只爬取部分关键词，或调整日期范围以增量更新。

  ------
## 🇬🇧 English Guide

### Introduction
This project extends the official [`arxiv.py`](https://github.com/lukasschwab/arxiv.py) library by adding **submittedDate filtering** and **month-by-month segmented crawling**. It bypasses the API's 10,000‑result per query limit, allowing you to fetch complete metadata for high‑volume keywords (e.g., "LLM", "Diffusion") over a specified date range.

### Features

- 🔍 **Flexible keyword search**: supports `all`, `title`, `author`, `abstract`, `category`, and combined filters.
- 📅 **Precise date window**: uses `submittedDate` to restrict results, split into monthly chunks to overcome the 10k cap.
- 📊 **Automatic count retrieval**: parses the arXiv advanced search page with `requests` and `BeautifulSoup` to get exact total counts per month.
- 💾 **Batch saving**: writes CSV every 1,000 records to avoid memory issues, with automatic deduplication.
- 📁 **Structured output**: separate folders per keyword, monthly CSV files for easy merging.
- 📝 **Logging**: detailed progress logs for debugging and monitoring.

### Installation & Dependencies
Python ≥ 3.8 required. Install dependencies:

```bash
pip install arxiv pandas requests beautifulsoup4 lxml openpyxl
```

### How to Run

Execute the main script:

```bash
python 1.py
```

The program will:

1. Split the global date range into calendar months.
2. For each keyword, iterate through every month, building a query with `submittedDate` restriction.
3. Retrieve the actual paper count for that month (for display) via the advanced search page.
4. Fetch the data via arXiv API, appending to CSV every 1,000 records.
5. After all months, all data for that keyword is saved under `data/keyword_name/`.

### Output

- Each keyword gets its own subfolder (name: stripped quotes, spaces replaced with underscores).
- Monthly CSV files are named like `keyword_start_to_end.csv` (e.g., `LLM_20230101_to_20230131.csv`).
- CSV columns:
  - `entry_id`
  - `title`
  - `summary`
  - `published`
  - `updated`
  - `authors`
  - `categories`
  - `primary_category`
  - `comment`
  - `journal_ref`
  - `doi`
  - `links`

### Notes

- ⚠️ **Rate limits**: arXiv requires reasonable request intervals; this script uses 3‑second delays – do not reduce this value arbitrarily.
- ⚠️ **Why monthly chunks**: A single query can return at most 10,000 results; a large keyword may exceed that in a year, so chunking is necessary for completeness.
- ⚠️ **Network issues**: If a month fails, the script logs the error and continues; you may need to manually re‑run that month.
- ⚠️ **Deduplication**: This script does not automatically deduplicate across months; you can use `pandas` to merge and drop duplicates by `entry_id`.
- ✅ **Flexibility**: You can modify `query_list` to target only specific keywords, or adjust the date range to perform incremental updates.

---

**Enjoy your paper mining! 🚀**