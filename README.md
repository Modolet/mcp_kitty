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

如果要显式指定 kitty 的 remote-control socket，可以设置：

```bash
MCP_KITTY_TO=unix:/tmp/my-kitty.sock uv run mcp-kitty
```

运行前需要：

- 已安装并可用的 kitty
- kitty 允许远程控制

在当前这种非交互执行环境里，`kitty @` 需要可用的 TTY 和已建立的 kitty 远控上下文。否则即使 kitty 已安装，直接调用远控命令也会失败。
在当前这种非交互执行环境里，真实远控还同时受可用 TTY 和显式 socket 配置能力限制。仅仅“已经在 kitty 远控上下文里”并不足以保证 `kitty @` 可用；如果没有可用 TTY，或者不能指定 `--to` / socket，直接调用远控命令仍然会失败。

## 默认数据位置

默认状态目录：

`~/.local/state/mcp-kitty`

如果要覆盖默认状态目录，可以设置：

```bash
MCP_KITTY_STATE_DIR=/path/to/runtime uv run mcp-kitty
```

其中会保存：

- `sessions.json`
- `audit.log`

`sessions.json` 用于保存会话注册表，`audit.log` 用于记录会话操作审计。

## 工具列表

- `session_list`：列出当前已注册的会话
- `session_attach`：接管已有 kitty 窗口并注册成会话
- `session_spawn`：新建 kitty 窗口或分屏并注册成会话
- `session_send_text`：向会话发送文本，不会自动回车
- `session_send_key`：向会话发送特殊按键
- `session_capture`：抓取当前屏幕内容
- `session_focus`：切换焦点到会话窗口
- `session_close`：注销或关闭会话窗口

## 使用示例

下面是一个通用会话的示例，不绑定具体协议：

1. 在 kitty 里打开一个窗口或分屏，启动你想交互的程序。
2. 用 `session_attach` 接管这个窗口。
3. 用 `session_send_text` 发送命令或输入。
4. 如果要执行命令，再用 `session_send_key` 发送 `Enter`。
5. 用 `session_capture` 查看当前屏幕内容。
6. 用 `session_close` 注销或关闭会话。

如果你要新开一个会话，也可以先用 `session_spawn` 创建窗口，再继续发送输入和抓取输出。

## 手工验证

建议按这个顺序做一次手工验证：

1. 启动 `mcp-kitty`
2. 用 `session_spawn` 新建一个会话
3. 用 `session_list` 确认会话已注册
4. 用 `session_send_text` 输入一条简单命令
5. 如果要执行这条命令，再用 `session_send_key` 发送 `Enter`
6. 用 `session_capture` 确认屏幕内容有变化
7. 用 `session_focus` 切换到该窗口
8. 用 `session_close` 注销或终止窗口

如果你需要不同实例隔离状态，可以通过 `MCP_KITTY_STATE_DIR` 指定不同目录。

## 联调结论

这次在当前环境里做过的验证有：

- `kitty` 已安装，版本为 `0.46.1`
- `uv run mcp-kitty --help` 可以正常退出，说明 CLI 能导入并退出
- `uv run python -c "import asyncio; from mcp_kitty.main import create_server; print(asyncio.run(create_server().list_tools()))"` 可以列出 8 个工具，说明工具定义可枚举
- 通过显式 `MCP_KITTY_TO` 指向一个带 `--listen-on` 的临时 kitty 实例，已经实际跑通 `session_spawn -> session_capture -> session_close`，并成功抓回 `fastfetch` 输出

这次联调也确认了当前环境的限制：

- 直接执行 `kitty @ ls` 在非交互执行环境下会报 `open /dev/tty: no such device or address`
- 用带 TTY 的方式执行 `kitty @ ls` 仍然会报 `i/o timeout`
- 当前正在使用的这只 kitty 没有配置 `allow_remote_control` 和 `listen_on`，因此现有分屏不能直接从外部接管
- 当前版本已经支持显式 socket / `--to` 配置能力，但如果目标 kitty 实例本身没有开启 `listen_on`，仍然无法从外部控制它

因此，当前版本已经可以在“目标 kitty 实例已启用 `listen_on`，并通过 `MCP_KITTY_TO` 指向该地址”的前提下完成真实远控闭环。对你当前这只没有开启 `listen_on` 的 kitty，仍然不能直接接管现有分屏；要么给它加上 `allow_remote_control` / `listen_on` 并重启，要么继续用显式 socket 指向单独启动的 kitty 实例。
