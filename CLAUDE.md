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
├── dist/            # 打包产物（skill-deployer.exe）
├── make_icon.py     # 图标生成器（多分辨率 icon.ico + ico.png）
├── icon.ico         # 应用图标（10 帧 16→256，逐尺寸渲染）
├── ico.png          # 图标 256×256 预览
├── README.md        # 使用说明
├── CLAUDE.md        # 本文件
└── MEMORY.md        # 项目记忆
```

### 图标生成

```bash
python make_icon.py     # 需 Pillow；重写 icon.ico + ico.png
ie4uinit.exe -show      # 换图后刷新 Windows 图标缓存，否则桌面仍显示旧图
```

- 设计：浅色瓦片 + 蓝色「一拖三分发」——左侧主节点（中央 Skill 库）经总线分支到右侧三个目标节点（多个 Agent / 项目目录）；≤20px 省略连线只留「一大三小」，避免糊成色块
- 逐尺寸独立超采样渲染（16/20/24/32/40/48/64/96/128/256），四档细节：tiny / small / medium / full
- `icon.ico` 被 `skill-deployer.spec`、`build-exe.bat`、`启动.bat`（桌面快捷方式）共同引用，**替换文件即可全局生效**，不要改引用路径
- 不要用 PIL 的 `save(format="ICO", sizes=...)`：它会把同一张图重复缩放，逐尺寸优化失效；`make_icon.py` 内手写 ICO 容器存 PNG 帧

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
  - `_deploy_copy()`：复制部署（先复制到 `*.tmp` 再原子替换目标）；判断旧目标是否存在必须用 `_lexists()`（`Path.exists()` 对**悬空符号链接**返回 False，漏删会导致 `rename` 抛 `FileExistsError [WinError 183]`，即「部署硬链接」历史 bug）
  - `_force_rmtree()`/`_lexists()`：强制删除与「名称是否被占用」判定——符号链接/联结 junction（含悬空）unlink、普通文件 unlink、真实目录清只读后 rmtree 并重试（Windows 上 `os.path.islink` 不识别 junction，须补 `os.path.isjunction`，否则 junction 落进 rmtree 抛 `Cannot call rmtree on a symbolic link`）
  - `deploy_skills(skills, targets, method)`：部署 Skills 到指定目标（智能体/项目）；`method="symlink"` 创建符号链接（`os.symlink`），`method="copy"` 完整复制；目标名去重保序，跳过的目标不计入总数
  - `delete_skills_from_agents()`：删除已部署的 Skills（符号链接仅删链接本身，复制副本整目录删除）
  - `clear_all_from_targets()`：「全部清除」——按当前页签传入全部目标名，清空其 skills 部署目录下所有内容（保留目录本身）；源目录或部署目录包含源目录时跳过，`_clear_dir_contents`（先收集再删）/`_path_within`（含相等、大小写不敏感）辅助
  - 标签：`set_skill_tags(skills, tags)` 覆盖式设置（空标签移除记录）；`rename_tag(old, new)` 全局重命名；`delete_tag(tag)` 全局删除；`get_skills_and_agents()` 返回 `skill_tags`（skill 干净名 → 标签列表），存 `~/.skill-deployer/skill_tags.json`；删除/重命名 skill 时同步标签
  - 内置智能体：`update_builtin_agent(old, new, path)` 覆盖编辑（显示名/路径存 config 的 `builtin_agent_overrides`，key 为 AGENTS 原始名）；`remove_builtin_agent(name)` 隐藏（`hidden_builtin_agents`）；`restore_builtin_agent(name)` 恢复；`get_skills_and_agents()` 返回 `hidden_builtin_agents`（显示名列表）；`_builtin_raw_name()` 做显示名→原始名映射，`_scan_agents/_resolve_target/move_entry/add|update_custom_agent` 均已适配覆盖名
  - `_deploy_symlink()`：创建指向源目录的目录符号链接；Windows 无权限（WinError 1314）时给出开发者模式指引
  - `_probe_symlink_support()`：启动时探测当前进程能否创建符号链接（Windows 需管理员/开发者模式）
  - `_clean_path_text()` / `_path_invalid_reason()` / `_friendly_path_error()`：路径清洗与校验——去首尾空白/包裹引号/反引号、移除 `* ? " < > |` 与控制字符（修复 WinError123）；所有路径录入点（skills 源、Agent、项目、内置覆盖）均先清洗再保存
  - `_repair_stored_paths()`：`_load_state()` 内调用，自动修复存量配置中的非法路径并持久化
  - `backup_settings()` / `restore_settings()`：设置数据备份/恢复——备份打包 `~/.skill-deployer` 下全部 `*.json` 为单个 JSON（弹保存对话框或指定路径）；恢复时校验格式、拒绝路径穿越文件名、写回后 `_load_state()` 刷新内存态
  - `_resolve_target()`：按名称解析部署目标（内置智能体 → 自定义智能体 → 项目）
  - `open_folder()`：打开文件夹（使用 subprocess 避免终端闪烁）
  - `set_skill_favorite()`：管理收藏
  - `add_custom_agent()` / `remove_custom_agent()` / `update_custom_agent()`：自定义 Agent 管理
  - `add_project()` / `remove_project()` / `update_project()`：项目 skills 目录管理
  - `get_skills_path()` / `set_skills_path()`：Skills 源路径管理

### index.html

