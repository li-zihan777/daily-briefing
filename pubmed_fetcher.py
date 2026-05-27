"""每日文献早报 - PubMed 文献抓取模块

策略：聚焦 CNS 正刊及子刊、专业顶刊，2026年全年文献，按领域精选高质量论文。
已读文献记录存储在 output/read_papers.json，避免重复推荐。
"""

import json
import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

# === 检索时间窗口（天） ===
# 2026年全年：从2026-01-01到今天
LOOKBACK_DAYS = (datetime.now() - datetime(2026, 1, 1)).days

# === 按领域分组的检索关键词 ===
DOMAIN_QUERIES = {
    "消化道肿瘤": [
        "gastrointestinal cancer",
        "esophageal cancer",
        "gastric cancer",
        "colorectal cancer",
        "digestive system neoplasms",
    ],
    "外泌体": [
        "exosome",
        "extracellular vesicle",
    ],
    "结核": [
        "tuberculosis",
    ],
    "微流控": [
        "microfluidics",
        "lab-on-a-chip",
    ],
    "纳米诊断": [
        "nano-diagnosis",
        "nanodiagnosis",
        "nano-diagnostic",
        "nanoparticle diagnosis",
        "nanobiosensor",
    ],
}

# === CNS 正刊及子刊（按影响力分层） ===
# Tier 0: CNS 正刊
CNS_TIER0 = {
    "nature": "Nature",
    "science": "Science",
    "cell": "Cell",
}

# Tier 1: CNS 主要子刊（生命医学方向）
CNS_TIER1 = {
    "nature medicine": "Nature Medicine",
    "nature biotechnology": "Nature Biotechnology",
    "nature methods": "Nature Methods",
    "nature genetics": "Nature Genetics",
    "nature cell biology": "Nature Cell Biology",
    "nature immunology": "Nature Immunology",
    "nature neuroscience": "Nature Neuroscience",
    "nature nanotechnology": "Nature Nanotechnology",
    "nature chemistry": "Nature Chemistry",
    "nature materials": "Nature Materials",
    "nature communications": "Nature Communications",
    "nature reviews": "Nature Reviews",
    "nature structural": "Nature Structural",
    "nature ecology": "Nature Ecology",
    "nature aging": "Nature Aging",
    "nature cancer": "Nature Cancer",
    "nature metabolism": "Nature Metabolism",
    "nature cardiovascular": "Nature Cardiovascular",
    "nature mental health": "Nature Mental Health",
    "nature chemical biology": "Nature Chemical Biology",
    "nature biomedical engineering": "Nature Biomedical Engineering",
    "nature machine intelligence": "Nature Machine Intelligence",
    "cell reports": "Cell Reports",
    "cell metabolism": "Cell Metabolism",
    "cell stem cell": "Cell Stem Cell",
    "cell systems": "Cell Systems",
    "cell chemical biology": "Cell Chemical Biology",
    "cell genomics": "Cell Genomics",
    "cell host": "Cell Host",
    "molecular cell": "Molecular Cell",
    "cancer cell": "Cancer Cell",
    "cancer discovery": "Cancer Discovery",
    "immunity": "Immunity",
    "neuron": "Neuron",
    "current biology": "Current Biology",
    "chem": "Chem",
    "joule": "Joule",
    "matter": "Matter",
    "iscience": "iScience",
    "cell reports medicine": "Cell Reports Medicine",
    "cell reports methods": "Cell Reports Methods",
    "science advances": "Science Advances",
    "science translational medicine": "Science Translational",
    "science immunology": "Science Immunology",
    "science signaling": "Science Signaling",
    "science robotics": "Science Robotics",
    "pnas": "PNAS",
    "new england": "New England",
    "lancet": "Lancet",
    "jama": "JAMA",
}

