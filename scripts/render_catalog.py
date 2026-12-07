"""Generate the GitHub catalog from its tab-separated source."""
import argparse
import csv
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

CATALOG = Path(__file__).resolve().parents[1] / "catalog"
TOPICS = {
    "landscape": "综合年报",
    "technical-evaluation": "技术评测",
    "enterprise-adoption": "企业采用与经济",
    "compute-energy": "算力、能源与成本",
    "safety-governance": "安全与治理",
    "products-industries": "产品与行业专题",
}
HEADER = "| 版本年份 | 发布方与官方来源 | 证据类型 | 阅读方式 | 适合回答的问题 |\n| --- | --- | --- | --- | --- |"


def table(entries):
    rows = [HEADER]
    for entry in entries:
        cell = {key: value.replace("|", r"\|") for key, value in entry.items()}
        rows.append(
            "| {edition_year} | {publisher} · [{title}]({url}) | {evidence}"
            " | {access} | {use} |".format(**cell)
        )
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that both views are current")
    args = parser.parse_args()
    with (CATALOG / "entries.tsv").open(encoding="utf-8", newline="") as file:
        entries = list(csv.DictReader(file, delimiter="\t"))

    seen = set()
    for entry in entries:
        if not all(entry.values()) or entry["category"] not in TOPICS:
            parser.error(f"Invalid entry: {entry}")
        url = urlsplit(entry["url"])
        if url.scheme != "https" or not url.netloc or entry["url"] in seen:
            parser.error(f"Invalid or duplicate URL: {entry['url']}")
        seen.add(entry["url"])

    entries.sort(key=lambda item: (-int(item["published_year"]), item["publisher"], item["title"]))
    counts = Counter(entry["published_year"] for entry in entries)
    years = sorted(counts, reverse=True)
    total = len(entries)
    topic_view = [
        "# 按主题查阅公开报告",
        f"共 {total} 份，覆盖 {years[-1]}–{years[0]} 年。也可以[按发布年查阅](by-year.md)。",
        "一份资料只归入一个主类。目录链接指向出版方或团队原文。"
        "年度版本、数据观察期与实际发布年可能不同，引用数字时请核对原文的样本和统计口径。",
    ]
    year_view = [
        "# 按发布年查阅公开报告",
        f"共 {total} 份。也可以[按主题查阅](README.md)。",
        "｜".join(f"[{year} 年 · {counts[year]} 份](#{year})" for year in years),
    ]
    for key, label in TOPICS.items():
        selected = [entry for entry in entries if entry["category"] == key]
        topic_view.extend((f"## {label}", table(selected)))
    for year in years:
        year_view.append(f"## {year}")
        for key, label in TOPICS.items():
            selected = [
                entry for entry in entries
                if entry["published_year"] == year and entry["category"] == key
            ]
            if selected:
                year_view.extend((f"### {label}", table(selected)))

    for name, sections in (("README.md", topic_view), ("by-year.md", year_view)):
        path = CATALOG / name
        content = "\n\n".join(sections) + "\n"
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                parser.error(f"{path} is out of date")
        else:
            path.write_text(content, encoding="utf-8")

    print(f"{total} entries · " + " · ".join(f"{year}: {counts[year]}" for year in years))


if __name__ == "__main__":
    main()
