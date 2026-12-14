# D10 正式留出集数据卡（d10-formal-v1）

- 版本：`d10-formal-v1`
- 冻结日期：2026-11-27
- 语料：`data/D10-corpus-candidate-v1.zip`（ZIP SHA-256 `38f579929f52495a6303338dfaf17f49f551c4eb7f006bd9fc60acb6f3bbb2ff`）
- 清单：ZIP 内 `manifest.jsonl`（SHA-256 `8282fdd9d13d7a33281be2a4c330559e87aa5739216077094b319af7bbfd8674`）
- 问题：`experiments/questions_test.jsonl`（30 题）
- 金标准：`experiments/gold_test.jsonl`（30 行）
- 证据索引：`experiments/evidence_ref.jsonl`（E014–E033，20 条）
- 校验器：`experiments/validate_dataset.py`
- 重叠报告：`experiments/OVERLAP_REPORT.md`

## 1. 用途

用于 D10 课程实验的**冻结语料回归评测**：在同一份 23 仓库快照上比较 B0–B4 的推荐排序、引用支持、弃权与延迟。正式留出集只用于最终评测，不参与提示词、阈值或代码调参；开发题 Q01–Q06 用于调试和预跑。不得把本数据集当作训练集，也不得把题库中的仓库名当作推荐答案写入提示词。

## 2. 语料组成

| 项目 | 数值 |
| --- | --- |
| 仓库 | 23 |
| 文件 | 27（README / quickstart / 少量官方文档与前端代码） |
| 16 行滑窗块 | 545 |
| 字符数 | 509,410 |
| 语言 | 英文文档为主，问题为中文 |
| 时间 | 所有文件按完整 commit SHA 冻结；快照内保留原始 GitHub URL |

覆盖仓库：`infiniflow/ragflow`、`Mintplex-Labs/anything-llm`、`nomic-ai/gpt4all`、`run-llama/llama_index`、`zylon-ai/private-gpt`、`microsoft/graphrag`、`open-webui/open-webui`、`docling-project/docling`、`HKUDS/LightRAG`、`Unstructured-IO/unstructured`、`langgenius/dify`、`langchain-ai/langchain`、`Cinnamon/kotaemon`、`onyx-dot-app/onyx`、`opendatalab/MinerU`、`langflow-ai/langflow`、`qdrant/qdrant`、`milvus-io/milvus`、`FlowiseAI/Flowise`、`deepset-ai/haystack`、`jsvine/pdfplumber`、`weaviate/weaviate`、`chroma-core/chroma`。

## 3. 来源、许可证与归属

每一行的 commit 为快照 commit；许可证以访问日 2026-11-27 的仓库 LICENSE 为准。`NOASSERTION` 不代表无许可证，而是 GitHub 未能映射到标准 SPDX；下表给出实际条款摘要。许可证原文链接仅作导航，正式发布前应再按快照 commit 复核。