# Tier 2: 其他高影响力期刊（含专业顶刊）
CNS_TIER2 = {
    "acs nano": "ACS Nano",
    "advanced materials": "Advanced Materials",
    "angewandte chemie": "Angewandte",
    "chemical reviews": "Chemical Reviews",
    "chemical society reviews": "Chemical Society Reviews",
    "gut": "Gut",
    "gastroenterology": "Gastroenterology",
    "hepatology": "Hepatology",
    "journal of hepatology": "Journal of Hepatology",
    "lancet oncology": "Lancet Oncology",
    "journal of clinical oncology": "Journal of Clinical Oncology",
    "blood": "Blood",
    "molecular cancer": "Molecular Cancer",
    "signal transduction": "Signal Transduction",
    "accounts of chemical research": "Accounts of Chemical",
    "analytical chemistry": "Analytical Chemistry",
    "biosensors and bioelectronics": "Biosensors and Bioelectronics",
    "advanced functional materials": "Advanced Functional Materials",
    "small": "Small",
    "theranostics": "Theranostics",
    "journal of extracellular vesicles": "Journal of Extracellular Vesicles",
    "autophagy": "Autophagy",
    "elife": "eLife",
    # 消化道肿瘤方向
    "cancer research": "Cancer Res",
    "clinical cancer research": "Clin Cancer Res",
    "british journal of cancer": "Br J Cancer",
    "international journal of cancer": "Int J Cancer",
    "cancer letters": "Cancer Lett",
    "gastric cancer": "Gastric Cancer",
    "esophageal diseases": "Esophageal Dis",
    "colorectal disease": "Colorectal Dis",
    # 外泌体方向
    "journal of extracellular vesicles": "J Extracell Vesicles",
    "exosome journal": "Exosome J",
    "extracellular vesicles": "Extracell Vesicles",
    # 结核方向
    "international journal of tuberculosis": "Int J Tuberc Lung Dis",
    "tuberculosis": "Tuberculosis",
    "clinical infectious diseases": "Clin Infect Dis",
    "emerging microbes": "Emerg Microbes Infect",
    "lancet infectious diseases": "Lancet Infect Dis",
    # 微流控方向
    "lab on a chip": "Lab Chip",
    "microfluidics and nanofluidics": "Microfluid Nanofluid",
    "sensors and actuators": "Sens Actuators B",
    "microsystems": "Microsyst Technol",
    # 纳米诊断方向
    "nanoscale": "Nanoscale",
    "nanomedicine": "Nanomedicine",
    "chemical communications": "Chem Commun",
    "chemical science": "Chem Sci",
    "chemical engineering journal": "Chem Eng J",
    "coordination chemistry reviews": "Coord Chem Rev",
    "biomaterials": "Biomaterials",
    "nano today": "Nano Today",
    "nano letters": "Nano Lett",
    "acs central science": "ACS Cent Sci",
}


def _load_read_papers(output_dir: str) -> set[str]:
    """加载已读文献 PMID 集合。"""
    path = os.path.join(output_dir, "read_papers.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_read_papers(pmids: list[str], output_dir: str):
    """保存新推荐的 PMID 到已读记录。"""
    path = os.path.join(output_dir, "read_papers.json")
    existing = _load_read_papers(output_dir)
    existing.update(pmids)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sorted(existing), f, ensure_ascii=False, indent=2)


def fetch_daily_papers(total: int = 3, output_dir: str = "") -> dict[str, list[dict]]:
    """每日精选 total 篇高质量文献，领域错开，CNS 优先，排除已读。

    策略：
    1. 每个领域抓取近30天候选文献
    2. 排除已推荐过的文献
    3. 按 CNS 正刊 > CNS 子刊 > 高影响力期刊 > 其他 排序
    4. 轮流选稿，确保领域错开
    """
    read_pmids = _load_read_papers(output_dir) if output_dir else set()
    if read_pmids:
        print(f"  已读文献 {len(read_pmids)} 篇，将自动排除")

    date_from = (datetime.now() - timedelta(days=LOOKBACK_DAYS)).strftime("%Y/%m/%d")
    date_to = datetime.now().strftime("%Y/%m/%d")

    print(f"  检索时间范围: {date_from} ~ {date_to} (近{LOOKBACK_DAYS}天)\n")

    # 每个领域抓取候选
    candidates = {}
    for domain, keywords in DOMAIN_QUERIES.items():
        papers = _fetch_domain_papers(keywords, date_from, date_to, max_results=100)
        if papers:
            # 排除已读文献
            if read_pmids:
                papers = [p for p in papers if p["pmid"] not in read_pmids]
            ranked = _rank_papers(papers)
            # 统计 CNS 命中数
            cns_count = sum(1 for p in ranked if _journal_tier(p) <= 1)
            candidates[domain] = ranked
            print(f"  [{domain}] 获取 {len(ranked)} 篇候选，其中 CNS 系列 {cns_count} 篇")
        else:
            print(f"  [{domain}] 近{LOOKBACK_DAYS}天无文献")

    if not candidates:
        return {}

    # 轮流选稿：每个领域先选1篇，再选第2篇，直到够数
    selected = {d: [] for d in candidates}
    used_pmids = set()
    round_num = 0
    count = 0

    while count < total:
        added = False
        for domain in candidates:
            if count >= total:
                break
            round_papers = [p for p in candidates[domain] if p["pmid"] not in used_pmids]
            if round_num < len(round_papers):
                paper = round_papers[round_num]
                selected[domain].append(paper)
                used_pmids.add(paper["pmid"])
                count += 1
                added = True
        if not added:
            break
        round_num += 1

    return {d: ps for d, ps in selected.items() if ps}


