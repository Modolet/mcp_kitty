# Kitty MCP Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个基于 `uv` 的 kitty MCP 服务，支持长期终端会话的创建、接管、发送输入、抓取输出和关闭。

**Architecture:** 项目采用 Python 包结构，把 MCP 工具层、kitty 控制适配层、会话存储层和审计日志层拆开。运行期所有操作都以 `session_id` 为唯一入口，工具层只协调流程，不直接承担存储和 kitty 远程控制细节。

**Tech Stack:** Python 3.14+, uv, MCP Python SDK, pydantic, pytest

---

### Task 1: 建立项目骨架与依赖

**Files:**
- Modify: `pyproject.toml`
- Create: `src/mcp_kitty/__init__.py`
- Create: `src/mcp_kitty/main.py`
- Create: `tests/test_smoke.py`

**Step 1: 写失败的冒烟测试**

```python
from mcp_kitty.main import create_server


def test_create_server():
    server = create_server()
    assert server is not None
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_smoke.py -v`
Expected: FAIL with `ModuleNotFoundError` or `cannot import name 'create_server'`

**Step 3: 更新项目结构和依赖**

在 `pyproject.toml` 中完成这些最小变更：

- 配置 `build-system`
- 配置包目录为 `src`
- 添加运行依赖：`mcp`、`pydantic`
- 添加开发依赖：`pytest`
- 配置脚本入口：`mcp-kitty = "mcp_kitty.main:main"`

最小实现代码：

```python
from mcp.server.fastmcp import FastMCP


def create_server() -> FastMCP:
    return FastMCP("mcp-kitty")


def main() -> None:
    create_server().run()
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_smoke.py -v`
Expected: PASS

**Step 5: 运行基础检查**

Run: `uv run python -m compileall src`
Expected: success without syntax errors

**Step 6: Commit**

```bash
git add pyproject.toml src/mcp_kitty/__init__.py src/mcp_kitty/main.py tests/test_smoke.py
git commit -m "feat: 初始化kitty mcp项目骨架"
```

### Task 2: 定义领域模型与错误类型

**Files:**
- Create: `src/mcp_kitty/models.py`
- Create: `src/mcp_kitty/errors.py`
- Create: `tests/test_models.py`

**Step 1: 写失败的模型测试**

```python
from mcp_kitty.models import SessionRecord


def test_session_record_defaults():
    record = SessionRecord(
        session_id="sess-1",
        name="router-console",
        kitty_window_id=42,
        source="attach",
    )
    assert record.status == "attached"
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError`

**Step 3: 实现最小模型**

实现内容：

- `SessionStatus` 字面量或枚举：`attached`、`missing`、`closed`
- `SessionSource`：`attach`、`spawn`
- `SessionRecord`
- 面向工具返回的简化摘要模型
- 结构化异常类型：`SessionNotFoundError`、`WindowNotFoundError`、`WindowMatchAmbiguousError`、`KittyControlError`

最小实现示例：

```python
class SessionNotFoundError(Exception):
    code = "session_not_found"
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_models.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/models.py src/mcp_kitty/errors.py tests/test_models.py
git commit -m "feat: 添加会话模型与错误类型"
```

### Task 3: 实现会话存储层

**Files:**
- Create: `src/mcp_kitty/session_store.py`
- Create: `tests/test_session_store.py`

**Step 1: 写失败的存储测试**

```python
from pathlib import Path

from mcp_kitty.models import SessionRecord
from mcp_kitty.session_store import SessionStore


def test_save_and_load_sessions(tmp_path: Path):
    store = SessionStore(tmp_path / "sessions.json")
    record = SessionRecord(
        session_id="sess-1",
        name="device-shell",
        kitty_window_id=7,
        source="spawn",
    )
    store.upsert(record)
    loaded = store.get("sess-1")
    assert loaded.kitty_window_id == 7
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_session_store.py -v`
Expected: FAIL because `SessionStore` does not exist

**Step 3: 实现最小存储能力**

实现内容：

- 初始化时自动创建父目录
- JSON 读写
- `list_sessions`
- `get`
- `upsert`
- `mark_missing`
- `mark_closed`
- 数据损坏时返回清晰异常

最小接口示例：

```python
store.upsert(record)
store.get("sess-1")
store.list_sessions()
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_session_store.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/session_store.py tests/test_session_store.py
git commit -m "feat: 添加会话存储层"
```

### Task 4: 实现审计日志层

**Files:**
- Create: `src/mcp_kitty/audit_log.py`
- Create: `tests/test_audit_log.py`

**Step 1: 写失败的日志测试**

```python
from mcp_kitty.audit_log import AuditLogger


def test_append_audit_event(tmp_path):
    logger = AuditLogger(tmp_path / "audit.log")
    logger.write("session_attach", session_id="sess-1")
    content = (tmp_path / "audit.log").read_text()
    assert "session_attach" in content
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_audit_log.py -v`
Expected: FAIL because `AuditLogger` does not exist

**Step 3: 实现最小日志器**

实现内容：

- 逐行 JSON log 或 JSONL
- 自动补时间戳
- 允许记录动作类型与附加字段

最小实现示例：

```python
logger.write("session_send_text", session_id="sess-1", text_len=12)
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_audit_log.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/audit_log.py tests/test_audit_log.py
git commit -m "feat: 添加审计日志模块"
```

### Task 5: 实现 kitty 控制适配层接口

**Files:**
- Create: `src/mcp_kitty/kitty_client.py`
- Create: `tests/test_kitty_client.py`

**Step 1: 写失败的适配层测试**

