# AdvisorStyle Agent

Turn feedback on one draft into writing guidance for the next. AdvisorStyle
keeps a local record of edits, lets you review each proposed rule, and uses
approved guidance to prepare revision prompts in English or Chinese.

![Streamlit](https://img.shields.io/badge/UI-Streamlit-ff4b4b)
![Zotero metadata](https://img.shields.io/badge/Zotero-pasted%20metadata-2563eb)
![Codex Skills](https://img.shields.io/badge/Codex-skills-7c3aed)
![Domain Agnostic](https://img.shields.io/badge/framework-domain%20agnostic-16a34a)

[Quick start](#quick-start) · [Review batches](#review-batches) · [Tests](#tests) · [中文说明](#中文说明)

## Try a fictional edit

| Step | Example |
|---|---|
| Original | Both were scored twice. |
| Edited | The short and long responses were each scored twice. |
| Candidate rule | Name the two groups before using “both”. |
| Scope | English methods sections comparing two groups |
| Confidence | Low. A single edit resolved an ambiguity. |

Run the app and open **Build Supervisor Profile → Review candidate rules**.
The default example shows the [source and reasoning](templates/example_review_batch.json).
Try **Rewrite Academic Draft** before and after confirming the rule. Only the
second prompt should include the new guidance. The bundled example stays unchanged.

The app runs locally without an API key. It prepares prompts for review and
accepts pasted Zotero metadata. It does not call a model, sync a library or
verify scientific claims. Check prompts for private material before sharing them.

## What This Framework Does

| Memory Layer | Stored In | Purpose |
|---|---|---|
| Pending review | `review_batches/<profile_id>/*.json` | Source index and candidate rules kept separate from active guidance |
| Style memory | `profiles/*.json` | Supervisor writing style, tone, structure, and expressions |
| Revision memory | `revision_memory/*.json` | Patterns learned from original/revised draft pairs |
| Workflow memory | `templates/` | Reusable Zotero + Codex writing workflows |

```text
Zotero / pasted literature
  -> build supervisor profile
  -> update style memory
  -> learn from revisions
  -> retrieve relevant supervisor memory
  -> rewrite academic drafts
  -> update long-term memory
```

## Architecture

```mermaid
flowchart TB
    A["[Zotero] Literature Input<br/>metadata / abstracts / notes"]
    B["[Skills] Local Codex Skills<br/>domain knowledge layer"]
    C["[Framework] AdvisorStyle Framework<br/>Streamlit + prompts + memory helpers"]
    D["[Memory] Persistent Memory<br/>profiles + revision_memory + templates"]
    E["[Draft] Academic Draft"]
    F["[Revision] Profile-aware Revision<br/>style + logic + clarity"]
    G["[Output] Revised Academic Draft"]

    A --> C
    B -. optional domain context .-> C
    C --> D
    D --> F
    E --> F
    F --> G
    F --> D
```

## Core Workflows

### 1. Build Supervisor Profile

Import Zotero metadata, abstracts, notes, BibTeX, or pasted supervisor-authored
text. The framework prepares an analysis prompt. Review the results, then apply confirmed style observations to the local profile.

### 2. Learn From Revisions

Compare an original draft with a revised version or supervisor-edited version.
Confirm the useful revision and supply reviewed rules before saving.
The framework stores reusable revision patterns in
`revision_memory/{supervisor_id}_revision_memory.json`.

Minimal revision learning record:

```text
original_text + revised_text + supervisor_id + notes
  -> observed_changes
  -> reusable_revision_patterns
  -> style_preferences
  -> avoid_patterns
  -> evidence_boundary_notes
  -> revision_memory/*.json
```

### 3. Retrieve Supervisor Memory

Retrieve relevant supervisor memory before revision. The framework uses
English words and Chinese character pairs, simple scoring, and recency preference only. It does not use
embeddings, vector databases, or external APIs.

### 4. Rewrite Academic Drafts

Select a saved supervisor profile, paste a draft, and generate a
profile-aware revision prompt. The framework preserves evidence boundaries and
does not invent sources or data.

### 5. Update Long-term Memory

Review each observation before adding it to a profile. Confirmed rules are
appended without replacing previous entries. The app stores the source and
candidate IDs in the local review history.

## Project Structure

```text
advisor-style-agent/
|-- app.py
|-- README.md
|-- requirements.txt
|-- .env.example
|-- data/
|   `-- .gitkeep
|-- llm/
|   |-- __init__.py
|   |-- memory_retriever.py
|   |-- profile_manager.py
|   |-- prompt_loader.py
|   |-- review_batches.py
|   |-- revision_memory_manager.py
|   |-- rewrite_engine.py
|   |-- style_analyzer.py
|   |-- zotero_metadata_ingestor.py
|   `-- zotero_input.py
|-- profiles/ (local, ignored)
|   `-- .gitkeep
|-- revision_memory/
|   `-- .gitkeep
|-- templates/
|   |-- example_review_batch.json
|   |-- example_supervisor_profile.json
|   |-- supervisor_profile_template.json
|   `-- workflow_memory_template.json
|-- prompts/
|   |-- draft_rewriter.md
|   |-- draft_rewriter_with_profile.md
|   |-- profile_builder.md
|   |-- profile_updater.md
|   |-- revision_memory_updater.md
|   |-- style_analyzer.md
|   `-- zotero_literature_input.md
`-- skills/
    `-- advisor-style-agent-workflow/
        |-- SKILL.md
        `-- agents/
            `-- openai.yaml
```

## Quick Start

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the app:

```bash
python -m streamlit run app.py
```

## Review batches

1. Set the [private memory directory](#private-local-memory-and-migration).
   Give each working profile a distinct ID, such as `demo_lab`.
2. Use the [fictional JSON](templates/example_review_batch.json) as a guide.
   Put your own UTF-8 file under `review_batches/demo_lab/001.json` in the
   private directory. Set `profile_id` to `demo_lab`. Each candidate points
   to a source in the same file. Describe who made an edit, or mark it unknown.
   Record the passage location, evidence, possible rationale, confidence, and
   the language and section where the rule applies.
3. Enter that profile ID in **Build Supervisor Profile**. Inspect the evidence
   and confirm only the rules you want to reuse. Saving a source or a revision
   pair alone adds no inferred style preferences. The original batch stays intact.
4. Add later material as `002.json`, `003.json`, and so on. Use stable source
   IDs, for example a DOI for a paper and a distinct version ID for a marked-up
   draft. The first file in filename order wins for each source ID, ignoring
   case and surrounding spaces. Give candidates unique IDs across batches.

Keyword retrieval supports English and Chinese, including mixed drafts.
Unreviewed batches stay out of rewrite prompts. Older revision records without
approval metadata appear separately as unverified notes.

## Private local memory and migration

By default, runtime memory is stored under the checkout's `profiles/` and
`revision_memory/` directories. They are ignored by Git, including
`example_supervisor_profile.json` if the user saves a working copy.

For stronger isolation, set `ADVISORSTYLE_MEMORY_DIR` to a directory outside
the checkout before launching the app. The app uses that directory's
`profiles/` and `revision_memory/` subdirectories. For example:

```bash
export ADVISORSTYLE_MEMORY_DIR="$HOME/advisor-private-memory"
streamlit run app.py
```

PowerShell:

```powershell
$env:ADVISORSTYLE_MEMORY_DIR = "$HOME\advisor-private-memory"
streamlit run app.py
```

Before updating an existing checkout, preserve any locally edited
`profiles/example_supervisor_profile.json` and other personal records outside
Git. The bundled example has moved to `templates/`; restore your personal
copy to the chosen private memory directory after updating. The application
does not automatically migrate, delete or upload existing personal memory.
Older revision records without explicit approval remain readable as tentative
notes, not confirmed rules.

Git ignore rules prevent accidental adds, but do not remove existing tracked
files or history. Check `git status` and `git ls-files profiles revision_memory data review_batches`
before pushing. Never force-add real drafts, advisor notes or credentials.

## Tests

```bash
python -B -m unittest discover -s tests -v
# Optional: after installing Streamlit
python -B tests/smoke_streamlit.py
```

Tests use synthetic examples and temporary directories, not real research data.

## Zotero + Codex Skills

The GitHub framework stays general-purpose. Use Zotero and local Codex Skills to
bring in external context:

The current prototype supports pasted Zotero-style metadata, BibTeX, RIS-like
text, or plain text fields. It does not require Zotero API authentication or any
network calls. Parsed records are saved to:

```text
profiles/{supervisor_id}_zotero_sources.json
```

```bash
python3 <plugin-root>/skills/zotero/scripts/zotero.py status --json
python3 <plugin-root>/skills/zotero/scripts/zotero.py search "supervisor name" --json
python3 <plugin-root>/skills/zotero/scripts/zotero.py export-bibtex --out references.bib
python3 <plugin-root>/skills/zotero/scripts/zotero.py citations --style apa --json
```

Local Codex Skills can add domain knowledge without changing the public repo:

| Discipline | Example Local Skill Layer | Public Repo Behavior |
|---|---|---|
| Biology | Gene/protein terminology, experimental reporting norms | Stores style and revision memory only |
| Geology | Stratigraphy, sedimentology, geochemistry conventions | Does not hardcode geology logic |
| Chemistry | Compound naming, reaction conditions, analytical methods | Uses user/skill context when supplied |
| Medicine | Clinical evidence standards, ethics constraints, reporting guidelines | Avoids domain claims without evidence |
| Engineering | Design constraints, system metrics, evaluation structure | Keeps workflow and memory generic |

## Codex Usage Examples

```text
Use this repository as a general academic memory framework. Read
templates/example_supervisor_profile.json and prepare a profile-aware rewrite
prompt for my draft without inventing citations or data.
```

```text
Use Zotero Skill to collect metadata and abstracts for papers by my supervisor.
Then prepare input for Build Supervisor Profile. Keep domain interpretation in
my local Codex Skill, not in the public repository.
```

```text
Compare my original paragraph with this revised paragraph and update revision
memory. Extract reusable revision patterns but do not add factual claims.
```

## Included Codex Skill

This repository includes a lightweight Codex Skill for maintaining the framework:

```text
skills/advisor-style-agent-workflow/SKILL.md
```

To install or adapt it locally, copy the skill folder into your Codex skills
directory:

```text
<CODEX_HOME>/skills/advisor-style-agent-workflow/
```

## Environment Variables

The current prototype runs without API keys. For future LLM or Zotero API
integration, copy `.env.example` to `.env` and add your own keys locally.

Do not hardcode API keys in Python files, prompt files, or README examples.

```text
OPENAI_API_KEY=
DEEPSEEK_API_KEY=
ZOTERO_API_KEY=
ZOTERO_LIBRARY_ID=
ZOTERO_LIBRARY_TYPE=user
```

## Academic Integrity Rules

- Do not invent literature.
- Do not invent page numbers.
- Do not invent data, methods, results, or conclusions.
- Use supervisor profiles for writing style guidance, not factual evidence.
- Keep the GitHub repository discipline-independent.
- Put specialized knowledge in local Codex Skills or user-provided context.
- Mark uncertain or incomplete citation information clearly.

---

# 中文说明

AdvisorStyle Agent将论文修改意见整理为可审核的写作规则。你可以在本地核对每条规则的来源、适用范围和可信程度，再决定是否用于后续改稿。程序生成修改提示词，无需模型密钥。

## 试用虚构示例

启动应用，在 **Build Supervisor Profile** 中找到 **Review candidate rules**。默认示例展示一句含有模糊指代的原文和改稿。确认前后各生成一次修改提示词，即可对比规则是否生效。

实际使用时，将`ADVISORSTYLE_MEMORY_DIR`指向仓库外的私人目录。参照[虚构示例](templates/example_review_batch.json)，按批次添加`review_batches/demo_lab/001.json`等文件，将应用中的画像ID与文件内的`profile_id`设为同一个值。按文件名顺序读取时，同一来源ID只采用首次出现的批次。合著文章、导师批改和AI建议应分别记录归属。

常用文件如下。

```text
profiles/professor_x_profile.json
revision_memory/professor_x_revision_memory.json
templates/workflow_memory_template.json
```

公开GitHub仓库只包含通用框架和虚构示例。各学科的术语和写作规范可通过本地Codex技能或用户提供的材料补充。

## 本次更新

- 支持中英文混合检索，在准备修改提示词时调用相关规则。
- 修改前后可先对比预览。用户可以分别确认是否保存改稿和是否采纳具体规则。旧版未确认记录单独标注待核实。
- 提供审核后的风格规则JSON合并入口，不覆盖此前记录。
- 私人画像、修改稿、文献输入和密钥均不应提交公开仓库。
- 更新旧版前，先保存个人修改过的示范画像及其他私人记录。新版示范模板位于`templates/`，不会自动迁移或删除个人数据。

## 中文架构

```text
粘贴Zotero文献信息或前后稿
  -> 整理来源与候选规则
  -> 人工审核后更新导师画像
  -> 检索已确认的修改经验
  -> 生成论文修改提示词
```

## 三层记忆

| 记忆层 | 保存位置 | 用途 |
|---|---|---|
| Style memory | `profiles/*.json` | 导师写作风格、语气、结构、常用表达 |
| Revision memory | `revision_memory/*.json` | 从原稿/改稿中学习修改规律 |
| Workflow memory | `templates/` | Zotero + Codex 写作流程模板 |

## 跨学科使用方式

本地技能可补充以下学科信息。

- Biology：实验设计、基因/蛋白术语、报告规范
- Geology：地层、沉积学、地球化学表达规范
- Chemistry：化合物命名、反应条件、分析方法
- Medicine：临床证据、伦理边界、报告标准
- Engineering：设计约束、评价指标、系统结构

## 运行方式

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 学术规范

- 不编造文献。
- 不编造页码。
- 不编造数据、方法、实验结果或结论。
- 导师画像只作为写作风格参考，不能当作事实依据。
- 公开仓库保持通用，专业知识放在本地 Codex Skills 中。
