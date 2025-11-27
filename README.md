# my-project
# Phylo Pruner

一个用于修剪进化树并生成 iTOL 注释的命令行工具，基于 Python 3.9 与 [ete3](http://etetoolkit.org/).

## 环境准备
下面的命令会创建 `phylo_env` 环境并安装依赖：
```bash
conda create -n phylo_env python=3.9
conda activate phylo_env
conda install -c etetoolkit ete3
```

## 快速开始
1. 将仓库克隆到本地并进入目录：
   ```bash
   git clone <your-repo-url>
   cd <your-repo-name>
   ```
2. 确保脚本可执行（仓库已设置，可再次执行以防权限丢失）：
   ```bash
   chmod +x phylo_pruner.py
   ```
3. 更新（或初始化）NCBI 本地数据库文件：
   ```bash
   python phylo_pruner.py update-db --db-path ./ncbi_taxa.sqlite
   ```
4. 按需求准备一棵 Newick 格式的树（示例：`Insecta_v1.nwk`）与需保留叶节点的列表文件（示例：`keep_list.txt`）。
5. 执行剪枝并生成 iTOL 注释：
   ```bash
   python phylo_pruner.py prune \
     --input Insecta_v1.nwk \
     --output pruned_primates.nwk \
     --db-path ./ncbi_taxa.sqlite \
     --file keep_list.txt \
     --itol itol_annotation.txt \
     --rank family
   ```

## 功能说明
- **自动 TaxID 解析**：接受数字 TaxID 或学名/俗名并尝试解析；解析失败时会回退到直接字符串匹配。
- **分级标注**：生成 iTOL 颜色条注释，默认按照门 (`phylum`) 级别，可通过 `--rank` 选择 `class/order/family/genus/species`。
- **数据库自动更新**：`update-db` 子命令可在本地创建/更新 NCBI taxonomy 数据库。

## 常见参数
- `--input`：输入 Newick 树文件路径。
- `--output`：剪枝后的树输出路径。
- `--db-path`：NCBI taxonomy SQLite 数据库路径。
- `--taxids`：在命令行直接提供的一个或多个 ID/名称。
- `--file`：包含需保留 ID/名称的文本文件，每行一个。
- `--itol`：若提供，则生成对应的 iTOL 颜色条注释文件。
- `--rank`：选择注释的分类学级别，默认为 `phylum`。

## 许可证
本项目在 MIT 许可证下发布，详见仓库根目录的 `LICENSE` 文件（如有）。
