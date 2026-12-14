# D10 开发集/正式留出集重叠报告

- 日期：2026-11-27
- 开发集：`experiments/questions_dev.jsonl`（Q01–Q06，6 题）
- 正式留出集：`experiments/questions_test.jsonl`（30 题）
- 语料：`data/D10-corpus-candidate-v1.zip`（23 仓库，545 块）
- 复现：`python experiments/validate_dataset.py` + 本文末尾的检查脚本

## 1. 去重方法

1. 对题面、`project_topic`、`project_description` 与每个 `required_features` 文本做归一化：转小写、删除所有非字母数字字符（含中英文标点与空白）。
2. 先查**精确重复**：正式集的题面不得等于任一开发题题面/主题；正式集的需求项不得等于任一开发需求项。
3. 再查**集合重复**：30 题的题面两两唯一，需求项集合两两唯一。
4. 检查**金标准泄漏**：单仓库正式题的题面不得出现其可接受仓库全名；对比题按设计同时出现两个候选仓库名，不算泄漏。
5. 人工语义复核：对“引用”“Docker/网页”“文件上传”等相近能力，逐题确认仓库、范围和通过条件不同；相近主题保留为不同能力的覆盖，不按重复删除。

## 2. 结果

| 检查 | 结果 |
| --- | --- |
| 开发题数 | 6 |
| 正式题数 | 30 |
| 题面精确重复 | **0** |
| 需求项精确重复 | **0** |
| 正式题内部题面重复 | **0** |
| 正式题内部需求集合重复 | **0** |
| 单仓库题金标准仓库名泄漏 | **0**（校验器强制） |
| 语料块重复 | 无；块 ID 由路径+窗口位置哈希生成，545 个唯一 |

## 3. 从 52 题候选库移除的 16 题

| 题号 | 类型 | 移除原因 |
| --- | --- | --- |
| Q07 | 同仓库备选（llama_index） | 与 Q08 同仓库，保留 Q08 的双条件题 |
| Q10 | 同仓库备选（graphrag） | 与 Q11 同仓库，保留 Q11 的“知识图谱 + CLI”双条件题 |
| Q12 | 同仓库备选（Open WebUI） | 与 Q13 同仓库，保留 Q13 的镜像依赖题 |
| Q14 | 同仓库备选（Docling） | 与 Q15 同仓库，保留 Q15 的本地隔离 + OCR 题 |
| Q16 | 同仓库备选（LightRAG） | 与 Q17 同仓库，保留 Q17 的上下文 + RAGAS + Langfuse 题 |
| Q18 | 同仓库备选（Unstructured） | 与 Q19 同仓库，保留 Q19 的多架构镜像题 |
| Q20 | 同仓库备选（Dify） | 与 Q21 同仓库，保留 Q21 的 PDF/PPT + RAG 题 |
| Q22 | 同仓库备选（LangChain） | 与 Q23 同仓库，保留 Q23 的组件替换 + 快速试验题 |
| Q24 | 同仓库备选（Kotaemon） | 与 Q25 同仓库，保留 Q25 的界面解析 + 多文档图表题 |
| Q26 | 同仓库备选（Onyx） | 与 Q27 同仓库，保留 Q27 的可下载产物题 |
| Q28 | 同仓库备选（MinerU） | 与 Q29 同仓库，保留 Q29 的按页/块 + 引用定位题 |
| Q31 | 同仓库备选（Langflow） | 反向“默认要求登录”题，不是合理的推荐需求；保留 Q30 的 Docker + 浏览器题 |
| Q33 | 同仓库备选（Qdrant） | 与 Q32 同仓库，保留 Q32 的稠密/稀疏题 |
| Q37 | 同仓库备选（Haystack） | 与 Q36 同仓库，保留 Q36 的循环/分支/条件题 |
| Q51 | 多仓库正例 | 与开发题 Q01 近似重复（同仓库、同网页 PDF 上传问答需求） |
| Q52 | 偏好排序题 | 与 Q15/Q41/Q47 的 OCR、引用定位、扫描 PDF 主题重叠；不计入 30 题 |

保留原则：每个仓库恰好 1 题，优先选择**双条件或多证据**的题；对比题与弃权题独立保留，用于测试证据区分和弃权。

## 4. 语料重叠说明

开发题与正式题共用同一冻结语料，这是回归评测的设计要求，不是数据泄漏：

- 开发题 Q01–Q06 的来源仓库（RAGFlow、AnythingLLM、GPT4All）也在 23 仓库语料中；正式题不使用这些仓库的题面或证据。
- 正式题的证据 ID 从 E014 开始（E014–E033），开发题使用 E001–E013；两套证据索引不相交。
- 正式题从未在 dev 预跑（`results/live-dev-20261127`）中出现；预跑只覆盖 Q01–Q06。
- 没有使用任何外部评测集，因此不存在与外部测试集的题目重叠；本数据集不用于训练。

## 5. 语义相近但保留的题

| 题对 | 关系 | 处理 |
| --- | --- | --- |
| Q09 ↔ dev Q02 | 都涉及“引用” | Q02 要求 RAGFlow 的原文引用打开；Q09 要求 private-gpt 的 citations + agentic RAG。仓库与需求不同，保留 |
| Q13/Q30 ↔ dev Q01/Q03 | 都涉及网页/Docker | 开发题是 PDF 上传问答；正式题是镜像依赖或 Docker 打开工作流。场景不同，保留 |
| Q41/Q44/Q45/Q52 | 都涉及扫描 PDF/OCR | Q52 已移除；Q41 是对比选型，Q44 是 Onyx 导出，Q45 是 Open WebUI OCR，范围不同 |
| Q43/Q47 | 都涉及检索上下文/引用 | Q43 比较 LightRAG/Kotaemon 的上下文 + RAGAS；Q47 比较 MinerU/Docling 的按页/块引用定位，保留 |

## 6. 局限

- 精确归一化只能发现字面重复；语义重复依靠人工复核，未做向量相似度聚类。
- 30 题中 5 题是弃权题，5 题是对比题，正例覆盖率不等于真实用户分布。
- 金标准为用户 20% 抽样复核前的版本；复核后如发现重复或歧义，将提升数据集版本号并重跑校验器。

## 7. 复现检查

```bash
cd work/nlp-slave
PYTHONPATH=backend python experiments/validate_dataset.py
```

校验器输出 `questions: 30 / gold: 30 / evidence: 20 / errors: []` 即通过。上表的精确重复计数可由以下脚本复核：

```python
import json, re
norm = lambda t: re.sub(r'[\W_]+', '', t.lower(), flags=re.UNICODE)
dev = [json.loads(x) for x in open('experiments/questions_dev.jsonl', encoding='utf-8')]
test = [json.loads(x) for x in open('experiments/questions_test.jsonl', encoding='utf-8')]
dev_topics = {norm(r['revision']['requirements']['project_topic'] or '') for r in dev}
dev_features = {norm(x) for r in dev for x in (r['revision']['requirements']['required_features'] or [])}
print([r['question_id'] for r in test
       if norm(r['question']) in dev_topics
       or any(norm(x) in dev_features for x in r['revision']['requirements']['required_features'])])
```