def _journal_tier(paper: dict) -> int:
    """判断期刊等级: 0=CNS正刊, 1=CNS子刊, 2=高影响力, 3=其他。"""
    j_lower = paper.get("journal", "").lower().strip()
    a_lower = paper.get("journal_abbrev", "").lower().strip()

    # 精确匹配：期刊名必须完全匹配或以关键词开头
    # Tier 0: CNS 正刊 - 要求期刊名就是 "nature", "science", "cell"（不能是 "xxx science"）
    tier0_exact = {"nature", "science", "cell"}
    for kw in tier0_exact:
        if j_lower == kw or a_lower == kw:
            return 0

    # Tier 1: CNS 子刊 - 精确匹配期刊名列表
    tier1_journals = {
        # Nature 系列
        "nature", "nature medicine", "nature biotechnology", "nature methods",
        "nature genetics", "nature cell biology", "nature immunology",
        "nature neuroscience", "nature nanotechnology", "nature chemistry",
        "nature materials", "nature communications", "nature reviews",
        "nature structural", "nature ecology", "nature aging", "nature cancer",
        "nature metabolism", "nature cardiovascular", "nature mental health",
        "nature chemical biology", "nature biomedical engineering",
        "nature machine intelligence",
        # Cell 系列
        "cell", "cell reports", "cell metabolism", "cell stem cell",
        "cell systems", "cell chemical biology", "cell genomics",
        "cell host", "cell host & microbe", "cell reports medicine",
        "cell reports methods",
        "molecular cell", "cancer cell", "cancer discovery",
        "immunity", "neuron", "current biology", "chem", "joule", "matter",
        "iscience",
        # Science 系列
        "science", "science advances", "science translational medicine",
        "science immunology", "science signaling", "science robotics",
        # 其他顶刊
        "lancet", "the lancet", "new england journal of medicine",
        "the new england journal of medicine", "jama", "pnas",
        "proceedings of the national academy of sciences",
        "proceedings of the national academy of sciences of the united states of america",
        "elife", "blood", "gut",
    }
    # 前缀匹配（用于 Lancet 子刊如 "The Lancet. Infectious diseases"）
    tier1_prefixes = [
        "nature ", "the lancet", "lancet ", "science ",
    ]
    # 精确匹配
    if j_lower in tier1_journals or a_lower in tier1_journals:
        return 1
    # 前缀匹配（Lancet 子刊等）
    for prefix in tier1_prefixes:
        if j_lower.startswith(prefix) or a_lower.startswith(prefix):
            return 1

    # Tier 2: 高影响力 - 包含匹配
    for kw in CNS_TIER2:
        if kw in j_lower or kw in a_lower:
            return 2

    return 3


def _rank_papers(papers: list[dict]) -> list[dict]:
    """按期刊等级排序: CNS正刊 > CNS子刊 > 高影响力 > 其他。有摘要的优先。"""
    def _score(paper: dict) -> tuple:
        tier = _journal_tier(paper)
        has_abstract = 0 if paper.get("abstract") else 1
        return (tier, has_abstract)

    return sorted(papers, key=_score)


def _fetch_domain_papers(keywords: list[str], date_from: str, date_to: str, max_results: int = 100) -> list[dict]:
    """单个领域的文献抓取。"""
    kw_query = " OR ".join(f'"{kw}"' for kw in keywords)
    query = f"({kw_query}) AND ({date_from}[EDAT] : {date_to}[EDAT])"

    search_params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retmode": "json",
        "sort": "relevance",
    }

    try:
        resp = requests.get(ESEARCH_URL, params=search_params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"  检索失败: {e}")
        return []

    pmids = data.get("esearchresult", {}).get("idlist", [])
    if not pmids:
        return []

    return _fetch_details(pmids)


