#!/usr/bin/env python3
import argparse
import sys
import logging
from typing import List, Optional
from ete3 import Tree, NCBITaxa

# --- 配置与常量 ---
VALID_RANKS = ["phylum", "class", "order", "family", "genus", "species"]

ITOL_HEADER = """
DATASET_COLORSTRIP
SEPARATOR COMMA
DATASET_LABEL,{label}
COLOR,#ff0000
STRIP_WIDTH,25
MARGIN,0
SHOW_INTERNAL,0
STRIP_LABEL_POSITION,center
SHOW_LABELS,1
DATA
"""

COLORS = [
    "#e6194b", "#3cb44b", "#ffe119", "#4363d8", "#f58231",
    "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#fabebe"
]

# --- 日志设置 ---
def setup_logging(verbosity: int, log_file: str = None):
    level = logging.INFO if verbosity == 1 else logging.DEBUG
    logger = logging.getLogger()
    logger.setLevel(level)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')

    ch = logging.StreamHandler(sys.stderr)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    if log_file:
        fh = logging.FileHandler(log_file)
        fh.setFormatter(formatter)
        logger.addHandler(fh)

    return logger

# --- 核心逻辑类 ---
class TaxonomyManager:
    def __init__(self, db_path: str = None, auto_update: bool = False):
        self.db_path = db_path
        self._ncbi = None
        self.auto_update = auto_update

    @property
    def ncbi(self):
        if self._ncbi is None:
            self._ncbi = NCBITaxa(dbfile=self.db_path)
            if self.auto_update:
                logging.info("正在更新 NCBI 数据库...")
                self._ncbi.update_taxonomy_database()
        return self._ncbi

    def resolve_taxids(self, identifiers: List[str]) -> List[int]:
        valid_taxids = []
        names = []

        for i in identifiers:
            i = str(i).strip()
            if not i:
                continue
            if i.isdigit():
                valid_taxids.append(int(i))
            else:
                names.append(i)

        if names:
            try:
                name_map = self.ncbi.get_name_translator(names)
            except:
                name_map = {}

            for taxlist in name_map.values():
                valid_taxids.extend(taxlist)

            missed = len(names) - len(name_map)
            if missed > 0:
                logging.warning(f"注意：有 {missed} 个名称无法在数据库中找到。")

        return list(set(valid_taxids))

# --- 新增强版本：自动 fallback 名称匹配 ---
def prune_workflow(args):
    mgr = TaxonomyManager(db_path=args.db_path)

    # --- 读取用户目标列表 ---
    targets = []
    if args.taxids:
        targets.extend(args.taxids)
    if args.file:
        with open(args.file) as f:
            targets.extend([line.strip() for line in f if line.strip()])

    if not targets:
        logging.error("未提供任何目标 ID 或名称。")
        sys.exit(1)

    # --- 解析成 TaxID（可能为空，不影响 fallback） ---
    target_taxids = mgr.resolve_taxids(targets)
    logging.info(f"成功解析 TaxID 数量：{len(target_taxids)}（部分名称可能无法解析，将 fallback 字符串匹配）")

    # --- 加载树 ---
    logging.info(f"加载进化树: {args.input}")
    try:
        t = Tree(args.input, format=1)
    except Exception as e:
        logging.error(f"加载树文件失败: {e}")
        sys.exit(1)

    # --- 匹配叶节点 ---
    leaves_to_keep = []
    leaf_count = 0

    logging.info("正在分析树节点...")

    for leaf in t.get_leaves():
        leaf_count += 1
        name = leaf.name.strip()
        tid = None

        # 情况1：名字是纯数字（TaxID）
        if name.isdigit():
            tid = int(name)

        # 情况2：尝试 NCBI 名称解析
        else:
            resolved = mgr.resolve_taxids([name])
            if resolved:
                tid = resolved[0]

        # 情况3：自动 fallback：直接名称匹配
        if name in targets:
            leaves_to_keep.append(leaf)
            continue

        # 情况4：TaxID 能匹配
        if tid and tid in target_taxids:
            leaves_to_keep.append(leaf)
            leaf.add_features(taxid=tid)

    # --- 错误检查 ---
    if not leaves_to_keep:
        logging.error("错误：树中没有任何节点匹配你的目标列表（即使 fallback）。")
        sys.exit(1)

    logging.info(f"树中共有 {leaf_count} 个叶节点，将保留 {len(leaves_to_keep)} 个。")

    # --- 执行剪枝 ---
    t.prune(leaves_to_keep, preserve_branch_length=True)
    t.write(outfile=args.output, format=1)
    logging.info(f"剪枝完成！文件已保存至：{args.output}")

    # --- 生成 iTOL 注释（如果需要） ---
    if args.itol:
        logging.info("正在生成 iTOL 注释文件...")
        with open(args.itol, 'w') as f:
            f.write(ITOL_HEADER.format(label=args.rank))
            f.write("\n")

            color_map = {}
            color_idx = 0

            for leaf in t.get_leaves():
                name = leaf.name
                group = "Unclassified"

                if hasattr(leaf, "taxid"):
                    group = mgr.get_rank_name(leaf.taxid, args.rank) or "Unclassified"

                if group not in color_map:
                    color_map[group] = COLORS[color_idx % len(COLORS)]
                    color_idx += 1

                color = color_map[group]
                f.write(f"{name},{color},{group}\n")

        logging.info(f"iTOL 注释已保存：{args.itol}")

# --- 主入口 ---
def main():
    parser = argparse.ArgumentParser(description="Phylo-Pruner: 进化树修剪与注释工具（增强版）")
    subparsers = parser.add_subparsers(dest="command")

    p_db = subparsers.add_parser("update-db")
    p_db.add_argument("--db-path", required=True)

    p_prune = subparsers.add_parser("prune")
    p_prune.add_argument("-i", "--input", required=True)
    p_prune.add_argument("-o", "--output", required=True)
    p_prune.add_argument("--db-path", required=True)
    p_prune.add_argument("--taxids", nargs="+")
    p_prune.add_argument("--file")
    p_prune.add_argument("--itol")
    p_prune.add_argument("--rank", default="phylum", choices=VALID_RANKS)

    args = parser.parse_args()
    setup_logging(1)

    if args.command == "update-db":
        TaxonomyManager(db_path=args.db_path, auto_update=True).ncbi
    elif args.command == "prune":
        prune_workflow(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

