# Skill Deployer · SKILL 一键部署
# Skill Deployer · One-Click Skill Deployment

> 基于 pywebview 的本地 GUI 工具：把中央 Skill 库一键部署到各类 AI Agent（Claude Code、OpenCode 等）与任意项目的 `skills` 目录。
> A local GUI tool built with pywebview: deploy your central Skill Library to AI Agents (Claude Code, OpenCode, etc.) and any project's `skills` directory with one click.

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![UI](https://img.shields.io/badge/UI-pywebview-6c5ce7)

## 下载最新版 / Latest Release

**[下载 Windows 独立版](https://github.com/leokou/skill-deployer/releases/latest/download/skill-deployer.exe)** — 无需安装 Python，下载后双击运行。

**[Download the latest Windows build](https://github.com/leokou/skill-deployer/releases/latest/download/skill-deployer.exe)** — no Python installation required; download and run.

[完整更新记录 / Release notes](https://github.com/leokou/skill-deployer/releases)

---

## 界面预览 / Preview

![image.png](https://pub-573c46028e4743f2978b01be880bb60d.r2.dev/PicGO/1789954163957.png)

---

## 功能特性 / Features

- **自动扫描**：读取中央 Skill 库（母体）下的所有 Skills，左侧面板集中管理
- **Auto-scan**: Reads all Skills from the central Skill Library ("source"), managed centrally in the left panel.

- **双页签目标**：右侧「智能体 skill 目录」与「项目 skill 目录」两个页签切换；页脚操作按钮顺序为「全选 / 取消 / 反选 / 添加」，均按当前激活页签操作。**首次启动默认全选 Skills 与所有目标**；刷新时保留用户的勾选状态。部署与「清理勾选」只作用于当前页签中已勾选的目标；「全部清除」作用于当前页签下全部目标
- **Dual-tab targets**: Switch between the "Agent skills" and "Project skills" tabs; the footer actions are ordered "Select All / Deselect / Invert / Add" and apply to the currently active tab. **On first launch, all Skills and targets are selected by default**; refreshes preserve your selections. Deploy and "Cleanup Selected" only affect checked targets in the active tab; "Clear All" applies to every target in that tab.

- **勾选不会被清空 / Selection is never wiped**: 部署、清理完成后，左侧 skill 勾选与右侧目标勾选都**原样保留**，方便换目标或换方式连续操作，无需重选。
- **Selection is never wiped**: after deploying or cleaning up, both the skill checkboxes and the target checkboxes are kept as-is, so you can switch targets or methods and deploy again without re-selecting.

- **部署前置确认 / Deploy confirmation**: 点击部署按钮后弹出确认框，明确列出「本次作用的页签 + skill 数量 + 目标数量 + 部署方式」，另一页签的目标不会被部署。
- **Deploy confirmation**: Clicking a deploy button opens a confirmation showing the acting tab, skill count, target count and method; targets in the other tab are never touched.

- **两种部署方式 / Two deployment modes**:
  - **部署符号链接（Symlink）**：在目标目录创建指向源目录的链接，不占空间、源更新自动同步
  - **Deploy as Symlink**: Creates a link pointing to the source directory — no disk duplication, changes in the source sync automatically.
  - **部署硬链接（完整复制）**：生成独立副本，源目录删除不影响已部署内容；替换旧目标时兼容悬空链接（源 skill 删除 / 改名后残留的链接会被正确清除）
  - **Deploy as Copy**: Creates an independent copy — deleting the source does not affect deployed content; replacing an existing target also handles dangling links (left over after a source skill is deleted / renamed).

- **清理勾选 / Cleanup selected**: 只清理左侧**勾选**的 skill，从当前页签勾选的目标中移除，兼容两种部署方式（链接仅 unlink、副本整目录删除）。Removes only the checked skills from the targets checked in the active tab; supports both modes (links are unlinked, copies are removed entirely).
- **全部清除 / Clear all**: 清空当前页签**全部**目标（含未勾选）的 skills 目录中的所有内容（文件 / 子目录 / 符号链接），保留目录本身、不影响源目录；执行前有红色确认弹窗明确提示范围。Empties the skills directory of every target in the active tab (including unchecked ones) — files, subdirectories and links are removed, the directory itself is kept, and the source library is never touched; a red confirmation dialog spells out the scope beforehand.

- **Skill 标签系统 / Tag system**:
  - 右键 skill（支持多选）打标签，一个 skill 可有多个标签，标签自动分配柔和配色
  - Right-click a skill (multi-select supported) to add tags; a skill can have multiple tags, each with an automatically assigned soft color.
  - 搜索框旁「标签」下拉多选筛选，支持「无标签」过滤
  - Multi-select tag filtering via the "Tags" dropdown next to the search box, including a "No tags" filter.
  - 标签管理弹窗：重命名（全局同步）、删除（全局移除）、按使用数量降序展示
  - Tag management modal: rename (synced globally), delete (removed globally), listed by usage count in descending order.
  - 打标签弹窗：勾选已有标签 / 输入新标签、清除（从 skill 上移除标签或清空全部）
  - Tag-assign modal: pick existing tags / create new ones, and clear (remove selected tags from a skill or clear them all).

- **面板可拖拽 / Resizable panels**: 左右面板分隔条可拖动调整宽度，记忆到 localStorage；默认窗口 1540×950。The splitter between panels is draggable and the width is remembered in localStorage; default window is 1540×950.

- **内置智能体全操作 / Full control over built-in agents**: 右键内置智能体支持 新增 / 编辑 / 移动 / 移除 / 查看目录；编辑（改名 / 改路径）保存为自定义覆盖，移除即隐藏（可在设置中恢复）。Right-click built-in agents to add / edit / move / remove / open their directory; edits (rename / repath) are saved as custom overrides, and removing them hides (restorable in Settings).

- **目录卡片移动 / Move directory entries**: 右侧面板卡片右键，把条目在「智能体 / 项目」两个列表间重新归类（仅改归类，不动磁盘文件）。Right-click a card in the right panel to reclassify it between the Agent and Project lists (reclassification only — files on disk are untouched).

- **Agent Skill 差异治理 / Agent skill diff management**: 右侧 Agent/项目卡片在勾选框前显示差异计数：红色「多出」(+N)、绿色「缺少」(-M)；**与源目录一致时不显示数字**，点击计数弹出明细。弹窗分「多出（仅 Agent 有）/ 缺少（仅源目录有）」两栏，每行可「复制插件名 / 打开文件夹」，多出的实体目录可「迁移」（剪切到源目录并在 Agent 原位建符号链接）或「删除」（不动源目录），缺少项可「部署符号链接 / 部署硬链接」；两栏标题行各有「复制全部」按钮（每行一个名字）。所有确认使用应用内弹窗，无系统原生弹窗。
- **Agent Skill diff management**: Each Agent/project card shows red extra (+N) and green missing (-M) counts before its checkbox — **no number is shown when the directory matches the source**. Click to open a detail modal split into "Extra (Agent only)" / "Missing (source only)". Each row offers "Copy name / Open folder"; extra physical skills can be "Migrated" (moved into the source library with a symlink left in place) or "Deleted" (source untouched); missing skills can be deployed as symlinks or full copies. Each section header has a "Copy all" button. All confirmations use in-app dialogs, never native ones.

- **Skill 移动 / Move skills**: 右键 skill 可将它从源目录剪切到所选目标的 skills 目录。Right-click a skill to move it from the source directory into a selected target's skills directory.

- **Skill 备注 / Skill notes**: 每个 skill 列表项都有「笔」图标（有备注时实心、无备注时半透明），悬浮显示备注，点击查看 / 编辑。备注保存在用户配置中。Right-click → "Notes", or use the always-visible pencil icon on each skill row to read / edit notes; notes are stored in your user configuration.

- **README 预览 / README preview**: 点「查看」默认以 Markdown 渲染视图打开（标题、列表、表格、代码块、链接等），头部「复制」复制原文，「源码 / 视图」按钮可来回切换，视图内文字可选中复制。Clicking "View" opens a rendered Markdown view (headings, lists, tables, code blocks, links); "Copy" copies the raw Markdown, and the "Source / View" button toggles both ways with selectable text.

- **收藏管理 / Favorites**: ⭐ 收藏常用 Skill，快速筛选。Star frequently used Skills for quick filtering.
- **来源筛选 / Origin filter**: 搜索框上方「全部 / 收藏 / 自研 / 第三方」四个页签一键切换，按 skill 的「自研 / 第三方」标签过滤（可与标签下拉叠加）。Four tabs — All / Favorites / Self-developed / Third-party — switch instantly; the last two filter by the corresponding skill tag and can be combined with the tag dropdown.

- **自定义配置 / Custom configuration**: 支持自定义 Agent、自定义项目目录、自定义 Skill 源目录。应用会自动检测常见 Skill 库目录；如果没有找到，可在设置中选择自己的 Skill 库。Supports custom agents, custom project directories, and a custom Skill source directory. The app detects common Skill library locations automatically; if none is found, choose your own library in Settings.

## 支持的 Agent / Supported Agents

| Agent | 配置目录 / Config Directory |
|-------|------|
| Claude Code | `~/.claude/skills` |
| OpenCode | `~/.config/opencode/skills` |
| OpenWork | `~/.config/openwork/skills` |
| WorkBuddy | `~/.workbuddy/skills` |
| TRAE WorkCN | `~/.trae/skills` |
| Trae CN | `~/.trae-cn/skills` |

## 环境要求 / Requirements

- Windows 10 / 11（UI 依赖 WebView2，Windows 10 以上系统自带）
- Windows 10 / 11 (the UI relies on WebView2, which ships with Windows 10 and later)
- Python 3.8+

## 安装与启动 / Install & Run

```bash
# 安装依赖 / Install dependencies
pip install pywebview

# 启动 / Run
cd skill-deployer
python deployer.py
```

或直接双击项目根目录的 `启动.bat`。
Or simply double-click `启动.bat` in the project root.

> **启动脚本行为 / Launcher behaviour**：
> - **自动挑解释器**：按 3.14 → 3.8 依次探测「已装 pywebview」的 Python（PATH 上的 `python` 往往没有），命中后用 `pyw` 无窗启动；一份都找不到时给出安装提示。
> - **自动建桌面快捷方式**：缺失时创建 `Skill 一键部署.lnk`（指向 `启动.bat`，图标取 `icon.ico`，窗口最小化隐藏控制台）；项目目录被移动后会自动重建。删掉桌面图标，下次运行 `启动.bat` 会自动补回。
> - 源码模式下改了 `index.html` / `deployer.py`，重启进程即生效；**打包后的 exe 内含一份 `index.html` 快照，前端改动也必须重新打包才在 exe 中生效**。
>
> **Interpreter auto-detect**: scans Python 3.14 → 3.8 for one that has pywebview (the bare `python` on PATH usually does not) and launches it window-less via `pyw`; prints install hints if none is found.
> **Desktop shortcut**: creates `Skill 一键部署.lnk` when missing (targets `启动.bat`, icon `icon.ico`, minimized window) and rebuilds it if the project folder moves. Delete the icon and the next run recreates it.
> **Source mode**: edits to `index.html` / `deployer.py` apply after a restart. A packaged exe bundles its own `index.html` snapshot, so front-end changes require re-packaging too.

> **符号链接提示 / Symlink note**：Windows 上创建符号链接需要管理员权限，或已开启「开发者模式」（设置 → 隐私和安全性 → 开发者选项 → 打开「开发人员模式」）。未开启时启动会显示黄色警告条并在日志区追加提醒。
> Creating symlinks on Windows requires administrator privileges or "Developer Mode" enabled (Settings → Privacy & Security → For developers → turn on Developer Mode). If it is not enabled, a yellow warning banner appears on startup and a reminder is appended to the log area.

## 使用说明 / Usage

首次启动时，应用按以下顺序查找 Skill 源目录：`~/Leo Skill Library`、`~/Skills Library`、`~/.claude/skills`。如果以上目录均不存在，请打开「设置」选择你的 Skill 库目录；路径会保存到用户配置中。

On first launch, the app looks for a Skill source directory in this order: `~/Leo Skill Library`, `~/Skills Library`, then `~/.claude/skills`. If none exists, open Settings and select your Skill library; the path is saved in your user configuration.

1. 启动后，左侧面板显示中央 Skill 库下的所有 Skills，右侧面板显示各 Agent / 项目的 skills 目录
   After startup, the left panel lists all Skills in the central library; the right panel shows each Agent's / project's skills directory.
2. 首次启动时 Skills 与全部目标默认全选；按需调整勾选，右侧切到目标所在页签。刷新后保留当前勾选状态。
   On first launch, all Skills and targets are selected by default. Adjust the selection as needed and switch to the tab holding your targets; selections persist after refresh.
3. 点击「部署符号链接」或「部署硬链接」，在确认框中核对页签 / skill 数量 / 目标数量后执行
   Click "Deploy Symlink" or "Deploy Copy" and verify the tab, skill count and target count in the confirmation dialog before proceeding.
4. 右键 skill →「打标签」管理标签；「标签 ▾」下拉筛选；「管理标签」弹窗增删改查
   Right-click a skill → "Assign Tags" to manage tags; filter via the "Tags ▾" dropdown; use the "Manage Tags" modal for CRUD.
5. 右侧智能体 / 项目卡片右键：新增 / 编辑 / 移动 / 移除 / 查看目录；设置弹窗可恢复被隐藏的内置智能体
   Right-click an agent / project card to add / edit / move / remove / open its directory; hidden built-in agents can be restored in Settings.
6. 部署结果以单条概要提示弹出；底部日志默认收起，点击「日志」表头展开查看明细
   Deployment results pop up as a single summary toast; the bottom log is collapsed by default — click the "Log" header to expand details.
7. 点 skill 行的「笔」查看 / 编辑一句话备注；点「查看」打开 Markdown 预览，用「源码 / 视图」切换、「复制」复制原文
   Click the pencil on a skill row to read / edit its one-line note; click "View" for the Markdown preview, toggle with "Source / View" and copy the raw text with "Copy".
8. 右侧卡片勾选框前的红绿数字可点开差异弹窗，逐项迁移 / 删除 / 部署，或用「复制全部」批量复制名字
   Click the red/green diff number before an agent card to open the detail modal — migrate / delete / deploy individual skills, or use "Copy all" to batch-copy names.

### 快捷键 / Shortcuts

| 快捷键 / Shortcut | 功能 / Action |
|--------|------|
| `Ctrl / Cmd + F` | 聚焦搜索框 / Focus the search box |
| `Ctrl / Cmd + A` | 在目标区域全选 / Select all in the active area |
| `ESC` | 关闭弹窗和右键菜单 / Close modals and context menus |

## 数据存储 / Data Storage

所有配置保存在用户目录 `~/.skill-deployer/`。
All configuration is stored under the user directory `~/.skill-deployer/`.

| 文件 / File | 说明 / Description |
|------|------|
| `config.json` | Skill 源目录、内置智能体覆盖 / 隐藏配置 / Skill source path, built-in agent overrides / hidden config |
| `custom_agents.json` | 自定义 Agent 配置 / Custom agent configuration |
| `projects.json` | 项目 skill 目录配置 / Project skills directory configuration |
| `favorites.json` | 收藏列表 / Favorites list |
| `skill_tags.json` | Skill 标签数据 / Skill tag data |
| `notes.json` | Skill 备注（含每个 skill 的一句话功能说明）/ Skill notes (one-line description per skill) |

## 技术架构 / Architecture

```
deployer.py   Python 后端：文件扫描、符号链接 / 复制部署、配置持久化、pywebview API
              Python backend: file scanning, symlink / copy deployment, config persistence, pywebview API
index.html    前端界面：单文件 HTML + 原生 JavaScript（无构建步骤）
              Frontend: single-file HTML + vanilla JavaScript (no build step)
启动.bat      一键启动脚本（pythonw 后台运行）
              One-click launcher (runs pythonw in the background)
```

- 前后端通过 `pywebview.api.*` 桥接；源码模式下修改后重启应用即可生效。发布版 EXE 内含前后端快照，更新源码后需重新打包。
- The frontend and backend communicate via `pywebview.api.*`; restart the app to apply source-mode edits. The release EXE bundles a snapshot of the frontend and backend, so rebuild it after source changes.

## 开发与打包 / Development & Packaging

```bash
# 打包为独立 exe（PyInstaller）/ Package as a standalone exe
build-exe.bat
# 或使用项目内置的 skill-deployer.spec 配置 / or use the bundled skill-deployer.spec
```

## 项目结构 / Project Structure

| 文件 / File | 说明 / Description |
|------|------|
| `deployer.py` | Python 后端 + pywebview API / Python backend + pywebview API |
| `index.html` | 前端界面（单文件 HTML）/ Frontend (single-file HTML) |
| `启动.bat` | 一键启动脚本 / One-click launcher |
| `build-exe.bat` | PyInstaller 打包脚本 / PyInstaller build script |
| `skill-deployer.spec` | PyInstaller 配置文件 / PyInstaller config file |
| `icon.ico` / `ico.png` | 应用图标 / App icons |

## 开源协议 / License

[MIT](LICENSE)