def _fetch_details(pmids: list[str]) -> list[dict]:
    """通过 efetch 获取文献详细信息。"""
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
    }

    try:
        resp = requests.get(EFETCH_URL, params=params, timeout=60)
        resp.raise_for_status()
    except Exception as e:
        print(f"  获取详情失败: {e}")
        return []

    root = ET.fromstring(resp.text)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        paper = _parse_article(article)
        if paper:
            papers.append(paper)
    return papers


def _parse_article(article) -> dict | None:
    """解析单篇文献 XML，提取作者、单位、通讯作者、实验方法标签。"""
    try:
        medline = article.find(".//MedlineCitation")
        art = medline.find(".//Article")

        pmid = medline.findtext(".//PMID", "")
        title = art.findtext(".//ArticleTitle", "")

        # 摘要
        abstract_parts = []
        for abs_text in art.findall(".//Abstract/AbstractText"):
            label = abs_text.get("Label", "")
            text = abs_text.text or ""
            if label:
                abstract_parts.append(f"{label}: {text}")
            else:
                abstract_parts.append(text)
        abstract = " ".join(abstract_parts)

        # 作者 + 单位
        authors = []
        first_affiliation = ""
        last_author = ""
        for author in art.findall(".//AuthorList/Author"):
            last = author.findtext("LastName", "")
            first = author.findtext("ForeName", "")
            if not last:
                continue
            authors.append(f"{last} {first}".strip())
            # 提取单位
            affs = author.findall(".//AffiliationInfo/Affiliation")
            aff_str = affs[0].text if affs else ""
            if not first_affiliation and aff_str:
                first_affiliation = aff_str
            last_author = f"{last} {first}".strip()

        # 通讯作者（通常最后一位作者，或有 CorrespondingAuthor 标记）
        corresponding = last_author  # 默认最后一位

        journal = art.findtext(".//Journal/Title", "")
        journal_abbrev = art.findtext(".//Journal/ISOAbbreviation", "")

        doi = ""
        for eid in article.findall(".//PubmedData/ArticleIdList/ArticleId"):
            if eid.get("IdType") == "doi":
                doi = eid.text or ""
                break

        pub_date = art.findtext(".//ArticleDate/Year", "")
        if not pub_date:
            pd = art.find(".//Journal/JournalIssue/PubDate/Year")
            pub_date = pd.text if pd is not None else ""

        pub_month = art.findtext(".//ArticleDate/Month", "")
        pub_day = art.findtext(".//ArticleDate/Day", "")

        # 期刊等级标签
        tier = _journal_tier({
            "journal": journal,
            "journal_abbrev": journal_abbrev,
        })
        tier_label = ["CNS正刊", "CNS子刊", "高影响力期刊", "其他"][tier]

        # 自动标注实验方法
        methods_tags = _extract_methods_tags(title + " " + abstract)

        return {
            "pmid": pmid,
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "first_author": authors[0] if authors else "",
            "corresponding_author": corresponding,
            "affiliation": first_affiliation,
            "journal": journal,
            "journal_abbrev": journal_abbrev,
            "doi": doi,
            "pub_date": pub_date,
            "methods_tags": methods_tags,
            "pub_month": pub_month,
            "pub_day": pub_day,
            "journal_tier": tier,
            "tier_label": tier_label,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        }
    except Exception as e:
        print(f"  解析失败: {e}")
        return None


