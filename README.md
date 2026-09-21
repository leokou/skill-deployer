# Skill Deployer · SKILL 一键部署
# Skill Deployer · One-Click Skill Deployment

> 基于 pywebview 的本地 GUI 工具：把中央 Skill 库一键部署到各类 AI Agent（Claude Code、OpenCode 等）与任意项目的 `skills` 目录。
> A local GUI tool built with pywebview: deploy your central Skill Library to AI Agents (Claude Code, OpenCode, etc.) and any project's `skills` directory with one click.

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![UI](https://img.shields.io/badge/UI-pywebview-6c5ce7)

---

## 界面预览 / Preview

![image.png](https://pub-573c46028e4743f2978b01be880bb60d.r2.dev/PicGO/1789954163957.png)

---

## 功能特性 / Features

- **自动扫描**：读取中央 Skill 库（母体）下的所有 Skills，左侧面板集中管理
- **Auto-scan**: Reads all Skills from the central Skill Library ("source"), managed centrally in the left panel.

- **双页签目标**：右侧「智能体 skill 目录」与「项目 skill 目录」两个页签切换；页脚「添加 / 全选 / 取消 / 反选」按当前激活页签操作
- **Dual-tab targets**: Switch between "Agent skills" and "Project skills" tabs on the right; footer actions (Add / Select All / Deselect / Invert) apply to the currently active tab.

- **两种部署方式 / Two deployment modes**:
  - **部署符号链接（Symlink）**：在目标目录创建指向源目录的链接，不占空间、源更新自动同步
  - **Deploy as Symlink**: Creates a link pointing to the source directory — no disk duplication, changes in the source sync automatically.
  - **部署硬链接（完整复制）**：生成独立副本，源目录删除不影响已部署内容
  - **Deploy as Copy**: Creates an independent copy — deleting the source does not affect deployed content.

- **一键清理 / One-click cleanup**: 删除已部署内容，兼容两种部署方式（链接仅 unlink、副本整目录删除）。Removes deployed content and supports both modes (links are unlinked, copies are removed entirely).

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

- **Skill 移动 / Move skills**: 右键 skill 可将它从源目录剪切到所选目标的 skills 目录。Right-click a skill to move it from the source directory into a selected target's skills directory.

- **Skill 备注 / Skill notes**: 右键「备注」或列表「查看」旁的备注按钮，查看 / 编辑备注。Right-click → "Notes", or use the notes button next to "View" to read / edit notes.

- **收藏管理 / Favorites**: ⭐ 收藏常用 Skill，快速筛选。Star frequently used Skills for quick filtering.

- **自定义配置 / Custom configuration**: 支持自定义 Agent、自定义项目目录、自定义 Skill 源目录。Supports custom agents, custom project directories, and a custom Skill source directory.

## 支持的 Agent / Supported Agents

| Agent | 配置目录 / Config Directory |
|-------|------|
| Claude Code | `~/.claude/skills` |
| OpenCode | `~/.config/opencode/skills` |
| OpenWork | `~/.config/openwork/skills` |
| WorkBuddy | `~/.workbuddy/skills` |
| TRAE WorkCN | `~/.trae/skills` |
| Trae CN | `~/.trae-cn/skills` |
| CodeBuddy | `~/.codebuddy/skills` |
| Reasonix | `~/.reasonix/skills` |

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

> **符号链接提示 / Symlink note**：Windows 上创建符号链接需要管理员权限，或已开启「开发者模式」（设置 → 隐私和安全性 → 开发者选项 → 打开「开发人员模式」）。未开启时启动会显示黄色警告条并在日志区追加提醒。
> Creating symlinks on Windows requires administrator privileges or "Developer Mode" enabled (Settings → Privacy & Security → For developers → turn on Developer Mode). If it is not enabled, a yellow warning banner appears on startup and a reminder is appended to the log area.

## 使用说明 / Usage

1. 启动后，左侧面板显示中央 Skill 库下的所有 Skills，右侧面板显示各 Agent / 项目的 skills 目录
   After startup, the left panel lists all Skills in the central library; the right panel shows each Agent's / project's skills directory.
2. 勾选要部署的 Skills（支持多选），右侧切换页签勾选部署目标
   Check the Skills to deploy (multi-select supported), then check targets on the right.
3. 点击「部署符号链接」或「部署硬链接」执行部署
   Click "Deploy Symlink" or "Deploy Copy" to deploy.
4. 右键 skill →「打标签」管理标签；「标签 ▾」下拉筛选；「管理标签」弹窗增删改查
   Right-click a skill → "Assign Tags" to manage tags; filter via the "Tags ▾" dropdown; use the "Manage Tags" modal for CRUD.
5. 右侧智能体 / 项目卡片右键：新增 / 编辑 / 移动 / 移除 / 查看目录；设置弹窗可恢复被隐藏的内置智能体
   Right-click an agent / project card to add / edit / move / remove / open its directory; hidden built-in agents can be restored in Settings.
6. 部署结果以单条概要提示弹出；底部日志默认收起，点击「日志」表头展开查看明细
   Deployment results pop up as a single summary toast; the bottom log is collapsed by default — click the "Log" header to expand details.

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

## 技术架构 / Architecture

```
deployer.py   Python 后端：文件扫描、符号链接 / 复制部署、配置持久化、pywebview API
              Python backend: file scanning, symlink / copy deployment, config persistence, pywebview API
index.html    前端界面：单文件 HTML + 原生 JavaScript（无构建步骤）
              Frontend: single-file HTML + vanilla JavaScript (no build step)
启动.bat      一键启动脚本（pythonw 后台运行）
              One-click launcher (runs pythonw in the background)
```

- 前后端通过 `pywebview.api.*` 桥接；前端改动保存后重启即生效，无需打包
- The frontend and backend communicate via `pywebview.api.*`; frontend changes take effect on restart — no packaging needed.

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
