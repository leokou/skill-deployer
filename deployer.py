#!/usr/bin/env python3
"""
Skill Deployer - 一键部署 Leo Skill Library 到其他 Agent
基于 pywebview 的 GUI 工具
"""

import os
import sys
import json
import stat
import time
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    import webview
except ImportError:
    print("请先安装 pywebview: pip install pywebview")
    sys.exit(1)


# Agent 配置定义
AGENTS = [
    {
        "name": "Claude Code",
        "icon": "🤖",
        "path": os.path.expanduser("~/.claude/skills").replace("/", os.sep),
        "type": "claude"
    },
    {
        "name": "OpenCode",
        "icon": "💻",
        "path": os.path.expanduser("~/.config/opencode/skills").replace("/", os.sep),
        "type": "opencode"
    },
    {
        "name": "OpenWork",
        "icon": "🔧",
        "path": os.path.expanduser("~/.config/openwork/skills").replace("/", os.sep),
        "type": "openwork"
    },
    {
        "name": "WorkBuddy",
        "icon": "🤝",
        "path": os.path.expanduser("~/.workbuddy/skills").replace("/", os.sep),
        "type": "workbuddy"
    },
    {
        "name": "TRAE WorkCN",
        "icon": "🌐",
        "path": os.path.expanduser("~/.trae/skills").replace("/", os.sep),
        "type": "trae"
    },
    {
        "name": "Trae CN",
        "icon": "🇨🇳",
        "path": os.path.expanduser("~/.trae-cn/skills").replace("/", os.sep),
        "type": "trae-cn"
    },
]

# 源目录（母体）：Leo Skill Library。
# 优先使用常见安装目录；若不存在则回退到用户目录中的标准 Skills 路径，
# 首次使用时也可以在应用设置中改成自己的 Skill 库目录。
_DEFAULT_SKILLS_PATHS = (
    Path.home() / "Leo Skill Library",
    Path.home() / "Skills Library",
    Path.home() / ".claude" / "skills",
)
CLAUDE_SKILLS_PATH = str(next(
    (path for path in _DEFAULT_SKILLS_PATHS if path.is_dir()),
    _DEFAULT_SKILLS_PATHS[0],
))

# 工具配置目录（独立于源目录，避免污染母体，也避免旧配置覆盖新默认源）
CONFIG_DIR = Path(os.path.expanduser("~/.skill-deployer"))

# 工具配置文件路径
TOOL_CONFIG_PATH = CONFIG_DIR / "config.json"

# Skill 收藏配置文件
FAVORITES_CONFIG = CONFIG_DIR / "favorites.json"

# 自定义 Agent 配置文件
CUSTOM_AGENTS_CONFIG = CONFIG_DIR / "custom_agents.json"

# 项目 skills 目录配置文件
PROJECTS_CONFIG = CONFIG_DIR / "projects.json"
NOTES_CONFIG = CONFIG_DIR / "notes.json"

# Skill 标签配置文件（skill 干净名 -> 标签列表）
SKILL_TAGS_CONFIG = CONFIG_DIR / "skill_tags.json"