```python
from mcp_kitty.kitty_client import KittyWindowMatch


def test_window_match_model():
    match = KittyWindowMatch(window_id=5, tab_id=1, title="router")
    assert match.window_id == 5
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_kitty_client.py -v`
Expected: FAIL because module does not exist

**Step 3: 实现最小适配层**

实现内容：

- 定义 `KittyWindowMatch` 数据模型
- 定义 `KittyClient` 抽象接口或可替换类
- 预留方法：
  - `list_windows`
  - `launch`
  - `send_text`
  - `send_key`
  - `capture`
  - `focus`
  - `close_window`
- 本任务先把命令构造与结果转换做出来，不急着把所有真实 subprocess 细节铺满

最小接口示例：

```python
class KittyClient:
    def list_windows(self) -> list[KittyWindowMatch]:
        ...
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_kitty_client.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/kitty_client.py tests/test_kitty_client.py
git commit -m "feat: 添加kitty控制适配层"
```

### Task 6: 实现会话服务层

**Files:**
- Create: `src/mcp_kitty/session_service.py`
- Create: `tests/test_session_service.py`

**Step 1: 写失败的服务测试**

```python
from mcp_kitty.models import SessionRecord
from mcp_kitty.session_service import SessionService


class FakeKittyClient:
    def list_windows(self):
        return []


def test_list_sessions_empty(tmp_path):
    service = SessionService(
        kitty_client=FakeKittyClient(),
        store_path=tmp_path / "sessions.json",
        audit_path=tmp_path / "audit.log",
    )
    assert service.list_sessions() == []
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_session_service.py -v`
Expected: FAIL because service does not exist

**Step 3: 实现最小服务层**

实现内容：

- 组装 `KittyClient`、`SessionStore`、`AuditLogger`
- 实现：
  - `list_sessions`
  - `attach_session`
  - `spawn_session`
  - `send_text`
  - `send_key`
  - `capture`
  - `focus`
  - `close_session`
- 对不存在窗口的情况更新 `missing`
- 对模糊匹配返回结构化错误

最小实现示例：

```python
session = service.attach_session(name="router", title="router")
captured = service.capture(session.session_id, lines=50)
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_session_service.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/session_service.py tests/test_session_service.py
git commit -m "feat: 添加会话服务层"
```

### Task 7: 暴露 MCP 工具

**Files:**
- Modify: `src/mcp_kitty/main.py`
- Create: `src/mcp_kitty/server.py`
- Create: `tests/test_server_tools.py`

**Step 1: 写失败的工具注册测试**

```python
from mcp_kitty.main import create_server


def test_server_registers_expected_tools():
    server = create_server()
    tool_names = {tool.name for tool in server._tools.values()}
    assert "session_list" in tool_names
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_server_tools.py -v`
Expected: FAIL because tools are not registered yet

**Step 3: 实现 MCP 工具层**

实现内容：

- 在 `server.py` 中注册这些工具：
  - `session_list`
  - `session_attach`
  - `session_spawn`
  - `session_send_text`
  - `session_send_key`
  - `session_capture`
  - `session_focus`
  - `session_close`
- 工具层只做参数接收、调用服务层、返回结构化结果
- `main.py` 中通过 `create_server()` 完成装配

最小实现示例：

```python
@mcp.tool()
def session_list() -> list[dict]:
    return service.list_sessions()
```

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_server_tools.py -v`
Expected: PASS

**Step 5: 运行全量测试**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add src/mcp_kitty/main.py src/mcp_kitty/server.py tests/test_server_tools.py
git commit -m "feat: 暴露kitty mcp工具"
```

### Task 8: 添加文档与手工验证说明

**Files:**
- Modify: `README.md`
- Create: `tests/test_readme_smoke.py`

**Step 1: 写失败的文档测试**

```python
from pathlib import Path


def test_readme_mentions_session_tools():
    content = Path("README.md").read_text(encoding="utf-8")
    assert "session_attach" in content
```

**Step 2: 运行测试确认失败**

Run: `uv run pytest tests/test_readme_smoke.py -v`
Expected: FAIL because README is empty or missing tool docs

**Step 3: 更新 README**

README 至少包含：

- 项目目标
- 依赖与运行方式
- 配置文件/数据文件位置
- 工具列表与用途
- 一个基于 kitty 会话的使用示例
- 手工验证步骤

**Step 4: 运行测试确认通过**

Run: `uv run pytest tests/test_readme_smoke.py -v`
Expected: PASS

**Step 5: 运行最终验证**

Run: `uv run pytest -v`
Expected: PASS

Run: `uv run python -m compileall src`
Expected: PASS

**Step 6: Commit**

```bash
git add README.md tests/test_readme_smoke.py
git commit -m "docs: 完善kitty mcp使用说明"
```

### Task 9: 真实 kitty 环境联调

**Files:**
- Modify: `README.md`

**Step 1: 准备联调环境**

确认本机已启用 kitty 远程控制，并准备一个可用于手工接管的终端窗口。

**Step 2: 启动 MCP 服务**

Run: `uv run mcp-kitty`
Expected: 服务正常启动，无导入或配置错误

**Step 3: 手工验证最小闭环**

依次验证：

- `session_spawn`
- `session_list`
- `session_send_text`
- `session_capture`
- `session_focus`
- `session_close`

**Step 4: 记录真实环境限制**

把联调中发现的约束补充到 `README.md`，例如：

- kitty 远程控制前置条件
- 抓取输出的边界
- 焦点切换限制

**Step 5: 运行回归验证**

Run: `uv run pytest -v`
Expected: PASS

**Step 6: Commit**

```bash
git add README.md
git commit -m "docs: 补充kitty联调说明"
```
