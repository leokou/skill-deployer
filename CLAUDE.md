# Skill Deployer - AI 开发规则

## 工具定位

一键部署 Leo Skill Library（母体）到其他 AI Agent 的 GUI 工具。

## 技术栈

- Python 3.8+
- pywebview（GUI 框架）
- HTML/CSS/JavaScript（前端界面）

## 目录结构

```
skill-deployer/
├── deployer.py      # Python 后端 + pywebview API
├── index.html       # 前端界面
├── 启动.bat         # 启动脚本
├── build-exe.bat    # 打包脚本
├── icon.ico         # 应用图标
├── ico.png          # 原始图标
├── README.md        # 使用说明
├── CLAUDE.md        # 本文件
└── MEMORY.md        # 项目记忆
```

## 编码规范

- Python 代码遵循 PEP 8
- 前端代码保持简洁，不引入构建工具
- 所有文件使用 UTF-8 编码
- `build-exe.bat`、`启动.bat` 保持 ASCII-only（中文注释会被 cmd 以 GBK 读取导致解析错误，`启动.bat` 曾因此闪退）

## 核心模块

### deployer.py

- `AGENTS`：Agent 配置列表，定义支持的 Agent 及其路径
- `SkillDeployerAPI`：pywebview API 接口类
  - `get_skills_and_agents()`：获取所有 Skills、Agents、项目目录及符号链接支持状态
  - `deploy_skills(skills, targets, method)`：部署 Skills 到指定目标（智能体/项目）；`method="symlink"` 创建符号链接（`os.symlink`），`method="copy"` 完整复制（原复制逻辑 `_deploy_copy`）
  - `delete_skills_from_agents()`：删除已部署的 Skills（符号链接仅删链接本身，复制副本整目录删除）
  - 标签：`set_skill_tags(skills, tags)` 覆盖式设置（空标签移除记录）；`rename_tag(old, new)` 全局重命名；`delete_tag(tag)` 全局删除；`get_skills_and_agents()` 返回 `skill_tags`（skill 干净名 → 标签列表），存 `~/.skill-deployer/skill_tags.json`；删除/重命名 skill 时同步标签
  - 内置智能体：`update_builtin_agent(old, new, path)` 覆盖编辑（显示名/路径存 config 的 `builtin_agent_overrides`，key 为 AGENTS 原始名）；`remove_builtin_agent(name)` 隐藏（`hidden_builtin_agents`）；`restore_builtin_agent(name)` 恢复；`get_skills_and_agents()` 返回 `hidden_builtin_agents`（显示名列表）；`_builtin_raw_name()` 做显示名→原始名映射，`_scan_agents/_resolve_target/move_entry/add|update_custom_agent` 均已适配覆盖名
  - `_deploy_symlink()`：创建指向源目录的目录符号链接；Windows 无权限（WinError 1314）时给出开发者模式指引
  - `_probe_symlink_support()`：启动时探测当前进程能否创建符号链接（Windows 需管理员/开发者模式）
  - `_resolve_target()`：按名称解析部署目标（内置智能体 → 自定义智能体 → 项目）
  - `open_folder()`：打开文件夹（使用 subprocess 避免终端闪烁）
  - `set_skill_favorite()`：管理收藏
  - `add_custom_agent()` / `remove_custom_agent()` / `update_custom_agent()`：自定义 Agent 管理
  - `add_project()` / `remove_project()` / `update_project()`：项目 skills 目录管理
  - `get_skills_path()` / `set_skills_path()`：Skills 源路径管理

### index.html

- 单文件 HTML 应用，包含所有 CSS 和 JavaScript
- 通过 `pywebview.api.*` 调用 Python 后端
- 交互行为：右侧为「智能体skill目录」「项目skill目录」双页签，全选/取消/反选/添加按当前页签操作；左侧 Skill 启动默认全选；页脚一键部署拆为「部署符号链接」「部署硬链接」两按钮（复制方式）；部署后清空已选 Skill、保留目标；结果仅弹单条概要 toast，明细进日志；日志区默认收起（点击「日志」表头展开，展开后约 6 行）；目标区目标过多时内部纵向滚动；窗口左上角标题为「SKILL一键部署」；无符号链接权限时显示黄色警告条并在日志区追加开发者模式提醒；左右面板之间可拖拽分隔条调整宽度（宽度记忆到 localStorage）；搜索框旁「标签 ▾」下拉多选筛选（任一命中），右键 skill（支持多选）打标签，标签管理弹窗支持重命名/删除；标签颜色由名称 hash 从 10 色板稳定取色；智能体右键菜单（新增/编辑/移动/移除/查看目录）对内置与自定义一视同仁——编辑内置弹窗带「自定义覆盖」提示，移除内置走隐藏+确认（设置 → 恢复内置智能体 找回）

## 打包配置

- 使用 PyInstaller 打包为单文件 exe
- 使用 `--windowed` 参数隐藏控制台窗口
- 使用 `--icon=icon.ico` 设置应用图标
- 输出目录：`D:\Python\dist`
- 打包命令：`build-exe.bat`

## 数据持久化

| 配置文件 | 存储位置 |
|----------|----------|
| 工具配置 | `~/.skill-deployer/config.json` |
| 收藏配置 | `~/.skill-deployer/favorites.json` |
| 自定义 Agent | `~/.skill-deployer/custom_agents.json` |
| 项目目录 | `~/.skill-deployer/projects.json` |

## 修改注意事项

- 修改 `deployer.py`（后端）后需重新打包 exe；修改 `index.html`（前端）后重启 `python deployer.py` 即可生效，无需打包
- index.html 中的 API 调用必须与 deployer.py 中的方法名一致
- Agent 路径配置在 `AGENTS` 列表中，修改时需同步更新 README.md
- Skills 扫描支持 `SKILL.md` 和 `README.md` 两种格式
- 源目录默认为 `D:\project\Leo Skill Library`（母体），可在 GUI 中修改并持久化到 `~/.skill-deployer/config.json`
- 打开文件夹使用 `subprocess.Popen` + `CREATE_NO_WINDOW` 避免终端闪烁
- 部署创建的是**符号链接**而非复制：Windows 上无管理员权限/开发者模式时 `os.symlink` 抛 WinError 1314，部署会失败并提示开启开发者模式；删除符号链接用 `unlink`，不能用 `rmtree`（Python 3.8+ 对符号链接直接抛错）
