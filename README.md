# mcp-kitty

`mcp-kitty` 是一个基于 kitty 远程控制能力的 MCP 服务，用来让 agent 操作 kitty 里的长期交互式会话。

它不是 `adb`、`ssh` 或串口的专用 MCP。那些协议只是你在 kitty 窗口或分屏里运行的普通程序，`mcp-kitty` 只负责把这些窗口抽象成可控的 `session`。

## 目标

- 接管已有 kitty 窗口
- 新建 kitty 窗口或分屏并注册成会话
- 向指定会话发送文本或按键
- 抓取当前屏幕内容
- 列出、关闭、注销会话

## 依赖与运行方式

项目使用 `uv` 管理 Python 环境。

```bash
uv run mcp-kitty
```

运行前需要：

- 已安装并可用的 kitty
- kitty 允许远程控制

## 默认数据位置

默认状态目录：

`~/.local/state/mcp-kitty`

其中会保存：

- `sessions.json`
- `audit.log`

`sessions.json` 用于保存会话注册表，`audit.log` 用于记录会话操作审计。

## 工具列表

- `session_list`：列出当前已注册的会话
- `session_attach`：接管已有 kitty 窗口并注册成会话
- `session_spawn`：新建 kitty 窗口或分屏并注册成会话
- `session_send_text`：向会话发送文本
- `session_send_key`：向会话发送特殊按键
- `session_capture`：抓取当前屏幕内容
- `session_focus`：切换焦点到会话窗口
- `session_close`：注销或关闭会话窗口

## 使用示例

下面是一个通用会话的示例，不绑定具体协议：

1. 在 kitty 里打开一个窗口或分屏，启动你想交互的程序。
2. 用 `session_attach` 接管这个窗口。
3. 用 `session_send_text` 发送命令或输入。
4. 用 `session_capture` 查看当前屏幕内容。
5. 用 `session_close` 注销或关闭会话。

如果你要新开一个会话，也可以先用 `session_spawn` 创建窗口，再继续发送输入和抓取输出。

## 手工验证

建议按这个顺序做一次手工验证：

1. 启动 `mcp-kitty`
2. 用 `session_spawn` 新建一个会话
3. 用 `session_list` 确认会话已注册
4. 用 `session_send_text` 发送一条简单命令
5. 用 `session_capture` 确认屏幕内容有变化
6. 用 `session_focus` 切换到该窗口
7. 用 `session_close` 注销或终止窗口

如果你在多次启动服务时遇到状态串扰，检查默认状态目录是否被多个实例共享，必要时为不同实例使用独立状态目录。