- 单文件 HTML 应用，包含所有 CSS 和 JavaScript
- 通过 `pywebview.api.*` 调用 Python 后端
- 交互行为：右侧为「智能体skill目录」「项目skill目录」双页签，工具条按钮顺序为**「全选 / 取消 / 反选 / 添加」**（添加在最右），均按当前页签操作；**首次加载默认全选**（所有 Skill 与左右两侧目标目录均勾选）；`loadData()` 仅首次全选，后续刷新保留用户勾选、只剔除已失效条目，不影响手动取消；页脚一键部署拆为「部署符号链接」「部署硬链接」两按钮（复制方式），**两者均只作用于当前激活页签中已勾选的目标**（复用 `activePanelTargets()`，与清理勾选一致），点击后先弹确认框列出「页签 / skill 数 / 目标数 / 部署方式」再执行；页脚清理区为「清理勾选」（只清理左侧勾选 skill，从当前页签勾选目标移除）与「全部清除」（清空当前页签**全部**目标——含未勾选——的 skills 部署目录全部内容，保留目录本身，确认弹窗 danger 红色、明确提示不可恢复且不影响源目录）；页脚信息栏标注「当前页签目标 N 个 · 另一页签 M 个」；**部署/清理完成后左侧 skill 勾选与目标勾选一律保留**（不要清空，历史上 `performDeploy` 的 `finally` 里 clear 过，用户明确视为 bug：一次操作后常要换目标/换方式再部署）；结果仅弹单条概要 toast，明细进日志；日志区默认收起（点击「日志」表头展开，展开后约 6 行）；目标区目标过多时内部纵向滚动；窗口左上角标题为「SKILL一键部署」；无符号链接权限时显示黄色警告条并在日志区追加开发者模式提醒；左右面板之间可拖拽分隔条调整宽度（宽度记忆到 localStorage）；搜索框旁「标签 ▾」下拉多选筛选（任一命中），右键 skill（支持多选）打标签，标签管理弹窗支持重命名/删除；标签颜色由名称 hash 从 10 色板稳定取色；添加弹窗为统一弹窗，含「类型」单选（Agent / 项目），新增时可选类型、编辑时锁定类型——Agent 部署目录为 `<path>/skills`（不使用 `.openwork`），项目部署目录为 `<path>/.openwork/skills`；智能体右键菜单（新增/编辑/移动/移除/查看目录）对内置与自定义一视同仁——编辑内置弹窗带「自定义覆盖」提示，移除内置走隐藏+确认（设置 → 恢复内置智能体 找回）；`openConfirmModal(title, message, onConfirm, okText, danger)` 第 5 参控制确认按钮配色（默认红色=破坏性操作，部署传 false 用主色）

## 打包配置

- 使用 PyInstaller 打包为单文件 exe
- 使用 `--windowed` 参数隐藏控制台窗口
- 使用 `--icon=icon.ico` 设置应用图标
- 输出目录：项目自身的 `dist` 目录（`--distpath "dist"`，脚本开头 `cd /d "%~dp0"`，产物落在 skill-deployer\dist，与仓库位置无关）
- 打包命令：`build-exe.bat`
- **EXE 是「快照」**：`index.html` 以 `--add-data` 打进 exe（运行时读 `sys._MEIPASS`），所以**前端改动也必须重新打包才会在 exe 中生效**。源码模式（`启动.bat`）下改前端只需重启进程
- `启动.bat` / `build-exe.bat` 都会**自动探测带 pywebview 的解释器**（PATH 上的 `python` 常是托管 runtime，没有 pywebview/PyInstaller）：按 3.14→3.8 依次 `py -X.Y -c "import webview"` 探测，用 `pyw -X.Y` 无窗启动。改动这两个脚本后务必确认仍是 ASCII-only + CRLF
- `启动.bat` 还会**确保桌面快捷方式存在**：`Skill 一键部署.lnk` → 指向 `启动.bat`，图标取 `icon.ico`，`WindowStyle=7`（最小化，隐藏 bat 的控制台）。仅在「缺失」或「TargetPath 不等于本 bat」时重建（项目移动后自愈）。**快捷方式名是中文，但 bat 必须 ASCII-only，所以名字由 PowerShell 用 `[char]0x4E00/0x952E/0x90E8/0x7F72` 拼出**（一键部署），不要在 bat 里直接写中文或引用含中文的路径字面量

## 数据持久化

| 配置文件 | 存储位置 |
|----------|----------|
| 工具配置 | `~/.skill-deployer/config.json` |
| 收藏配置 | `~/.skill-deployer/favorites.json` |
| 自定义 Agent | `~/.skill-deployer/custom_agents.json` |
| 项目目录 | `~/.skill-deployer/projects.json` |
| 备份文件 | 设置 → 数据备份 导出的单个 JSON（含全部配置） |

## 修改注意事项

- 修改 `deployer.py`（后端）后需重新打包 exe；修改 `index.html`（前端）后重启 `python deployer.py` 即可生效，无需打包
- index.html 中的 API 调用必须与 deployer.py 中的方法名一致
- Agent 路径配置在 `AGENTS` 列表中，修改时需同步更新 README.md
- Skills 扫描支持 `SKILL.md` 和 `README.md` 两种格式
- 源目录默认为 `D:\project\Leo Skill Library`（母体），可在 GUI 中修改并持久化到 `~/.skill-deployer/config.json`
- 打开文件夹使用 `subprocess.Popen` + `CREATE_NO_WINDOW` 避免终端闪烁
- 部署创建的是**符号链接**而非复制：Windows 上无管理员权限/开发者模式时 `os.symlink` 抛 WinError 1314，部署会失败并提示开启开发者模式；删除符号链接用 `unlink`，不能用 `rmtree`（Python 3.8+ 对符号链接直接抛错）
- 部署前会校验目标路径合法性并自动创建缺失目录（`deploy_path.mkdir(parents=True)`）；路径录入统一走 `_clean_path_text` 清洗，避免粘贴混入非法字符导致 WinError123
