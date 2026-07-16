import re
import os
import logging
import arxiv
import pandas as pd
import time
from bs4 import BeautifulSoup
import requests
from datetime import datetime, timedelta

# ---------- 配置 ----------
query_list = [
    '"Large Language Model"',
    '"LLM"',
    '"Diffusion"',
    '"Multimodal"',
    '"Transformer"',
    '"Reinforcement Learning"',
    '"Generative AI"',
    '"Embodied"',
    '"Foundation Model"',
    '"Agent"'
]
QUERY_end = 'AND (cat:cs.AI OR cat:cs.LG OR cat:cs.CL OR cat:cs.CV OR cat:cs.RO OR cat:cs.NE)'
MAX_RESULTS = 10000      # 每个月最多获取的论文数
PAGE_SIZE = 200
DELAY = 3.0
start_date = '2025-01-01'
end_date = '2025-12-31'

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36'
}

client = arxiv.Client(
    page_size=PAGE_SIZE,
    delay_seconds=DELAY,
    num_retries=3,
)

# ---------- 辅助函数 ----------
def get_all_count_by_url(url):
    """通过网页解析获取该关键词+日期范围内的论文总数（仅用于显示）"""
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        h1 = soup.find('h1', class_='title is-clearfix')
        if h1:
            text = h1.get_text(strip=True)
            match = re.search(r'of ([\d,]+)\s+results?', text)
            if match:
                return int(match.group(1).replace(',', ''))
        return 0
    except Exception as e:
        # 此函数无 logger，仍用 print 输出错误，不影响主日志
        print(f"获取论文总数时出错: {e}")
        return 0

def generate_month_ranges(start_date_str, end_date_str):
    """
    生成从 start_date 到 end_date 的每月日期范围（包含首尾）
    返回列表，每个元素为 (start_YYYYMMDD, end_YYYYMMDD)
    """
    start = datetime.strptime(start_date_str, '%Y-%m-%d')
    end = datetime.strptime(end_date_str, '%Y-%m-%d')
    current = start.replace(day=1)
    ranges = []
    while current <= end:
        if current.month == 12:
            next_month = current.replace(year=current.year+1, month=1, day=1)
        else:
            next_month = current.replace(month=current.month+1, day=1)
        month_end = min(next_month - timedelta(days=1), end)
        ranges.append((current.strftime('%Y%m%d'), month_end.strftime('%Y%m%d')))
        current = next_month
    return ranges

def get_search_results(query, max_to_fetch, output_name, batch_size=1000, logger=None):
    """
    执行一次搜索，将结果以追加方式写入 CSV（每 batch_size 条刷一次）
    output_name 不含扩展名，自动添加 .csv
    返回实际获取的论文数量
    """
    if max_to_fetch <= 0:
        if logger:
            logger.info("无需获取，跳过。")
        return 0

    search = arxiv.Search(
        query=query,
        max_results=max_to_fetch,
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending,
    )

    output_file = output_name + ".csv"
    file_exists = os.path.isfile(output_file)
    chunk_data = []
    count = 0

    for paper in client.results(search):
        pub = paper.published.replace(tzinfo=None) if paper.published else None
        upd = paper.updated.replace(tzinfo=None) if paper.updated else None

        record = {
            "entry_id": paper.entry_id,
            "title": paper.title,
            "summary": paper.summary,
            "published": pub,
            "updated": upd,
            "authors": ", ".join([a.name for a in paper.authors]),
            "categories": ", ".join(paper.categories),
            "primary_category": paper.primary_category,
            "comment": paper.comment,
            "journal_ref": paper.journal_ref,
            "doi": paper.doi,
            "links": ", ".join([link.href for link in paper.links]) if paper.links else "",
        }
        chunk_data.append(record)
        count += 1

        if len(chunk_data) >= batch_size:
            df_chunk = pd.DataFrame(chunk_data)
            df_chunk.to_csv(output_file, mode='a', header=not file_exists, index=False, encoding='utf-8-sig')
            file_exists = True
            if logger:
                logger.info(f"    ├─ 已追加保存 {len(chunk_data)} 篇，累计 {count} 篇")
            chunk_data = []

        if count % 500 == 0:
            if logger:
                logger.info(f"    ├─ 已获取 {count} 篇...")

    if chunk_data:
        df_chunk = pd.DataFrame(chunk_data)
        df_chunk.to_csv(output_file, mode='a', header=not file_exists, index=False, encoding='utf-8-sig')
        if logger:
            logger.info(f"    └─ 已追加保存最后 {len(chunk_data)} 篇，累计 {count} 篇")

    if logger:
        logger.info(f"   ✅ {output_file} 保存完毕，共 {count} 条记录。")
    return count