| 仓库 | commit（前 12 位） | 快照文件 | 许可证 | 许可证链接 |
| --- | --- | --- | --- | --- |
| `Cinnamon/kotaemon` | `9ad3e4e49aa3` | `README.md` | Apache-2.0 | https://github.com/Cinnamon/kotaemon/blob/main/LICENSE.txt |
| `FlowiseAI/Flowise` | `9291856d1ea4` | `README.md` | Apache-2.0 + enterprise 商业条款 | https://github.com/FlowiseAI/Flowise/blob/main/LICENSE.md |
| `HKUDS/LightRAG` | `97e751e3bf4f` | `README.md` | MIT | https://github.com/HKUDS/LightRAG/blob/main/LICENSE |
| `Mintplex-Labs/anything-llm` | `472b1e3f4715` | `README.md`, `docker/HOW_TO_USE_DOCKER.md`, `server/endpoints/workspaces.js`, `server/utils/chats/stream.js` | MIT | https://github.com/Mintplex-Labs/anything-llm/blob/master/LICENSE |
| `Unstructured-IO/unstructured` | `1ab3be89b689` | `README.md` | Apache-2.0 | https://github.com/Unstructured-IO/unstructured/blob/main/LICENSE.md |
| `chroma-core/chroma` | `1a3ac2c7c623` | `README.md` | Apache-2.0 | https://github.com/chroma-core/chroma/blob/main/LICENSE |
| `deepset-ai/haystack` | `85b8d4e0b833` | `README.md` | Apache-2.0 | https://github.com/deepset-ai/haystack/blob/main/LICENSE |
| `docling-project/docling` | `0f3564c772e0` | `README.md` | MIT | https://github.com/docling-project/docling/blob/main/LICENSE |
| `infiniflow/ragflow` | `91c702e86be3` | `docs/quickstart.mdx` | Apache-2.0 | https://github.com/infiniflow/ragflow/blob/main/LICENSE |
| `jsvine/pdfplumber` | `af4c1b149d73` | `README.md` | MIT | https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt |
| `langchain-ai/langchain` | `8ff3cd30eebf` | `README.md` | MIT | https://github.com/langchain-ai/langchain/blob/master/LICENSE |
| `langflow-ai/langflow` | `21381e5b2964` | `README.md` | MIT | https://github.com/langflow-ai/langflow/blob/main/LICENSE |
| `langgenius/dify` | `c19e1446ba5e` | `README.md` | Modified Apache-2.0（多租户与 LOGO 条件） | https://github.com/langgenius/dify/blob/main/LICENSE |
| `microsoft/graphrag` | `34b2b67ae460` | `README.md` | MIT | https://github.com/microsoft/graphrag/blob/main/LICENSE |
| `milvus-io/milvus` | `8bcbb0770b23` | `README.md` | Apache-2.0 | https://github.com/milvus-io/milvus/blob/master/LICENSE |
| `nomic-ai/gpt4all` | `b666d16db5ae` | `gpt4all-chat/qa_checklist.md`, `gpt4all-bindings/python/docs/gpt4all_desktop/localdocs.md` | MIT | https://github.com/nomic-ai/gpt4all/blob/main/LICENSE.txt |
| `onyx-dot-app/onyx` | `2582a29ef5a5` | `README.md` | MIT Expat + `ee` 目录商业许可 | https://github.com/onyx-dot-app/onyx/blob/main/LICENSE |
| `open-webui/open-webui` | `0666e59d26a4` | `README.md` | Open WebUI License（BSD-3 风格 + 品牌条款） | https://github.com/open-webui/open-webui/blob/main/LICENSE |
| `opendatalab/MinerU` | `097de7f63f54` | `README.md` | Apache-2.0 + 附加条款 | https://github.com/opendatalab/MinerU/blob/master/LICENSE.md |
| `qdrant/qdrant` | `23065a0bf685` | `README.md` | Apache-2.0 | https://github.com/qdrant/qdrant/blob/master/LICENSE |
| `run-llama/llama_index` | `99d7433f6f71` | `README.md` | MIT | https://github.com/run-llama/llama_index/blob/main/LICENSE |
| `weaviate/weaviate` | `cf81225fb834` | `README.md` | BSD-3-Clause + `wl/` 目录企业许可 | https://github.com/weaviate/weaviate/blob/main/LICENSE |
| `zylon-ai/private-gpt` | `2373cc7b9120` | `README.md` | Apache-2.0 | https://github.com/zylon-ai/private-gpt/blob/main/LICENSE |

使用约束：

- 本数据集仅用于课程研究与评测；不复制、不重分发任何仓库的源代码或企业目录内容。
- 快照只含公开文档（README、quickstart、少量公开前端文件），保留原始 URL、commit 与许可证链接，不改变文档含义。
- 对 Dify、Flowise、Onyx、Open WebUI、MinerU、Weaviate 等自定义/附加条款仓库：不得移除或修改其品牌标识，不得用仓库名称或 LOGO 暗示背书；公开再分发前需再次核对许可证。
- 课程仓库可公开 manifest、证据 ID、哈希与复现命令；**原始语料 ZIP 在公开发布前应完成许可证复核**。若不能公开原始文本，使用冻结 URL + 哈希重建，并在提交包中私下提供 ZIP。

## 4. 采集与处理

1. 从 23 个仓库的默认分支按 commit SHA 下载 27 个公开文件，写入 `raw/<owner>/<repo>/<sha>/<path>`。
2. 统一换行（CRLF/CR → LF），计算每文件 SHA-256，写入 `manifest.jsonl`；加载时逐文件校验哈希，不一致即拒绝。
3. 按 16 行滑窗切块，块 ID 为 `C-` + `snapshot_path:start:end` 的 SHA-256 前 20 位；块保留仓库、commit、路径、行号、字节区间与固定 URL。
4. 不抓取 issue、PR、用户主页、邮箱或任何用户生成内容；没有账户、密钥或个人信息进入语料。

## 5. 个人数据（PII）

- 未采集个人数据；语料只含公开仓库文档。
- 未抓取 issue/PR 评论、用户头像、邮箱、IP 或登录信息。
- 文档中可能自然出现公开维护者姓名或项目联系人；这些属于公开文档内容，不作为数据字段使用，也不用于联系或画像。
- 如后续发现需要脱敏的文本，将在 manifest 中标注并替换为 `[redacted]`，同时更新哈希与证据索引。