def _extract_methods_tags(text: str) -> list[str]:
    """从标题和摘要中自动识别实验方法标签。"""
    import re
    text_lower = text.lower()

    # 核心技术关键词库（关键词 → 中文标签）
    METHODS_DB = {
        # 组学技术
        "single-cell rna": "scRNA-seq（单细胞转录组）",
        "scrna-seq": "scRNA-seq（单细胞转录组）",
        "single cell rna": "scRNA-seq（单细胞转录组）",
        "single-cell sequencing": "单细胞测序",
        "spatial transcriptomics": "空间转录组学",
        "spatial proteomics": "空间蛋白质组学",
        "rna-seq": "RNA-seq（转录组测序）",
        "transcriptomics": "转录组学",
        "proteomics": "蛋白质组学",
        "metabolomics": "代谢组学",
        "lipidomics": "脂质组学",
        "metagenomics": "宏基因组学",
        "16s rrna": "16S rRNA 基因测序",
        "16s ribosomal": "16S rRNA 基因测序",
        "multi-omics": "多组学整合分析",
        "multiomics": "多组学整合分析",
        "multi-omic": "多组学整合分析",
        # 分子生物学
        "crispr": "CRISPR 基因编辑",
        "crispr-cas9": "CRISPR-Cas9",
        "gene knockout": "基因敲除",
        "sirna": "siRNA 基因沉默",
        "shrna": "shRNA 基因沉默",
        "rt-pcr": "RT-PCR",
        "rt-qpcr": "RT-qPCR",
        "quantitative pcr": "RT-qPCR",
        "western blot": "Western Blot",
        "immunoblot": "Western Blot",
        "co-immunoprecipitation": "Co-IP（免疫共沉淀）",
        "co-ip": "Co-IP（免疫共沉淀）",
        "chromatin immunoprecipitation": "ChIP（染色质免疫沉淀）",
        "chip-seq": "ChIP-seq",
        # 细胞生物学
        "flow cytometry": "流式细胞术",
        "facs": "FACS（流式分选）",
        "confocal": "共聚焦显微镜",
        "electron microscopy": "电子显微镜",
        "cryo-em": "冷冻电镜（Cryo-EM）",
        "cryo-electron": "冷冻电镜（Cryo-EM）",
        "atomic force": "原子力显微镜（AFM）",
        "super-resolution": "超分辨显微镜",
        "live-cell imaging": "活细胞成像",
        "immunofluorescence": "免疫荧光",
        "immunohistochemistry": "免疫组化（IHC）",
        "ihc": "免疫组化（IHC）",
        "immunocytochemistry": "免疫细胞化学",
        "fish": "FISH（荧光原位杂交）",
        # 纳米/微流控
        "microfluidics": "微流控技术",
        "microfluidic": "微流控技术",
        "nanoparticle tracking": "NTA（纳米颗粒跟踪分析）",
        "nta": "NTA（纳米颗粒跟踪分析）",
        "dynamic light scattering": "DLS（动态光散射）",
        "dls": "DLS（动态光散射）",
        "nanopore": "纳米孔测序",
        "biosensor": "生物传感器",
        "lateral flow": "侧流免疫层析",
        "elisa": "ELISA",
        "enzyme-linked": "ELISA",
        # 动物模型
        "xenograft": "裸鼠成瘤模型",
        "patient-derived": "PDX（人源肿瘤异种移植）",
        "pdx": "PDX（人源肿瘤异种移植）",
        "organoid": "类器官",
        "zebrafish": "斑马鱼模型",
        "mouse model": "小鼠模型",
        "in vivo": "体内实验",
        "in vitro": "体外实验",
        # 临床研究
        "randomized controlled": "随机对照试验（RCT）",
        "randomised controlled": "随机对照试验（RCT）",
        "clinical trial": "临床试验",
        "meta-analysis": "荟萃分析",
        "systematic review": "系统评价",
        "cohort": "队列研究",
        "case-control": "病例对照研究",
        "liquid biopsy": "液体活检",
        "ctdna": "ctDNA（循环肿瘤DNA）",
        # 结构生物学
        "x-ray crystallography": "X射线晶体学",
        "nmr": "NMR（核磁共振）",
        "mass spectrometry": "质谱分析",
        # 其他
        "machine learning": "机器学习",
        "deep learning": "深度学习",
        "artificial intelligence": "人工智能",
        "mendelian randomization": "孟德尔随机化",
    }

    tags = []
    for keyword, label in METHODS_DB.items():
        if keyword in text_lower and label not in tags:
            tags.append(label)

    return tags


if __name__ == "__main__":
    results = fetch_daily_papers(total=3)
    for domain, papers in results.items():
        print(f"\n=== {domain} ({len(papers)}篇) ===")
        for p in papers:
            print(f"  [{p['tier_label']}] {p['title'][:60]}... [{p['journal']}]")
            print(f"    方法: {', '.join(p.get('methods_tags', []))}")