# ---------- 主程序 ----------
# 创建数据根目录
data_root = 'data'
os.makedirs(data_root, exist_ok=True)

for q in query_list:
    # 创建关键词文件夹（在 data 下）
    folder_name = q.strip('"').replace(' ', '_')
    folder_path = os.path.join(data_root, folder_name)
    os.makedirs(folder_path, exist_ok=True)

    # 设置日志记录器
    log_file = os.path.join(folder_path, f"{folder_name}.log")
    logger = logging.getLogger(folder_name)
    logger.setLevel(logging.INFO)

    # 清除已有处理器，避免重复
    if logger.hasHandlers():
        logger.handlers.clear()

    # 文件处理器
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # 控制台处理器（方便查看实时进度）
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    logger.info(f"\n{'='*50}")
    logger.info(f"开始处理关键词: {q}")

    # 1. 获取总论文数（仅用于显示）
    q_new = q.replace(" ", "+").strip('"')
    url = (f"https://arxiv.org/search/advanced?advanced=&terms-0-operator=AND"
           f"&terms-0-term=%E2%80%9C{q_new}%E2%80%9D"
           f"&terms-0-field=all&classification-physics_archives=all"
           f"&classification-include_cross_list=include&date-year="
           f"&date-filter_by=date_range&date-from_date={start_date}"
           f"&date-to_date={end_date}&date-date_type=submitted_date_first"
           f"&abstracts=show&size=200&order=-announced_date_first")
    total_expected = get_all_count_by_url(url)
    logger.info(f"📊 在 {start_date} 至 {end_date} 区间内，共有全库 {total_expected} 篇论文。")

    if total_expected == 0:
        logger.info("   ⚠️ 无论文，跳过。")
        continue

    # 2. 生成月度范围
    month_ranges = generate_month_ranges(start_date, end_date)
    logger.info(f"📅 按月份拆分，共 {len(month_ranges)} 个月份。")

    total_downloaded = 0
    for start_m, end_m in month_ranges:
        # 构建日期过滤查询
        date_filter = f"submittedDate:[{start_m}0000 TO {end_m}2359]"
        full_query = f"all:{q} {QUERY_end} AND {date_filter}"
        base_name = q.strip('"').replace(' ', '_')
        output_name = os.path.join(folder_path, f"{base_name}_{start_m}_to_{end_m}")

        logger.info(f"\n   📁 查询月份: {start_m} ~ {end_m}")

        # # 获取该月实际数量（用于显示）
        # url_start_date = f"{start_m[:4]}-{start_m[4:6]}-{start_m[6:8]}"
        # url_end_date = f"{end_m[:4]}-{end_m[4:6]}-{end_m[6:8]}"
        # url = (f"https://arxiv.org/search/advanced?advanced=&terms-0-operator=AND"
        #        f"&terms-0-term=%E2%80%9C{q_new}%E2%80%9D"
        #        f"&terms-0-field=all&classification-physics_archives=all"
        #        f"&classification-include_cross_list=include&date-year="
        #        f"&date-filter_by=date_range&date-from_date={url_start_date}"
        #        f"&date-to_date={url_end_date}&date-date_type=submitted_date_first"
        #        f"&abstracts=show&size=200&order=-announced_date_first")
        # total_month_expected = get_all_count_by_url(url)
        # logger.info(f"📊 在 {start_m} 至 {end_m} 区间内，共有 {total_month_expected} 篇论文。")

        # 实际爬取（取 min）
        # count_m = min(total_month_expected, MAX_RESULTS)
        fetched = get_search_results(full_query, MAX_RESULTS, output_name, batch_size=1000, logger=logger)
        total_downloaded += fetched
        time.sleep(2)  # 月份间延迟

    logger.info(f"\n✅ 关键词 {q} 处理完成，共下载 {total_downloaded} 篇论文（总数 {total_expected} 篇，受 API 限制）。")