## 6. 标注与金标准

- 30 题由 52 题候选库中人工挑选：20 个仓库各 1 题 + 5 个对比题（Q41/Q42/Q43/Q47/Q49）+ 5 个证据不足/弃权题（Q44/Q45/Q46/Q48/Q50）。
- 每题拆成 1–3 个 `required_features`，写入完整 `RequirementRevision`（`status=confirmed`，冻结时间 `2026-11-27T00:00:00Z`）；单仓库题的可接受仓库不出现在题面或需求文本中（校验器强制检查）。
- 金标准 `acceptable_repositories` 与 `reference_evidence_ids` 由人工依据冻结 README 行号编写；每条证据在 `evidence_ref.jsonl` 中保存 commit、路径、行号、固定 URL 与原文。
- 5 个弃权题只允许“冻结片段不足以确认”，不得把相邻能力（容器、CLI、可下载产物、Cloud 服务）当作目标能力证据。
- 当前为 AI 辅助起草 + 人工逐条核对；正式跑后另对参与评分的引用做了 48 对（20.1%）分层抽样初筛，由助手执行（44/48 语义支持，0 个假阳性），**不等同独立人工复核**；用户/助教复核后可升级为 `d10-formal-v1.1`。
- 没有模型生成的金标准；LLM 仅用于后续被测系统的推理，不参与标签编写。

## 7. 去重与重叠

详见 `OVERLAP_REPORT.md`。摘要：

- 开发集 Q01–Q06 与正式集 30 题的归一化题面/需求文本重复数为 **0**。
- 从 52 题候选中移除 16 题：14 道同仓库备选题（含 Q31 反向“默认要求登录”题）、Q51（与开发题 Q01 近似重复）、Q52（与 Q15/Q41/Q47 的 OCR/引用定位重叠）。
- 正式集一仓库一题，避免 AnythingLLM 等长文档仓库因题量过多主导指标。
- 语料共享是设计使然：正式题与开发题使用同一冻结快照，但问题、来源范围和金标准不相交；正式题从未在 dev 预跑中使用。

## 8. 已知偏差与限制

- **语言错配**：英文 README、中文问题，BM25 依赖少量英文技术词，dense 检索承担跨语言匹配；这会压低 B0/B1，放大 B2+ 的收益。
- **仓库不均衡**：AnythingLLM 140 块、MinerU 71 块，而 chroma/langchain/graphrag 仅 5 块；检索先验偏向长文档仓库。
- **证据密度不均**：部分仓库一句话覆盖多个能力，部分需要跨段拼接；单块 16 行窗口可能截断长证据。
- **闭世界假设**：只在这 23 个仓库中推荐；语料外可能存在更合适的项目，金标准不覆盖。
- **弃权题是“证据不足”而非“能力不存在”**：Q44–Q50 测试的是冻结片段是否足以确认，不是断言产品绝对没有该功能。
- **单标注风险**：金标准尚未双人独立标注；引用支持已完成 48 对助手初筛，独立人工复核与双标注一致性仍待完成。
- **时间性**：README 会变化；所有结论只对 2026-11-27 的 commit 成立。
- **许可证风险**：自定义/附加条款仓库的文档再分发需复核；公开原始 ZIP 前必须完成法务确认。

## 9. 校验与加载

```bash
cd work/nlp-slave
PYTHONPATH=backend python experiments/validate_dataset.py
```

校验器会拒绝：哈希不符、块数变化、题目/金标准 ID 不匹配、schema 不合格、未确认 revision、重复 ID、来源范围不在语料、可接受仓库不在语料、证据缺失/行号越界/原文不符、开发集与正式集重复、单仓库题泄漏金标准仓库名、弃权题未限定范围等。通过时写出 `experiments/validation_report.json`。

最小加载示例：

```python
import json, zipfile
questions = [json.loads(x) for x in open('experiments/questions_test.jsonl', encoding='utf-8')]
gold = [json.loads(x) for x in open('experiments/gold_test.jsonl', encoding='utf-8')]
with zipfile.ZipFile('data/D10-corpus-candidate-v1.zip') as z:
    manifest = [json.loads(x) for x in z.read('manifest.jsonl').decode().splitlines()]
```

## 10. 维护与变更

- 任何题面、需求项、可接受仓库或证据行号变更都必须提升数据集版本号，并重跑校验器。
- 语料文件、commit 或哈希变更视为新语料版本，不得静默替换。
- 许可证或归属信息变更时同步更新本卡与 `THIRD_PARTY_NOTICES`（如后续新增）。
- 维护者：ProjectPilot 课程实验组；发布由用户本人确认，不自动推送 GitHub。