class SkillDeployerAPI:
    """pywebview API 接口"""
    
    def __init__(self):
        self._load_state()
        # 探测当前进程能否创建目录符号链接（Windows 需管理员权限或开发者模式）
        self.symlink_supported = self._probe_symlink_support()

    def _load_state(self):
        """（重新）加载全部内存状态；备份恢复后也会调用，保证界面与磁盘一致。"""
        self.config = self._load_config()
        self.claude_skills_path = Path(self.config.get("skills_path", CLAUDE_SKILLS_PATH))
        self.favorites = self._load_favorites()
        self.notes = self._load_notes()
        self.custom_agents = self._load_custom_agents()
        self.projects = self._load_projects()
        self.skill_tags = self._load_skill_tags()
        # 被移动到项目目录的内置智能体（避免重启后重新出现在智能体列表）
        self.hidden_builtin = set(self.config.get("hidden_builtin_agents", []))
        # 内置智能体的覆盖配置（编辑名称/路径后持久化，raw 名 -> {name, path}）
        self.builtin_overrides = dict(self.config.get("builtin_agent_overrides", {}))
        # 修复历史遗留的非法路径（粘贴混入 ****/引号 等导致部署抛 WinError123）
        self._repair_stored_paths()

    def _probe_symlink_support(self) -> bool:
        """探测能否创建目录符号链接（Windows 上无权限时抛 WinError 1314）"""
        if sys.platform != 'win32':
            return True
        try:
            import tempfile
            td = tempfile.mkdtemp(prefix="skill-deployer-probe-")
            try:
                src = os.path.join(td, "src")
                lnk = os.path.join(td, "lnk")
                os.mkdir(src)
                os.symlink(src, lnk, target_is_directory=True)
                return True
            finally:
                shutil.rmtree(td, ignore_errors=True)
        except OSError:
            return False

    # ---------- 路径清洗与校验（修复 WinError123 路径语法错误） ----------

    @staticmethod
    def _clean_path_text(raw: str) -> str:
        """清洗路径文本：去首尾空白、包裹的引号/反引号，移除 Windows 非法字符。

        用户常从别处粘贴路径，可能混入 `* ? " < > |`、控制字符或首尾引号，
        这些字符会导致 mkdir/部署抛 WinError123。清洗只移除非法或明显误贴的
        字符，不改变路径本身含义。
        """
        s = (raw or "").strip()
        if not s:
            return ""
        # 先移除 Windows 路径非法字符（* ? " < > |）与控制字符，
        # 再剥首尾包裹的引号/反引号（支持多层包裹，如 `'C:\...'`、****`C:\...`）。
        s = "".join(ch for ch in s if ch not in '*?"<>|' and ord(ch) >= 32)
        s = s.strip()
        while s and s[0] in "'\"`":
            s = s[1:].lstrip()
        while s and s[-1] in "'\"`":
            s = s.rstrip()[:-1].rstrip()
        return s.strip()

    @staticmethod
    def _path_invalid_reason(path) -> Optional[str]:
        """检查路径是否包含 Windows 非法字符/控制字符；合法返回 None。"""
        p = str(path)
        bad = sorted({ch for ch in p if ch in '*?"<>|' or ord(ch) < 32})
        if bad:
            return "路径包含非法字符（%s），请右键编辑该目标，重新填写正确的路径" % " ".join(repr(c) for c in bad)
        return None

    @staticmethod
    def _friendly_path_error(e: Exception, path) -> str:
        """把系统原始 OSError 转成用户可操作的中文提示。"""
        if isinstance(e, OSError) and getattr(e, "winerror", None) == 123:
            return "路径语法不正确（可能含非法字符或引号），请编辑该目标修正路径后重试"
        return str(e)

    def _repair_stored_paths(self):
        """修复历史遗留的非法路径（如粘贴时混入 ****/引号，导致部署抛 WinError123）。

        仅当清洗后路径非空且发生变化时改写内存与磁盘，不改变路径本意。
        """
        changed = False
        for agent in self.custom_agents:
            p = agent.get("path")
            if p:
                clean = self._clean_path_text(p)
                if clean and clean != p:
                    agent["path"] = clean
                    changed = True
        for proj in self.projects:
            p = proj.get("path")
            if p:
                clean = self._clean_path_text(p)
                if clean and clean != p:
                    proj["path"] = clean
                    changed = True
        new_overrides = {}
        for raw, ov in self.builtin_overrides.items():
            ov = dict(ov)
            p = ov.get("path")
            if p:
                clean = self._clean_path_text(p)
                if clean and clean != p:
                    ov["path"] = clean
            new_overrides[raw] = ov
        if new_overrides != self.builtin_overrides:
            self.builtin_overrides = new_overrides
            self.config["builtin_agent_overrides"] = new_overrides
            changed = True
        if changed:
            try:
                self._save_custom_agents()
                self._save_projects()
                self._save_config()
                print("已自动修复配置中的非法路径字符")
            except Exception as e:
                print(f"修复路径后保存失败: {e}")
    
    def _load_config(self) -> dict:
        """加载工具配置"""
        if TOOL_CONFIG_PATH.exists():
            try:
                with open(TOOL_CONFIG_PATH, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return {"skills_path": CLAUDE_SKILLS_PATH}
    
    def _save_config(self):
        """保存工具配置"""
        try:
            TOOL_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(TOOL_CONFIG_PATH, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get_config(self) -> Dict[str, Any]:
        """获取配置"""
        return self.config
    
    def set_skills_path(self, path: str) -> Dict[str, Any]:
        """设置skills路径"""
        try:
            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)
            
            if not target_path.exists():
                return {"success": False, "message": f"路径不存在: {expanded_path}"}
            
            if not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}
            
            self.config["skills_path"] = expanded_path
            self.claude_skills_path = target_path
            self._save_config()
            
            return {"success": True, "message": f"已设置skills路径: {expanded_path}"}
        except Exception as e:
            return {"success": False, "message": f"设置失败: {str(e)}"}
    
    def get_skills_path(self) -> str:
        """获取当前skills路径"""
        return str(self.claude_skills_path)
    
    def select_folder(self) -> str:
        """打开文件夹选择对话框"""
        try:
            import webview
            window = webview.windows[0]
            result = window.create_file_dialog(
                webview.FOLDER_DIALOG,
                allow_multiple=False
            )
            if result and len(result) > 0:
                return result[0]
            return ""
        except Exception as e:
            print(f"选择文件夹失败: {e}")
            return ""
    
    def _load_favorites(self) -> set:
        """加载收藏配置"""
        if FAVORITES_CONFIG.exists():
            try:
                with open(FAVORITES_CONFIG, 'r', encoding='utf-8') as f:
                    return set(json.load(f))
            except Exception:
                pass
        return set()
    
    def _save_favorites(self):
        """保存收藏配置"""
        try:
            FAVORITES_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with open(FAVORITES_CONFIG, 'w', encoding='utf-8') as f:
                json.dump(list(self.favorites), f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")

    def _load_notes(self) -> Dict[str, str]:
        """加载 skill 备注（按 skill 名）"""
        if NOTES_CONFIG.exists():
            try:
                with open(NOTES_CONFIG, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_notes(self):
        """保存 skill 备注"""
        try:
            NOTES_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with open(NOTES_CONFIG, 'w', encoding='utf-8') as f:
                json.dump(self.notes, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存备注失败: {e}")

    def get_skill_note(self, name: str) -> str:
        """获取 skill 备注"""
        return self.notes.get(name, "")

    def save_skill_note(self, name: str, text: str) -> Dict[str, Any]:
        """保存 skill 备注（空文本时移除记录）"""
        try:
            if not name or not name.strip():
                return {"success": False, "message": "skill 名无效"}
            if text and text.strip():
                self.notes[name] = text
            else:
                self.notes.pop(name, None)
            self._save_notes()
            return {"success": True, "message": "备注已保存" if text and text.strip() else "备注已清除"}
        except Exception as e:
            return {"success": False, "message": f"保存备注失败: {str(e)}"}
    
    def _load_custom_agents(self) -> List[Dict[str, str]]:
        """加载自定义 Agent 配置"""
        if CUSTOM_AGENTS_CONFIG.exists():
            try:
                with open(CUSTOM_AGENTS_CONFIG, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []
    
    def _save_custom_agents(self):
        """保存自定义 Agent 配置"""
        try:
            CUSTOM_AGENTS_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with open(CUSTOM_AGENTS_CONFIG, 'w', encoding='utf-8') as f:
                json.dump(self.custom_agents, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存自定义 Agent 失败: {e}")

    def _load_projects(self) -> List[Dict[str, str]]:
        """加载项目 skills 目录配置"""
        if PROJECTS_CONFIG.exists():
            try:
                with open(PROJECTS_CONFIG, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def _save_projects(self):
        """保存项目 skills 目录配置"""
        try:
            PROJECTS_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with open(PROJECTS_CONFIG, 'w', encoding='utf-8') as f:
                json.dump(self.projects, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存项目配置失败: {e}")

    def _load_skill_tags(self) -> Dict[str, List[str]]:
        """加载 skill 标签配置（key 为去[系统]前缀后的 skill 名）"""
        if SKILL_TAGS_CONFIG.exists():
            try:
                with open(SKILL_TAGS_CONFIG, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return {str(k): [t for t in (v or []) if isinstance(t, str)] for k, v in data.items()}
            except Exception:
                pass
        return {}

    def _save_skill_tags(self):
        """保存 skill 标签配置"""
        try:
            SKILL_TAGS_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            with open(SKILL_TAGS_CONFIG, 'w', encoding='utf-8') as f:
                json.dump(self.skill_tags, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存标签配置失败: {e}")

    @staticmethod
    def _normalize_tags(tags) -> List[str]:
        """清洗标签：去空白、去重、限长、去竖线"""
        seen = set()
        out = []
        for t in tags or []:
            if not isinstance(t, str):
                continue
            t = t.strip().replace("|", "").replace("\r", " ").replace("\n", " ")[:30]
            if t and t not in seen:
                seen.add(t)
                out.append(t)
        return out

    def add_project(self, name: str, path: str) -> Dict[str, Any]:
        """添加项目 skills 目录"""
        try:
            if not name or not name.strip():
                return {"success": False, "message": "名称不能为空"}

            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)

            # 路径已存在但非目录时拒绝；路径不存在则允许（添加时自动创建 skills 文件夹）
            if target_path.exists() and not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}

            # 检查是否已存在同名项目
            for proj in self.projects:
                if proj["name"] == name.strip():
                    return {"success": False, "message": f"已存在同名项目: {name}"}

            new_proj = {
                "name": name.strip(),
                "icon": "📁",
                "path": expanded_path,
                "type": "project"
            }

            self.projects.append(new_proj)
            self._save_projects()

            # 自动检测并创建部署目录（配置路径是 skills 则直接用，否则在其下创建 .openwork/skills）
            deploy_path = self._agent_deploy_dir(target_path, target_type="project")
            created_msg = ""
            if not deploy_path.exists():
                try:
                    deploy_path.mkdir(parents=True, exist_ok=True)
                    created_msg = f"，已自动创建 {deploy_path}"
                except Exception as e:
                    created_msg = f"，但自动创建 skills 目录失败: {str(e)}"

            return {"success": True, "message": f"已添加项目: {name}{created_msg}"}
        except Exception as e:
            return {"success": False, "message": f"添加失败: {str(e)}"}

    def remove_project(self, name: str) -> Dict[str, Any]:
        """删除项目目录配置（不删除磁盘上的 skills 文件夹）"""
        try:
            original_len = len(self.projects)
            self.projects = [p for p in self.projects if p["name"] != name]

            if len(self.projects) == original_len:
                return {"success": False, "message": f"未找到项目: {name}"}

            self._save_projects()
            return {"success": True, "message": f"已删除项目: {name}"}
        except Exception as e:
            return {"success": False, "message": f"删除失败: {str(e)}"}

    def update_project(self, old_name: str, new_name: str, path: str) -> Dict[str, Any]:
        """编辑项目目录（名称和路径），并自动创建部署目录"""
        try:
            new_name = (new_name or "").strip()
            if not new_name:
                return {"success": False, "message": "名称不能为空"}

            # 查找要编辑的项目
            target = next((p for p in self.projects if p["name"] == old_name), None)
            if not target:
                return {"success": False, "message": f"未找到项目: {old_name}"}

            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)

            # 路径已存在但非目录时拒绝；路径不存在则允许（保存时自动创建 skills 文件夹）
            if target_path.exists() and not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}

            # 同名冲突检查（排除自身）
            for proj in self.projects:
                if proj["name"] == new_name and proj["name"] != old_name:
                    return {"success": False, "message": f"已存在同名项目: {new_name}"}

            target["name"] = new_name
            target["path"] = expanded_path
            self._save_projects()

            # 自动创建部署目录
            deploy_path = self._agent_deploy_dir(target_path, target_type="project")
            created_msg = ""
            if not deploy_path.exists():
                try:
                    deploy_path.mkdir(parents=True, exist_ok=True)
                    created_msg = f"，已自动创建 {deploy_path}"
                except Exception as e:
                    created_msg = f"，但自动创建 skills 目录失败: {str(e)}"

            return {"success": True, "message": f"已更新项目: {new_name}{created_msg}"}
        except Exception as e:
            return {"success": False, "message": f"更新失败: {str(e)}"}

    def _scan_projects(self, source_names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """扫描所有项目 skills 目录"""
        projects = []
        for proj in self.projects:
            path = Path(proj["path"])
            deploy_path = self._agent_deploy_dir(path, target_type="project")
            projects.append({
                "name": proj["name"],
                "icon": proj.get("icon", "📁"),
                "path": proj["path"],
                "deploy_path": str(deploy_path),
                "exists": deploy_path.exists(),
                **self._diff_badge(deploy_path, source_names),
                "custom": True
            })
        return projects
    
    def add_custom_agent(self, name: str, path: str) -> Dict[str, Any]:
        """添加自定义 Agent"""
        try:
            if not name or not name.strip():
                return {"success": False, "message": "名称不能为空"}

            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)

            # 路径已存在但非目录时拒绝；路径不存在则允许（添加时自动创建 skills 文件夹）
            if target_path.exists() and not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}
            
            # 检查是否已存在同名 Agent（含内置覆盖名）
            taken = set(a["name"] for a in AGENTS)
            taken.update(ov.get("name") for ov in self.builtin_overrides.values() if ov.get("name"))
            taken.update(a["name"] for a in self.custom_agents)
            if name.strip() in taken:
                return {"success": False, "message": f"已存在同名 Agent: {name}"}
            
            new_agent = {
                "name": name.strip(),
                "icon": "📁",
                "path": expanded_path,
                "type": "custom"
            }
            
            self.custom_agents.append(new_agent)
            self._save_custom_agents()

            # 自动检测并创建部署目录（配置路径是 skills 则直接用，否则在其下创建 skills 子文件夹；Agent 不使用 .openwork）
            deploy_path = self._agent_deploy_dir(target_path)
            created_msg = ""
            if not deploy_path.exists():
                try:
                    deploy_path.mkdir(parents=True, exist_ok=True)
                    created_msg = f"，已自动创建 {deploy_path}"
                except Exception as e:
                    created_msg = f"，但自动创建 skills 目录失败: {str(e)}"
            
            return {"success": True, "message": f"已添加 Agent: {name}{created_msg}"}
        except Exception as e:
            return {"success": False, "message": f"添加失败: {str(e)}"}
    
    def remove_custom_agent(self, name: str) -> Dict[str, Any]:
        """删除自定义 Agent"""
        try:
            original_len = len(self.custom_agents)
            self.custom_agents = [a for a in self.custom_agents if a["name"] != name]
            
            if len(self.custom_agents) == original_len:
                return {"success": False, "message": f"未找到自定义 Agent: {name}"}
            
            self._save_custom_agents()
            return {"success": True, "message": f"已删除 Agent: {name}"}
        except Exception as e:
            return {"success": False, "message": f"删除失败: {str(e)}"}
    
    def update_custom_agent(self, old_name: str, new_name: str, path: str) -> Dict[str, Any]:
        """编辑自定义 Agent（名称和路径），并自动创建部署目录"""
        try:
            new_name = (new_name or "").strip()
            if not new_name:
                return {"success": False, "message": "名称不能为空"}
            
            # 查找要编辑的 Agent
            target = next((a for a in self.custom_agents if a["name"] == old_name), None)
            if not target:
                return {"success": False, "message": f"未找到自定义 Agent: {old_name}"}

            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)

            # 路径已存在但非目录时拒绝；路径不存在则允许（保存时自动创建 skills 文件夹）
            if target_path.exists() and not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}
            
            # 同名冲突检查（排除自身，含内置覆盖名）
            taken = set(a["name"] for a in AGENTS)
            taken.update(ov.get("name") for ov in self.builtin_overrides.values() if ov.get("name"))
            taken.update(a["name"] for a in self.custom_agents)
            taken.discard(old_name)
            if new_name in taken:
                return {"success": False, "message": f"已存在同名 Agent: {new_name}"}
            
            target["name"] = new_name
            target["path"] = expanded_path
            self._save_custom_agents()

            # 自动创建部署目录
            deploy_path = self._agent_deploy_dir(target_path)
            created_msg = ""
            if not deploy_path.exists():
                try:
                    deploy_path.mkdir(parents=True, exist_ok=True)
                    created_msg = f"，已自动创建 {deploy_path}"
                except Exception as e:
                    created_msg = f"，但自动创建 skills 目录失败: {str(e)}"
            
            return {"success": True, "message": f"已更新 Agent: {new_name}{created_msg}"}
        except Exception as e:
            return {"success": False, "message": f"更新失败: {str(e)}"}
    
    def update_builtin_agent(self, old_name: str, new_name: str, path: str) -> Dict[str, Any]:
        """编辑内置智能体：覆盖其显示名称/路径（持久化到 config）"""
        try:
            raw = self._builtin_raw_name(old_name)
            if raw is None:
                return {"success": False, "message": f"未找到内置智能体: {old_name}"}
            new_name = (new_name or "").strip()
            if not new_name:
                return {"success": False, "message": "名称不能为空"}
            raw = self._clean_path_text(path)
            if not raw:
                return {"success": False, "message": "路径无效"}
            expanded_path = os.path.expanduser(raw).replace("/", os.sep)
            target_path = Path(expanded_path)
            if target_path.exists() and not target_path.is_dir():
                return {"success": False, "message": f"路径不是目录: {expanded_path}"}

            # 同名冲突（排除自身）
            taken = set()
            for a in AGENTS:
                if a["name"] == raw:
                    continue
                taken.add(self.builtin_overrides.get(a["name"], {}).get("name") or a["name"])
            taken.update(a["name"] for a in self.custom_agents)
            if new_name in taken:
                return {"success": False, "message": f"已存在同名 Agent: {new_name}"}

            self.builtin_overrides[raw] = {"name": new_name, "path": expanded_path}
            self.config["builtin_agent_overrides"] = self.builtin_overrides
            self._save_config()
            return {"success": True, "message": f"已更新内置智能体: {old_name} → {new_name}"}
        except Exception as e:
            return {"success": False, "message": f"更新失败: {str(e)}"}

    def remove_builtin_agent(self, name: str) -> Dict[str, Any]:
        """从窗口移除内置智能体（仅隐藏显示，可通过设置恢复）"""
        try:
            raw = self._builtin_raw_name(name)
            if raw is None:
                return {"success": False, "message": f"未找到内置智能体: {name}"}
            self.hidden_builtin.add(raw)
            self.config["hidden_builtin_agents"] = sorted(self.hidden_builtin)
            self._save_config()
            return {"success": True, "message": f"已移除内置智能体: {name}（可在 设置 → 恢复内置智能体 找回）"}
        except Exception as e:
            return {"success": False, "message": f"移除失败: {str(e)}"}

    def restore_builtin_agent(self, name: str) -> Dict[str, Any]:
        """恢复被移除（隐藏）的内置智能体"""
        try:
            raw = self._builtin_raw_name(name)
            if raw is not None and raw in self.hidden_builtin:
                self.hidden_builtin.discard(raw)
                self.config["hidden_builtin_agents"] = sorted(self.hidden_builtin)
                self._save_config()
                display = self.builtin_overrides.get(raw, {}).get("name") or raw
                return {"success": True, "message": f"已恢复内置智能体: {display}"}
            return {"success": False, "message": f"未找到已隐藏的内置智能体: {name}"}
        except Exception as e:
            return {"success": False, "message": f"恢复失败: {str(e)}"}

    def get_skills_and_agents(self) -> Dict[str, Any]:
        """获取所有skills、agents和项目目录信息"""
        skills = self._scan_skills()
        # 源目录扫描一次，供所有 Agent/项目的差异计数复用
        source_names = self._scan_dir_skill_names(self.claude_skills_path)
        agents = self._scan_agents(source_names)
        projects = self._scan_projects(source_names)
        return {
            "skills": skills,
            "agents": agents,
            "projects": projects,
            "favorites": list(self.favorites),
            "skill_tags": self.skill_tags,
            "hidden_builtin_agents": self._hidden_builtin_display_names(),
            "symlink_supported": self.symlink_supported
        }
    
    def _scan_skills(self) -> List[Dict[str, str]]:
        """扫描Claude skills目录"""
        skills = []
        
        if not self.claude_skills_path.exists():
            return skills
        
        # 扫描用户skills
        for item in self.claude_skills_path.iterdir():
            if item.is_dir() and self._is_skill_dir_name(item.name):
                skill_md = item / "SKILL.md"
                readme_md = item / "README.md"
                if skill_md.exists():
                    skills.append({
                        "name": item.name,
                        "path": str(item),
                        "description": self._extract_description(skill_md),
                        "has_note": bool(self.notes.get(item.name, "").strip()),
                        "note_preview": self.notes.get(item.name, "")[:200]
                    })
                elif readme_md.exists():
                    skills.append({
                        "name": item.name,
                        "path": str(item),
                        "description": self._extract_description(readme_md),
                        "has_note": bool(self.notes.get(item.name, "").strip()),
                        "note_preview": self.notes.get(item.name, "")[:200]
                    })
        
        # 扫描系统skills
        system_skills_path = self.claude_skills_path / ".system"
        if system_skills_path.exists():
            for item in system_skills_path.iterdir():
                if item.is_dir() and not item.name.startswith('.'):
                    skill_md = item / "SKILL.md"
                    readme_md = item / "README.md"
                    if skill_md.exists():
                        skills.append({
                            "name": f"[系统] {item.name}",
                            "path": str(item),
                            "description": self._extract_description(skill_md),
                            "has_note": bool(self.notes.get(f"[系统] {item.name}", "").strip())
                        })
                    elif readme_md.exists():
                        skills.append({
                            "name": f"[系统] {item.name}",
                            "path": str(item),
                            "description": self._extract_description(readme_md),
                            "has_note": bool(self.notes.get(f"[系统] {item.name}", "").strip())
                        })
        
        return skills
    
    def _extract_description(self, skill_md: Path) -> str:
        """从SKILL.md或README.md提取描述"""
        try:
            with open(skill_md, 'r', encoding='utf-8') as f:
                content = f.read(2000)
            
            # 尝试从 description: 字段提取
            if 'description:' in content:
                for line in content.split('\n'):
                    if line.strip().startswith('description:'):
                        desc = line.split(':', 1)[1].strip()
                        desc = desc.strip('"').strip("'")
                        return desc[:100] + "..." if len(desc) > 100 else desc
            
            # 如果没有 description 字段，从标题和第一段提取
            lines = content.split('\n')
            desc_lines = []
            in_content = False
            for line in lines:
                # 跳过标题行
                if line.startswith('#'):
                    continue
                # 跳过空行
                if not line.strip():
                    if desc_lines:
                        break
                    continue
                # 跳过代码块
                if line.startswith('```'):
                    if desc_lines:
                        break
                    continue
                desc_lines.append(line.strip())
                # 只取前几行
                if len(desc_lines) >= 3:
                    break
            
            if desc_lines:
                desc = ' '.join(desc_lines)
                return desc[:100] + "..." if len(desc) > 100 else desc
        except Exception:
            pass
        return "无描述"
    
    def _scan_agents(self, source_names: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """扫描所有agents"""
        agents = []
        
        # 内置 Agent（被移动到项目目录或主动移除的已隐藏；可被覆盖编辑名称/路径）
        for agent in AGENTS:
            if agent["name"] in self.hidden_builtin:
                continue
            ov = self.builtin_overrides.get(agent["name"], {})
            name = ov.get("name") or agent["name"]
            path = ov.get("path") or agent["path"]
            path_obj = Path(path)
            deploy_path = self._agent_deploy_dir(path_obj)
            agents.append({
                "name": name,
                "icon": agent["icon"],
                "path": path,
                "deploy_path": str(deploy_path),
                "exists": deploy_path.exists(),
                **self._diff_badge(deploy_path, source_names),
                "custom": False
            })
        
        # 自定义 Agent
        for agent in self.custom_agents:
            path = Path(agent["path"])
            deploy_path = self._agent_deploy_dir(path)
            agents.append({
                "name": agent["name"],
                "icon": agent.get("icon", "📁"),
                "path": agent["path"],
                "deploy_path": str(deploy_path),
                "exists": deploy_path.exists(),
                **self._diff_badge(deploy_path, source_names),
                "custom": True
            })
        
        return agents

    # ---------- Skill 目录差异（Agent 目录 vs 源目录） ----------

    # 这些目录不是 skill，扫描差异时必须排除（_备份/_归档 在外部技能目录中很常见）
    SKILL_DIR_SKIP_NAMES = {".system", "_备份", "_归档", "node_modules", "__pycache__"}

    @classmethod
    def _is_skill_dir_name(cls, name: str) -> bool:
        """目录名是否可能是 skill（排除隐藏目录与备份/归档目录）。"""
        return bool(name) and not name.startswith('.') and name not in cls.SKILL_DIR_SKIP_NAMES

    @staticmethod
    def _is_link_like(path: Path) -> bool:
        """判断路径是否为符号链接或 Windows 目录联结（junction）。"""
        try:
            if os.path.islink(str(path)):
                return True
            return hasattr(os.path, "isjunction") and os.path.isjunction(str(path))
        except OSError:
            return False

    # skill 源目录改名时常见的来源后缀（如「xxx（自研）」→ 链接仍用旧名「xxx」）
    SKILL_SOURCE_SUFFIXES = ("（自研）", "(自研)", "（第三方）", "(第三方)", "（原创）", "(原创)")

    @classmethod
    def _skill_base_name(cls, name: str) -> str:
        """去掉来源后缀得到基础名，用于把改名后的源目录与旧链接名归一。"""
        for suffix in cls.SKILL_SOURCE_SUFFIXES:
            if name.endswith(suffix):
                return name[:-len(suffix)].strip()
        return name

    @classmethod
    def _source_alias_map(cls, source_names: List[str]) -> Dict[str, str]:
        """构建「别名 → 规范名」映射：原名优先，别名（去后缀）不冲突时追加。"""
        aliases: Dict[str, str] = {}
        for name in source_names:
            aliases.setdefault(name, name)
        for name in source_names:
            base = cls._skill_base_name(name)
            if base and base != name and base not in aliases:
                aliases[base] = name
        return aliases

    def _is_skill_entry(self, entry: Path) -> bool:
        """判断 skills 目录下的直接子目录项是否算一个插件。

        源目录中也有以包形式发布的插件（根目录不一定有 SKILL.md），因此这里
        按 skills 目录惯例将每个非隐藏、非备份目录视为一个插件。断链仍计为已部署项。
        """
        try:
            if not self._is_skill_dir_name(entry.name):
                return False
            if self._is_link_like(entry):
                return True
            if not entry.is_dir():
                return False
            # 工具包源码目录名中带版本号，跳过版本号识别到的同一类发行包。
            if entry.name.lower().startswith("agent-reach-"):
                return False
            return True
        except OSError:
            return False

    def _scan_dir_skill_names(self, path: Path) -> List[str]:
        """扫描一个 skills 目录下的 skill 名称（不递归，忽略隐藏/备份目录）。"""
        names: List[str] = []
        try:
            if not path or not path.is_dir():
                return names
            for entry in path.iterdir():
                if self._is_skill_entry(entry):
                    names.append(entry.name)
        except OSError:
            pass
        return sorted(names)

    def _diff_for_target(self, deploy_path: Path, source_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """计算目标目录相对源目录的差异：extra=多出（仅目标有），missing=缺少（仅源有）。"""
        source_list = source_names if source_names is not None else self._scan_dir_skill_names(self.claude_skills_path)
        src = set(source_list)
        aliases = self._source_alias_map(source_list)
        # 目标就是源目录时不存在差异（避免把同一批 skill 误判为「多出」）
        try:
            if deploy_path and deploy_path.resolve() == self.claude_skills_path.resolve():
                return {"extra": [], "missing": [], "source_names": sorted(src)}
        except OSError:
            pass

        target = set()
        try:
            if deploy_path and deploy_path.is_dir():
                # 部署链接可能沿用旧名称：① 链接指向仍存在的源目录 → 按解析路径取规范名；
                # ② 源目录改名后链接悬空（如 xxx → xxx（自研））→ 按别名归一化。
                # 两者都避免把同一个 skill 误报为「一多一少」。
                source_by_resolved = {}
                for source_name in src:
                    try:
                        source_by_resolved[(self.claude_skills_path / source_name).resolve()] = source_name
                    except OSError:
                        pass
                for entry in deploy_path.iterdir():
                    if not self._is_skill_entry(entry):
                        continue
                    canonical_name = None
                    if self._is_link_like(entry):
                        try:
                            canonical_name = source_by_resolved.get(entry.resolve())
                        except OSError:
                            pass
                        # 悬空链接（源目录改名）或解析失败时，用别名匹配链接名
                        if canonical_name is None:
                            canonical_name = aliases.get(entry.name)
                    target.add(canonical_name or entry.name)
        except OSError:
            pass
        return {
            "extra": sorted(target - src),
            "missing": sorted(src - target),
            "source_names": sorted(src),
        }

    def _diff_badge(self, deploy_path: Path, source_names: Optional[List[str]] = None) -> Dict[str, int]:
        """供 Agent/项目列表卡片显示的两个差异计数。"""
        try:
            diff = self._diff_for_target(deploy_path, source_names)
            return {"diff_extra": len(diff["extra"]), "diff_missing": len(diff["missing"])}
        except Exception:
            return {"diff_extra": 0, "diff_missing": 0}

    def get_agent_skill_diff(self, target_name: str) -> Dict[str, Any]:
        """返回某个 Agent/项目目录相对源目录的差异明细（点击数字时调用）。"""
        try:
            target = self._resolve_target(target_name)
            if not target:
                return {"success": False, "message": f"未找到目标: {target_name}"}

            agent_path = Path(os.path.expanduser(target["path"]))
            deploy_path = self._agent_deploy_dir(agent_path, target.get("type", "agent"))
            diff = self._diff_for_target(deploy_path)

            extra = []
            for name in diff["extra"]:
                p = deploy_path / name
                is_link = self._is_link_like(p)
                try:
                    exists = p.exists()
                except OSError:
                    exists = False
                extra.append({
                    "name": name,
                    "path": str(p),
                    # 断链时打开其所在目录，至少能看到残留条目
                    "open_path": str(p) if exists else str(deploy_path),
                    "is_link": is_link,
                    "exists": exists,
                })

            missing = []
            for name in diff["missing"]:
                p = self._resolve_skill_path(name)
                missing.append({
                    "name": name,
                    "path": str(p),
                    "open_path": str(p),
                    "is_link": False,
                    "exists": p.exists(),
                })

            return {
                "success": True,
                "agent": target_name,
                "deploy_path": str(deploy_path),
                "source_path": str(self.claude_skills_path),
                "extra": extra,
                "missing": missing,
            }
        except Exception as e:
            return {"success": False, "message": f"读取目录差异失败: {str(e)}"}

    def migrate_skill_to_source(self, target_name: str, skill_name: str) -> Dict[str, Any]:
        """把 Agent 目录中「多出」的 skill 剪切到源目录，并在原位置建立符号链接。"""
        src_path = None
        try:
            target = self._resolve_target(target_name)
            if not target:
                return {"success": False, "message": f"未找到目标: {target_name}"}

            name = (skill_name or "").strip()
            if not self._is_skill_dir_name(name) or "/" in name or "\\" in name or name in (".", ".."):
                return {"success": False, "message": "skill 名称非法"}
            if name.lower().startswith("agent-reach-"):
                return {"success": False, "message": "工具包源码不是单独的插件，不能迁移"}

            agent_path = Path(os.path.expanduser(target["path"]))
            deploy_path = self._agent_deploy_dir(agent_path, target.get("type", "agent"))
            src_path = deploy_path / name
            dst_path = self.claude_skills_path / name

            if not self._lexists(src_path):
                return {"success": False, "message": f"未找到 skill: {name}"}
            if self._is_link_like(src_path):
                return {"success": False, "message": f"{name} 已是链接，无需迁移"}
            if self._lexists(dst_path):
                return {"success": False, "message": f"源目录已存在同名 skill: {name}，请先改名或清理"}
            if not self._is_skill_entry(src_path):
                return {"success": False, "message": f"{name} 不是有效的 skill 目录"}

            # 安全校验：目标不能在源目录内，且待迁移项必须位于该 Agent 的部署目录下
            try:
                src_resolved = src_path.resolve()
                deploy_resolved = deploy_path.resolve()
                source_resolved = self.claude_skills_path.resolve()
                if src_resolved == source_resolved or self._path_within(src_resolved, source_resolved):
                    return {"success": False, "message": "保护: skill 已位于源目录"}
                if src_resolved == deploy_resolved or not self._path_within(src_resolved, deploy_resolved):
                    return {"success": False, "message": "保护: skill 路径异常，拒绝迁移"}
            except OSError:
                return {"success": False, "message": "读取路径失败，拒绝迁移"}

            self.claude_skills_path.mkdir(parents=True, exist_ok=True)
            self._clear_readonly(src_path)
            shutil.move(str(src_path), str(dst_path))

            try:
                self._deploy_symlink(dst_path, src_path)
            except Exception:
                # 建链失败则回滚，避免 skill 从 Agent 目录消失
                try:
                    self._clear_readonly(dst_path)
                    shutil.move(str(dst_path), str(src_path))
                except Exception:
                    pass
                raise

            return {
                "success": True,
                "message": f"已迁移 {name} → 源目录，并在 {target_name} 原位置建立符号链接",
            }
        except Exception as e:
            return {"success": False, "message": f"迁移失败: {self._friendly_path_error(e, src_path or '')}"}

    def deploy_skill_to_target(self, target_name: str, skill_name: str, method: str = "symlink") -> Dict[str, Any]:
        """把源目录中缺失的单个 skill 部署到指定 Agent/项目（符号链接或完整复制）。"""
        try:
            name = (skill_name or "").strip()
            if not self._is_skill_dir_name(name) or "/" in name or "\\" in name or name in (".", ".."):
                return {"success": False, "message": "skill 名称非法"}

            source = self._resolve_skill_path(name)
            if not source.exists() or not source.is_dir():
                return {"success": False, "message": f"源目录中未找到 skill: {name}"}

            target = self._resolve_target(target_name)
            if not target:
                return {"success": False, "message": f"未找到目标: {target_name}"}

            agent_path = Path(os.path.expanduser(target["path"]))
            deploy_path = self._agent_deploy_dir(agent_path, target.get("type", "agent"))
            if self._lexists(deploy_path / name):
                return {"success": False, "message": f"{target_name} 中已存在同名 skill: {name}"}

            result = self.deploy_skills([name], [target_name], method)
            if result.get("success"):
                result["message"] = f"已为 {target_name} 部署 {name}（{'硬链接/完整复制' if method == 'copy' else '符号链接'}）"
            return result
        except Exception as e:
            return {"success": False, "message": f"部署失败: {str(e)}"}

    def delete_skill_from_target(self, target_name: str, skill_name: str) -> Dict[str, Any]:
        """删除「多出」项：只删 Agent/项目 部署目录里的该 skill，绝不动源目录。

        与 delete_skills_from_agents 的区别：单项精确删除，供差异弹窗的「删除」按钮使用。
        实体目录会被整目录删除（不可恢复），符号链接/悬空链接仅删链接本身。
        """
        try:
            name = (skill_name or "").strip()
            if not self._is_skill_dir_name(name) or "/" in name or "\\" in name or name in (".", ".."):
                return {"success": False, "message": "skill 名称非法"}

            target = self._resolve_target(target_name)
            if not target:
                return {"success": False, "message": f"未找到目标: {target_name}"}

            agent_path = Path(os.path.expanduser(target["path"]))
            deploy_path = self._agent_deploy_dir(agent_path, target.get("type", "agent"))
            victim = deploy_path / name

            if not self._lexists(victim):
                return {"success": False, "message": f"{target_name} 中未找到 skill: {name}"}

            # 安全校验：目标必须是该 Agent 部署目录的直接子项；源目录本身绝不删
            try:
                deploy_resolved = deploy_path.resolve()
                victim_resolved = victim.resolve()
                source_resolved = self.claude_skills_path.resolve()
                if victim_resolved == deploy_resolved or self._path_within(victim_resolved, source_resolved):
                    return {"success": False, "message": "保护: 拒绝删除源目录或部署目录本身"}
                if not self._path_within(Path(os.path.abspath(str(victim))), Path(os.path.abspath(str(deploy_path)))):
                    return {"success": False, "message": "保护: skill 路径异常，拒绝删除"}
            except OSError:
                return {"success": False, "message": "读取路径失败，拒绝删除"}

            is_link = self._is_link_like(victim)
            self._force_rmtree(victim)
            return {
                "success": True,
                "message": f"已删除 {target_name} 中的 {name}" + ("（仅链接）" if is_link else "（目录）"),
            }
        except Exception as e:
            return {"success": False, "message": f"删除失败: {str(e)}"}

    def get_skill_readme(self, skill_name: str) -> str:
        """获取skill的README内容"""
        clean_name = skill_name.replace("[系统] ", "")
        
        # 查找skill目录
        skill_path = self.claude_skills_path / clean_name
        if not skill_path.exists():
            skill_path = self.claude_skills_path / ".system" / clean_name
        
        if not skill_path.exists():
            return "未找到该Skill"
        
        # 尝试读取README
        readme_files = ["README.md", "readme.md", "README", "readme"]
        for readme_name in readme_files:
            readme_path = skill_path / readme_name
            if readme_path.exists():
                try:
                    with open(readme_path, 'r', encoding='utf-8') as f:
                        return f.read()
                except Exception as e:
                    return f"读取失败: {str(e)}"
        
        # 没有README，读取SKILL.md
        skill_md = skill_path / "SKILL.md"
        if skill_md.exists():
            try:
                with open(skill_md, 'r', encoding='utf-8') as f:
                    return f.read()
            except Exception as e:
                return f"读取失败: {str(e)}"
        
        return "该Skill没有README或SKILL.md文件"
    
    def set_skill_favorite(self, skill_name: str, favorited: bool) -> bool:
        """设置skill的收藏状态"""
        if favorited:
            self.favorites.add(skill_name)
        else:
            self.favorites.discard(skill_name)
        self._save_favorites()
        return True

    def set_skill_tags(self, skill_names: List[str], tags: List[str]) -> Dict[str, Any]:
        """为指定 skill 批量追加标签（多标签并存、去重；空 tags 则清除），返回更新后的完整标签表"""
        try:
            clean_tags = self._normalize_tags(tags)
            # 用完整名做 key（含 [系统] 前缀），避免与同名用户 skill 互相污染
            names = [n for n in (skill_names or [])]
            names = [n for n in names if n and n not in (".", "..") and "/" not in n and "\\" not in n]
            if not names:
                return {"success": False, "message": "未指定有效的 skill", "skill_tags": self.skill_tags}
            for n in names:
                if clean_tags:
                    # 追加合并：已有标签 + 新标签（去重保序），不再覆盖
                    cur = self.skill_tags.get(n, [])
                    merged = list(dict.fromkeys(list(cur) + list(clean_tags)))
                    self.skill_tags[n] = merged
                else:
                    self.skill_tags.pop(n, None)
            self._save_skill_tags()
            return {
                "success": True,
                "message": f"已为 {len(names)} 个 skill 添加标签（共 {len(clean_tags)} 个）",
                "skill_tags": self.skill_tags
            }
        except Exception as e:
            return {"success": False, "message": f"设置标签失败: {str(e)}", "skill_tags": self.skill_tags}

    def remove_skill_tags(self, skill_names: List[str], tags: List[str]) -> Dict[str, Any]:
        """从指定 skill 上移除指定标签（保留其余标签）"""
        try:
            clean_tags = set(self._normalize_tags(tags))
            names = [n.replace("[系统] ", "") for n in (skill_names or [])]
            names = [n for n in names if n and n not in (".", "..") and "/" not in n and "\\" not in n]
            if not names:
                return {"success": False, "message": "未指定有效的 skill", "skill_tags": self.skill_tags}
            if not clean_tags:
                return {"success": False, "message": "未指定要清理的标签", "skill_tags": self.skill_tags}
            changed = 0
            for n in names:
                lst = self.skill_tags.get(n)
                if lst:
                    new_lst = [t for t in lst if t not in clean_tags]
                    if len(new_lst) != len(lst):
                        changed += 1
                        if new_lst:
                            self.skill_tags[n] = new_lst
                        else:
                            self.skill_tags.pop(n, None)
            self._save_skill_tags()
            return {
                "success": True,
                "message": f"已从 {len(names)} 个 skill 清理 {len(clean_tags)} 个标签（{changed} 个实际变更）",
                "skill_tags": self.skill_tags
            }
        except Exception as e:
            return {"success": False, "message": f"清理标签失败: {str(e)}", "skill_tags": self.skill_tags}

    def rename_tag(self, old_tag: str, new_tag: str) -> Dict[str, Any]:
        """重命名标签（所有 skill 同步）"""
        try:
            old_tag = (old_tag or "").strip()
            new_tag = self._normalize_tags([new_tag])
            if not old_tag:
                return {"success": False, "message": "标签不能为空", "skill_tags": self.skill_tags}
            if not new_tag:
                return {"success": False, "message": "新名称不能为空", "skill_tags": self.skill_tags}
            new_tag = new_tag[0]
            if old_tag == new_tag:
                return {"success": True, "message": "名称未变化", "skill_tags": self.skill_tags}
            found = any(old_tag in v for v in self.skill_tags.values())
            if not found:
                return {"success": False, "message": f"标签「{old_tag}」不存在", "skill_tags": self.skill_tags}
            for n in list(self.skill_tags.keys()):
                lst = self.skill_tags.get(n)
                if not lst:
                    continue
                replaced = False
                new_lst = []
                for t in lst:
                    if t == old_tag:
                        if new_tag not in new_lst:
                            new_lst.append(new_tag)
                        replaced = True
                    elif t not in new_lst:
                        new_lst.append(t)
                if replaced:
                    self.skill_tags[n] = new_lst
            self._save_skill_tags()
            return {
                "success": True,
                "message": f"已重命名标签: {old_tag} → {new_tag}",
                "skill_tags": self.skill_tags
            }
        except Exception as e:
            return {"success": False, "message": f"重命名标签失败: {str(e)}", "skill_tags": self.skill_tags}

    def delete_tag(self, tag: str) -> Dict[str, Any]:
        """删除标签（从所有 skill 移除）"""
        try:
            tag = (tag or "").strip()
            if not tag:
                return {"success": False, "message": "标签不能为空", "skill_tags": self.skill_tags}
            removed = 0
            for n in list(self.skill_tags.keys()):
                lst = self.skill_tags.get(n)
                if lst and tag in lst:
                    self.skill_tags[n] = [t for t in lst if t != tag]
                    removed += 1
            self.skill_tags = {k: v for k, v in self.skill_tags.items() if v}
            self._save_skill_tags()
            return {
                "success": True,
                "message": f"已删除标签「{tag}」（影响 {removed} 个 skill）",
                "skill_tags": self.skill_tags
            }
        except Exception as e:
            return {"success": False, "message": f"删除标签失败: {str(e)}", "skill_tags": self.skill_tags}
    
    def open_folder(self, path: str) -> bool:
        """打开文件夹"""
        # 如果路径为空，使用默认路径
        if not path:
            path = "~/.claude/skills"
        
        try:
            # 展开~为完整路径
            expanded_path = os.path.expanduser(path)
            
            # 尝试多种方式打开文件夹
            if os.path.exists(expanded_path):
                # Windows: 使用explorer
                if sys.platform == 'win32':
                    # 使用explorer打开文件夹
                    subprocess.Popen(['explorer', expanded_path], creationflags=subprocess.CREATE_NO_WINDOW)
                    return True
                # macOS: 使用open
                elif sys.platform == 'darwin':
                    subprocess.Popen(['open', expanded_path])
                    return True
                # Linux: 使用xdg-open
                else:
                    os.system(f'xdg-open "{expanded_path}"')
                    return True
            else:
                print(f"路径不存在: {expanded_path}")
                return False
        except Exception as e:
            print(f"打开文件夹失败: {e}")
            return False
    
    def _clear_readonly(self, path: Path):
        """递归清除目录树内所有文件/目录的只读属性（仅 Windows 需要）。

        copytree 会把源目录的只读属性一并复制到目标，而 Windows 上带只读
        属性的目录无法被 rmtree 删除或 rename 替换，会抛 WinError 5。
        """
        if sys.platform != 'win32':
            return
        # 根目录本身也要处理（os.walk 不会遍历到根自身）
        try:
            os.chmod(str(path), stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        for root, dirs, files in os.walk(path):
            for name in dirs + files:
                p = os.path.join(root, name)
                # 跳过符号链接：chmod 会作用于链接本身或目标，且链接无需修改
                if os.path.islink(p):
                    continue
                try:
                    os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
                except OSError:
                    pass

    def _agent_deploy_dir(self, agent_path: Path, target_type: str = "agent") -> Path:
        """返回 Agent/项目的实际部署目录。

        Agent（内置/自定义）: 若配置路径本身已是 skills 文件夹，则直接使用；
        否则在配置路径下自动使用/创建 `skills` 子目录。

        项目: 若配置路径本身已是 skills 文件夹，则直接使用；否则在配置路径下
        自动使用/创建 `.openwork/skills` 子目录（OpenWork 项目级 skills 目录）。
        """
        if agent_path.name.lower() == "skills":
            return agent_path
        if target_type == "project":
            return agent_path / ".openwork" / "skills"
        return agent_path / "skills"

    @staticmethod
    def _lexists(path: Path) -> bool:
        """判断路径名是否已被占用（区别于 Path.exists()）。

        `Path.exists()` 对**悬空符号链接**返回 False，但目录项其实已存在；
        部署替换时若按 exists() 判断就会漏删，随后 rename 撞名失败。
        """
        return os.path.lexists(str(path))

    def _force_rmtree(self, path: Path):
        """强制删除：符号链接与联结（junction）仅删链接本身；真实目录先清除只读属性，再带重试删除，应对瞬时文件锁。"""
        # 符号链接（含悬空链接）/ 联结（junction）：unlink 只移除链接本身，不影响链接指向的目标。
        # Windows 上 os.path.islink() 不识别 junction（须用 os.path.isjunction()，旧解释器可能缺失，
        # 故用 hasattr 兜底）；漏判会把 junction 当真实目录交给 rmtree，抛 "Cannot call rmtree on a symbolic link"。
        if os.path.islink(str(path)) or (hasattr(os.path, "isjunction") and os.path.isjunction(str(path))):
            last_exc = None
            for _ in range(3):
                try:
                    path.unlink()
                    return
                except OSError as e:
                    last_exc = e
                    time.sleep(0.3)
            raise last_exc
        # 普通文件/其他非目录项：rmtree 会抛 NotADirectoryError，直接 unlink
        if not path.is_dir():
            last_exc = None
            for _ in range(3):
                try:
                    path.unlink()
                    return
                except OSError as e:
                    last_exc = e
                    time.sleep(0.3)
            raise last_exc
        last_exc = None
        for _ in range(3):
            try:
                shutil.rmtree(path)
                return
            except OSError as e:
                last_exc = e
                if sys.platform == 'win32':
                    self._clear_readonly(path)
                time.sleep(0.3)
        raise last_exc

    def _clear_dir_contents(self, path: Path):
        """清空目录内的全部内容（文件/子目录/符号链接），保留目录本身。"""
        # 先收集再删除：Windows 上遍历中删除目录项可能报错
        items = list(path.iterdir())
        for item in items:
            self._force_rmtree(item)

    @staticmethod
    def _path_within(child: Path, parent: Path) -> bool:
        """child 是否位于 parent 之内（含相等；Windows 下大小写不敏感）"""
        try:
            child.relative_to(parent)
            return True
        except ValueError:
            return False

    def _resolve_target(self, name: str) -> Optional[Dict[str, Any]]:
        """按名称解析部署目标：内置智能体（含覆盖名）→ 自定义智能体 → 项目目录"""
        raw = self._builtin_raw_name(name)
        if raw is not None:
            for agent in AGENTS:
                if agent["name"] == raw:
                    ov = self.builtin_overrides.get(raw, {})
                    return {
                        "name": name,
                        "icon": agent["icon"],
                        "path": ov.get("path") or agent["path"],
                        "type": agent.get("type", "builtin")
                    }
        for agent in self.custom_agents:
            if agent["name"] == name:
                return agent
        for proj in self.projects:
            if proj["name"] == name:
                return proj
        return None

    def _builtin_raw_name(self, display_name: str) -> Optional[str]:
        """显示名 → 内置原始名（兼容被改名/恢复传名的内置智能体）"""
        if not display_name:
            return None
        for agent in AGENTS:
            if agent["name"] == display_name:
                return agent["name"]
        for raw, ov in self.builtin_overrides.items():
            if ov.get("name") == display_name:
                return raw
        return None

    def _hidden_builtin_display_names(self) -> List[str]:
        """已隐藏内置智能体的显示名列表"""
        out = []
        for raw in sorted(self.hidden_builtin):
            out.append(self.builtin_overrides.get(raw, {}).get("name") or raw)
        return out

    def _deploy_symlink(self, source: Path, target: Path) -> None:
        """在 target 处创建指向 source 的目录符号链接（Symbolic Link）。

        若 target 已存在（旧的真实副本或旧链接），先移除再创建。
        注意：Windows 上创建符号链接需要管理员权限或已开启开发者模式。
        """
        if self._lexists(target):
            # _force_rmtree 已区分符号链接（含悬空链接）/ 普通文件 / 真实目录
            self._force_rmtree(target)

        try:
            os.symlink(str(source), str(target), target_is_directory=True)
        except OSError as e:
            if getattr(e, "winerror", None) == 1314:
                raise OSError(
                    "创建符号链接失败：需要管理员权限，或开启 Windows 开发者模式。\n"
                    "开启方法：设置 → 隐私和安全性 → 开发者选项 → 打开「开发人员模式」，"
                    "然后重启本工具再部署。"
                ) from e
            raise

    def _deploy_copy(self, source: Path, target: Path) -> None:
        """复制部署：先复制到临时目录，成功后原子替换目标（原「复制 skill」逻辑）。

        失败时清理临时目录，保留原目标。
        注意：判断旧目标是否存在必须用 `_lexists`——悬空符号链接的 exists() 为 False，
        若漏删则后续 rename 会因名称被占用而失败（曾导致「部署硬链接」报错）。
        """
        tmp = target.parent / (target.name + ".tmp")
        try:
            if self._lexists(tmp):
                self._force_rmtree(tmp)
            shutil.copytree(str(source), str(tmp))
            # 清除只读属性，否则 Windows 上只读目录无法被 rename 替换
            self._clear_readonly(tmp)
            if self._lexists(target):
                self._force_rmtree(target)
            try:
                tmp.rename(target)
            except OSError:
                # 兜底：名称仍被占用（悬空链接/瞬时锁）时再清一次后重试
                if self._lexists(target):
                    self._force_rmtree(target)
                    tmp.rename(target)
                else:
                    raise
        except Exception:
            if self._lexists(tmp):
                try:
                    self._force_rmtree(tmp)
                except Exception:
                    pass
            raise

    def deploy_skills(self, skill_names: List[str], target_names: List[str], method: str = "symlink") -> Dict[str, Any]:
        """部署skills到指定目标（智能体/项目）。

        method:
          - "symlink": 创建符号链接指向源目录（Windows 需管理员权限或开发者模式）
          - "copy":    复制源目录到目标（原「复制 skill」方式）
        """
        method = (method or "symlink").lower()
        if method not in ("symlink", "copy"):
            method = "symlink"
        method_label = "复制" if method == "copy" else "符号链接"

        results = []
        success_count = 0
        fail_count = 0
        processed_targets = 0  # 实际参与部署的目标数（跳过的目标不计入总数）

        # 去重并保序：同一目标名只部署一次，避免重复复制/重复建链
        for target_name in dict.fromkeys(target_names):
            target_agent = self._resolve_target(target_name)
            if not target_agent:
                results.append(f"✗ 未找到目标: {target_name}")
                fail_count += 1
                continue

            # 使用expanduser确保路径正确展开
            agent_path = Path(os.path.expanduser(target_agent["path"]))

            # 检查是否部署到源目录
            if agent_path.resolve() == self.claude_skills_path.resolve():
                results.append(f"⚠ {target_name} 是源目录，跳过")
                continue

            # 部署目录：先校验路径合法性（避免 WinError123），再按配置自动创建缺失的文件夹
            deploy_path = self._agent_deploy_dir(agent_path, target_agent.get("type", "agent"))
            reason = self._path_invalid_reason(deploy_path)
            if reason:
                results.append(f"✗ {target_name} 目标目录无效: {reason}")
                fail_count += 1
                continue
            try:
                # minimax 等目标目录不存在时，按设置自动创建整条目录，再把 skill 放进去
                deploy_path.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                results.append(f"✗ {target_name} 目标目录创建失败: {self._friendly_path_error(e, deploy_path)}")
                fail_count += 1
                continue

            processed_targets += 1

            for skill_name in skill_names:
                # 去除[系统]前缀
                clean_name = skill_name.replace("[系统] ", "")

                # 名称合法性校验，防止路径越界
                if clean_name in (".", "..") or "/" in clean_name or "\\" in clean_name:
                    results.append(f"✗ 非法Skill名称: {skill_name}")
                    fail_count += 1
                    continue

                # 源路径 - 使用expanduser确保路径正确展开
                source = self.claude_skills_path / clean_name
                if not source.exists():
                    source = self.claude_skills_path / ".system" / clean_name

                if not source.exists():
                    results.append(f"✗ 未找到Skill: {skill_name}")
                    fail_count += 1
                    continue

                # 目标路径
                target = deploy_path / clean_name

                try:
                    if method == "copy":
                        self._deploy_copy(source, target)
                        results.append(f"✓ {skill_name} → {target_name}（复制）")
                    else:
                        self._deploy_symlink(source, target)
                        results.append(f"✓ {skill_name} → {target_name}（符号链接）")
                    success_count += 1
                except Exception as e:
                    results.append(f"✗ {skill_name} → {target_name}: {str(e)}")
                    fail_count += 1

        total = len(skill_names) * processed_targets
        if fail_count == 0:
            if total == 0:
                message = "⚠ 没有可部署的目标（已跳过）"
            else:
                message = f"✓ 部署完成：{success_count}/{total} 全部成功（{method_label}）"
        else:
            message = f"✗ 部署完成：{success_count}/{total} 成功，{fail_count} 失败（详见日志）"

        return {
            "success": fail_count == 0,
            "message": message,
            "details": results
        }

    def delete_skills_from_agents(self, skill_names: List[str], target_names: List[str]) -> Dict[str, Any]:
        """从指定目标（智能体/项目）删除已部署的skills；符号链接仅删除链接本身，不影响源目录"""
        results = []
        success_count = 0
        fail_count = 0
        total = len(skill_names) * len(target_names)

        for target_name in target_names:
            target_agent = self._resolve_target(target_name)
            if not target_agent:
                results.append(f"✗ 未找到目标: {target_name}")
                fail_count += 1
                continue

            # 使用expanduser确保路径正确展开
            agent_path = Path(os.path.expanduser(target_agent["path"]))

            # 不删除源目录
            if agent_path.resolve() == self.claude_skills_path.resolve():
                results.append(f"⚠ {target_name} 是源目录，跳过")
                continue

            deploy_path = self._agent_deploy_dir(agent_path, target_agent.get("type", "agent"))
            agent_resolved = os.path.abspath(str(deploy_path))

            for skill_name in skill_names:
                # 去除[系统]前缀
                clean_name = skill_name.replace("[系统] ", "")

                # 目标路径
                target = deploy_path / clean_name

                # 安全校验：只删除 agent 目录下、且真实存在的子项（含悬空链接），禁止越界
                if not self._lexists(target):
                    results.append(f"• {skill_name} 在 {target_name} 中不存在，跳过")
                    continue

                target_resolved = os.path.abspath(str(target))
                if target_resolved == agent_resolved or not str(target_resolved).startswith(str(agent_resolved) + os.sep):
                    results.append(f"✗ 保护: {skill_name} 路径异常，跳过")
                    fail_count += 1
                    continue

                try:
                    if target.is_symlink():
                        # 符号链接：仅删除链接本身，不影响源目录
                        target.unlink()
                    elif target.is_dir():
                        self._force_rmtree(target)
                    else:
                        target.unlink()
                    results.append(f"✓ 已从 {target_name} 删除 {skill_name}")
                    success_count += 1
                except Exception as e:
                    results.append(f"✗ 删除 {skill_name} 失败: {str(e)}")
                    fail_count += 1

        if fail_count == 0:
            message = f"✓ 清理完成：{success_count}/{total} 全部成功"
        else:
            message = f"✗ 清理完成：{success_count}/{total} 成功，{fail_count} 失败（详见日志）"

        return {
            "success": fail_count == 0,
            "message": message,
            "details": results
        }

    def clear_all_from_targets(self, target_names: List[str]) -> Dict[str, Any]:
        """「全部清除」：清空指定目标（智能体/项目）skills 部署目录下的全部内容。

        按当前页签传入全部目标名，不受左侧 skill 勾选影响；对每个目标只清空其
        实际部署目录（deploy_path）下的所有文件/子目录/符号链接，保留目录本身。
        源目录（母体）绝不清空——目标本身是源目录、或部署目录是源目录或其祖先时跳过。
        """
        results = []
        success_count = 0
        fail_count = 0
        total = len(target_names)

        source_resolved = self.claude_skills_path.resolve()

        for target_name in target_names:
            target_agent = self._resolve_target(target_name)
            if not target_agent:
                results.append(f"✗ 未找到目标: {target_name}")
                fail_count += 1
                continue

            agent_path = Path(os.path.expanduser(target_agent["path"])).resolve()
            deploy_path = self._agent_deploy_dir(agent_path, target_agent.get("type", "agent")).resolve()

            # 源目录保护：目标本身是源目录，或部署目录是源目录/源目录的祖先，绝不清空
            if agent_path == source_resolved or deploy_path == source_resolved \
                    or self._path_within(source_resolved, deploy_path):
                results.append(f"⚠ {target_name} 是源目录或其包含源目录，跳过")
                continue

            if not deploy_path.exists():
                results.append(f"• {target_name} 的 skills 目录不存在，跳过")
                continue

            try:
                self._clear_dir_contents(deploy_path)
                results.append(f"✓ 已清空 {target_name} 的 skills 目录")
                success_count += 1
            except Exception as e:
                results.append(f"✗ 清空 {target_name} 失败: {str(e)}")
                fail_count += 1

        if fail_count == 0:
            message = f"✓ 全部清除完成：{success_count}/{total} 个目标已清空"
        else:
            message = f"✗ 全部清除完成：{success_count}/{total} 成功，{fail_count} 失败（详见日志）"

        return {
            "success": fail_count == 0,
            "message": message,
            "details": results
        }

    def copy_to_clipboard(self, text: str) -> Dict[str, Any]:
        """复制文本到系统剪贴板（Windows 走 ctypes，需显式声明句柄宽度，否则 64 位句柄被截断导致空指针写入）"""
        try:
            if sys.platform == 'win32':
                import ctypes
                from ctypes import wintypes

                CF_UNICODETEXT = 13
                GMEM_MOVEABLE = 0x0002
                GMEM_ZEROINIT = 0x0040

                kernel32 = ctypes.windll.kernel32
                user32 = ctypes.windll.user32

                # 关键：句柄是指针宽度。不声明 restype 时 ctypes 默认按 32 位 c_int
                # 截断 64 位句柄，GlobalLock 会拿到坏句柄返回 NULL，memmove 写 0 地址崩溃。
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalLock.restype = wintypes.LPVOID
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalFree.restype = wintypes.HGLOBAL
                kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
                user32.OpenClipboard.argtypes = [wintypes.HWND]
                user32.OpenClipboard.restype = wintypes.BOOL
                user32.EmptyClipboard.restype = wintypes.BOOL
                user32.SetClipboardData.restype = wintypes.HANDLE
                user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
                user32.CloseClipboard.restype = wintypes.BOOL

                # 分配可移动内存并写入 Unicode 文本（含结尾 \0）
                size = (len(text) + 1) * ctypes.sizeof(ctypes.c_wchar)
                h_global = kernel32.GlobalAlloc(GMEM_MOVEABLE | GMEM_ZEROINIT, size)
                if not h_global:
                    return {"success": False, "message": "分配剪贴板内存失败（GlobalAlloc 返回空）"}

                p_lock = kernel32.GlobalLock(h_global)
                if not p_lock:
                    kernel32.GlobalFree(h_global)
                    return {"success": False, "message": "锁定剪贴板内存失败（GlobalLock 返回空）"}

                try:
                    ctypes.memmove(
                        ctypes.c_void_p(p_lock),
                        ctypes.c_wchar_p(text),
                        size
                    )
                finally:
                    kernel32.GlobalUnlock(h_global)

                if not user32.OpenClipboard(None):
                    kernel32.GlobalFree(h_global)
                    return {"success": False, "message": "打开剪贴板失败"}

                try:
                    user32.EmptyClipboard()
                    if not user32.SetClipboardData(CF_UNICODETEXT, h_global):
                        return {"success": False, "message": "写入剪贴板失败"}
                    # 成功后系统接管 h_global，不再释放
                    h_global = None
                finally:
                    user32.CloseClipboard()

                return {"success": True, "message": "已复制"}
            elif sys.platform == 'darwin':
                subprocess.run(['pbcopy'], input=text.encode('utf-8'), check=True)
                return {"success": True, "message": "已复制"}
            else:
                subprocess.run(
                    ['xclip', '-selection', 'clipboard'],
                    input=text.encode('utf-8'),
                    check=True
                )
                return {"success": True, "message": "已复制"}
        except Exception as e:
            return {"success": False, "message": f"复制失败: {str(e)}"}

    def _resolve_skill_path(self, skill_name: str) -> Path:
        """根据 skill 名称定位源目录内的文件夹路径（支持 [系统] 前缀）"""
        clean_name = skill_name.replace("[系统] ", "")
        source = self.claude_skills_path / clean_name
        if not source.exists():
            source = self.claude_skills_path / ".system" / clean_name
        return source

    def delete_skill(self, skill_name: str) -> Dict[str, Any]:
        """从源目录永久删除 skill 文件夹（真实删除，不可恢复）"""
        try:
            source = self._resolve_skill_path(skill_name)
            if not source.exists() or not source.is_dir():
                return {"success": False, "message": f"未找到 skill: {skill_name}"}

            # 安全校验：仅允许删除源目录内的子目录，禁止越界
            source_resolved = source.resolve()
            base_resolved = self.claude_skills_path.resolve()
            if source_resolved == base_resolved or not str(source_resolved).startswith(str(base_resolved) + os.sep):
                return {"success": False, "message": "保护: 路径异常，拒绝删除"}

            self._force_rmtree(source)

            # 清理可能的收藏记录
            clean_name = skill_name.replace("[系统] ", "")
            if clean_name in self.favorites:
                self.favorites.discard(clean_name)
                self._save_favorites()

            # 清理标签
            if clean_name in self.skill_tags:
                self.skill_tags.pop(clean_name, None)
                self._save_skill_tags()

            return {"success": True, "message": f"已删除 skill: {skill_name}"}
        except Exception as e:
            return {"success": False, "message": f"删除失败: {str(e)}"}

    def rename_skill(self, old_name: str, new_name: str) -> Dict[str, Any]:
        """重命名 skill 文件夹，并同步收藏记录"""
        try:
            new_name = (new_name or "").strip()
            if not new_name:
                return {"success": False, "message": "名称不能为空"}
            if new_name.startswith('.') or '/' in new_name or '\\' in new_name or new_name in ('.', '..'):
                return {"success": False, "message": "名称非法（不能含路径分隔符或以 . 开头）"}

            source = self._resolve_skill_path(old_name)
            if not source.exists() or not source.is_dir():
                return {"success": False, "message": f"未找到 skill: {old_name}"}

            # 安全校验：仅允许操作源目录内的子目录
            source_resolved = source.resolve()
            base_resolved = self.claude_skills_path.resolve()
            if source_resolved == base_resolved or not str(source_resolved).startswith(str(base_resolved) + os.sep):
                return {"success": False, "message": "保护: 路径异常，拒绝操作"}

            target = source.parent / new_name
            if target.exists():
                return {"success": False, "message": f"已存在同名 skill: {new_name}"}

            os.rename(source, target)

            # 同步收藏（收藏以去前缀的干净名为 key）
            clean_old = old_name.replace("[系统] ", "")
            if clean_old in self.favorites:
                self.favorites.discard(clean_old)
                self.favorites.add(new_name)
                self._save_favorites()

            # 同步标签
            if clean_old in self.skill_tags:
                self.skill_tags[new_name] = self.skill_tags.pop(clean_old)
                self._save_skill_tags()

            return {"success": True, "message": f"已重命名: {clean_old} → {new_name}"}
        except Exception as e:
            return {"success": False, "message": f"重命名失败: {str(e)}"}

    def move_skill(self, skill_name: str, target_name: str) -> Dict[str, Any]:
        """将 skill 从源目录移动到指定目标（智能体/项目）的 skills 目录"""
        try:
            target_agent = self._resolve_target(target_name)
            if not target_agent:
                return {"success": False, "message": f"未找到目标: {target_name}"}

            source = self._resolve_skill_path(skill_name)
            if not source.exists() or not source.is_dir():
                return {"success": False, "message": f"未找到 skill: {skill_name}"}

            # 安全校验：仅允许移动源目录内的子目录，禁止越界
            source_resolved = source.resolve()
            base_resolved = self.claude_skills_path.resolve()
            if source_resolved == base_resolved or not str(source_resolved).startswith(str(base_resolved) + os.sep):
                return {"success": False, "message": "保护: 路径异常，拒绝操作"}

            # 目标部署目录
            agent_path = Path(os.path.expanduser(target_agent["path"]))
            if agent_path.resolve() == base_resolved:
                return {"success": False, "message": f"{target_name} 是源目录，不能移动到这里"}

            deploy_path = self._agent_deploy_dir(agent_path, target_agent.get("type", "agent"))
            reason = self._path_invalid_reason(deploy_path)
            if reason:
                return {"success": False, "message": f"目标目录无效: {reason}"}
            try:
                deploy_path.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                return {"success": False, "message": f"目标目录创建失败: {self._friendly_path_error(e, deploy_path)}"}

            target = deploy_path / source.name
            if target.is_symlink() or target.exists():
                return {"success": False, "message": f"目标已存在同名 skill: {source.name}，请先清理"}

            shutil.move(str(source), str(target))

            # 清理收藏记录
            clean_name = skill_name.replace("[系统] ", "")
            if clean_name in self.favorites:
                self.favorites.discard(clean_name)
                self._save_favorites()

            return {"success": True, "message": f"已移动: {skill_name} → {target_name}"}
        except Exception as e:
            return {"success": False, "message": f"移动失败: {str(e)}"}


    def move_entry(self, name: str, to_list: str) -> Dict[str, Any]:
        # 把目录条目在「智能体skill目录」「项目skill目录」两个列表之间移动（仅改归类，不动磁盘文件）
        # to_list: "agents" 或 "projects"
        # 内置智能体移入项目后记入 config.hidden_builtin_agents，避免重启后重新出现在智能体列表。
        try:
            if to_list not in ("agents", "projects"):
                return {"success": False, "message": "目标列表无效"}

            raw = self._builtin_raw_name(name)
            in_builtin = raw is not None
            in_custom = any(a["name"] == name for a in self.custom_agents)
            in_projects = any(p["name"] == name for p in self.projects)

            if to_list == "agents":
                if in_custom:
                    return {"success": False, "message": f"{name} 已在智能体skill目录"}
                if in_builtin and raw not in self.hidden_builtin:
                    return {"success": False, "message": f"{name} 已在智能体skill目录"}
                if not in_projects:
                    return {"success": False, "message": f"未找到目录条目: {name}"}
                proj = next(p for p in self.projects if p["name"] == name)
                self.projects = [p for p in self.projects if p["name"] != name]
                if in_builtin:
                    # 内置智能体移回：恢复显示
                    self.hidden_builtin.discard(raw)
                    self.config["hidden_builtin_agents"] = sorted(self.hidden_builtin)
                    self._save_config()
                else:
                    self.custom_agents.append({
                        "name": proj["name"], "icon": proj.get("icon", "📁"),
                        "path": proj["path"], "type": "custom"
                    })
                    self._save_custom_agents()
                self._save_projects()
                return {"success": True, "message": f"已移动: {name} → 智能体skill目录"}

            # to_list == "projects"
            if in_projects:
                return {"success": False, "message": f"{name} 已在项目skill目录"}
            if in_custom:
                agent = next(a for a in self.custom_agents if a["name"] == name)
                self.custom_agents = [a for a in self.custom_agents if a["name"] != name]
                self.projects.append({
                    "name": agent["name"], "icon": agent.get("icon", "📁"),
                    "path": agent["path"], "type": "project"
                })
                self._save_custom_agents()
                self._save_projects()
                return {"success": True, "message": f"已移动: {name} → 项目skill目录"}
            if in_builtin and raw not in self.hidden_builtin:
                agent = next(a for a in AGENTS if a["name"] == raw)
                ov = self.builtin_overrides.get(raw, {})
                display = ov.get("name") or agent["name"]
                self.projects.append({
                    "name": display, "icon": agent.get("icon", "🤖"),
                    "path": ov.get("path") or agent["path"], "type": "project"
                })
                self.hidden_builtin.add(raw)
                self.config["hidden_builtin_agents"] = sorted(self.hidden_builtin)
                self._save_projects()
                self._save_config()
                return {"success": True, "message": f"已移动: {name} → 项目skill目录"}
            return {"success": False, "message": f"未找到目录条目: {name}"}
        except Exception as e:
            return {"success": False, "message": f"移动失败: {str(e)}"}

    # ---------- 设置数据备份 / 导入恢复 ----------

    def _save_dialog(self, default_name: str, file_types) -> Optional[str]:
        """弹出系统保存文件对话框，返回选择的路径；取消返回 None。"""
        try:
            window = webview.windows[0]
            result = window.create_file_dialog(
                webview.SAVE_DIALOG,
                save_filename=default_name,
                file_types=file_types
            )
            if result and len(result) > 0:
                return result[0]
        except Exception as e:
            print(f"保存对话框失败: {e}")
        return None

    def _open_dialog(self, file_types) -> Optional[str]:
        """弹出系统打开文件对话框，返回选择的路径；取消返回 None。"""
        try:
            window = webview.windows[0]
            result = window.create_file_dialog(
                webview.OPEN_DIALOG,
                file_types=file_types,
                allow_multiple=False
            )
            if result and len(result) > 0:
                return result[0]
        except Exception as e:
            print(f"打开对话框失败: {e}")
        return None

    def backup_settings(self, save_path: str = "") -> Dict[str, Any]:
        """备份全部设置数据（配置/收藏/自定义 Agent/项目/备注/标签等）为 JSON 备份文件。

        save_path 为空时弹出系统保存对话框；备份文件为单个 .json，包含
        ~/.skill-deployer 下全部数据文件内容，可随时导入恢复。
        """
        try:
            path = save_path.strip() if save_path else ""
            if not path:
                default_name = "skill-deployer-backup-" + time.strftime("%Y%m%d-%H%M%S") + ".json"
                path = self._save_dialog(default_name, ('JSON 备份文件 (*.json)',))
                if not path:
                    return {"success": False, "cancelled": True, "message": "已取消备份"}
            if not path.lower().endswith(".json"):
                path += ".json"

            # 收集配置目录下全部数据文件（配置/收藏/自定义Agent/项目/备注/标签等）
            data_files = {}
            if CONFIG_DIR.exists():
                for f in sorted(CONFIG_DIR.glob("*.json")):
                    try:
                        with open(f, 'r', encoding='utf-8') as fp:
                            data_files[f.name] = json.load(fp)
                    except Exception as e:
                        print(f"读取备份数据失败 {f.name}: {e}")
            if not data_files:
                return {"success": False, "message": "配置目录为空，没有可备份的数据"}

            payload = {
                "app": "skill-deployer",
                "format": 1,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "data": data_files
            }
            with open(path, 'w', encoding='utf-8') as fp:
                json.dump(payload, fp, indent=2, ensure_ascii=False)
            return {
                "success": True,
                "message": f"备份完成：{path}（{len(data_files)} 个配置文件）",
                "path": path
            }
        except Exception as e:
            return {"success": False, "message": f"备份失败: {str(e)}"}

    def restore_settings(self, file_path: str = "") -> Dict[str, Any]:
        """从备份文件恢复全部设置数据（覆盖当前数据），恢复后内存状态同步刷新。

        file_path 为空时弹出系统打开对话框选择 .json 备份文件。
        """
        try:
            path = file_path.strip() if file_path else ""
            if not path:
                path = self._open_dialog(('JSON 备份文件 (*.json)',))
                if not path:
                    return {"success": False, "cancelled": True, "message": "已取消恢复"}

            with open(path, 'r', encoding='utf-8') as fp:
                payload = json.load(fp)
            if not isinstance(payload, dict) or not isinstance(payload.get("data"), dict):
                return {"success": False, "message": "备份文件格式无效，无法恢复"}

            data = payload["data"]
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            restored = []
            for name, content in data.items():
                # 安全校验：只允许写入配置目录下的普通 json 文件，拒绝路径穿越
                if (not isinstance(name, str) or not name.endswith(".json")
                        or "/" in name or "\\" in name or name in (".", "..") or name.startswith(".")):
                    continue
                try:
                    with open(CONFIG_DIR / name, 'w', encoding='utf-8') as fp:
                        json.dump(content, fp, indent=2, ensure_ascii=False)
                    restored.append(name)
                except Exception as e:
                    print(f"恢复文件失败 {name}: {e}")
            if not restored:
                return {"success": False, "message": "备份文件中没有可恢复的数据"}

            # 内存态与磁盘同步（含非法路径自动修复）
            self._load_state()
            return {
                "success": True,
                "message": f"已恢复 {len(restored)} 个配置文件：{'、'.join(restored)}",
                "restored": restored
            }
        except Exception as e:
            return {"success": False, "message": f"恢复失败: {str(e)}"}


def main():
    """主函数"""
    api = SkillDeployerAPI()
    
    # 获取屏幕尺寸，计算居中位置
    import ctypes
    user32 = ctypes.windll.user32
    screen_width = user32.GetSystemMetrics(0)
    screen_height = user32.GetSystemMetrics(1)
    
    window_width = 1540
    window_height = 950
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    
    # 获取 index.html 路径（支持 PyInstaller 打包）
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    html_path = os.path.join(base_path, "index.html")
    
    # 创建窗口
    window = webview.create_window(
        title="Skill Deployer - 一键部署插件到其他Agent",
        url=html_path,
        js_api=api,
        width=window_width,
        height=window_height,
        x=x,
        y=y,
        resizable=True
    )
    
    # 启动
    webview.start(debug=False)


if __name__ == "__main__":
    main()
