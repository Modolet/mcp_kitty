# Kitty MCP 设计文档

**日期：** 2026-04-02

## 目标

构建一个基于 `uv` 的 kitty MCP 服务，用来为 agent 提供“可控终端会话”能力。

这个项目的核心不是封装 `adb`、串口或 `ssh` 协议，而是把运行在 kitty 窗口或分屏中的交互式终端会话抽象成统一的 `session`，让 agent 能够稳定地发现、绑定、发送输入、读取输出和关闭这些会话。

## 范围

第一版范围如下：

- 支持长生命周期会话
- 支持接管已存在的 kitty 窗口
- 支持创建新的 kitty 窗口或分屏并注册成会话
- 支持对单个会话发送文本和特殊按键
- 支持抓取会话最近输出
- 支持查看已注册会话及其状态
- 支持注销会话或关闭对应窗口

第一版明确不做：

- 不内置 `adb`、`ssh`、串口等协议驱动
- 不自动识别窗口内运行的程序类型
- 不做文件传输
- 不做录制回放
- 不做命令完成检测
- 不自动接管所有 kitty 窗口

## 设计原则

- MCP 只负责 kitty 通用交互层，不耦合具体终端程序
- 所有运行期写操作必须基于明确的 `session_id`
- 模糊匹配只允许出现在 `attach` 阶段
- 找不到窗口时必须显式失败，不能自动回退到相似窗口
- 自动模式下通过结构化错误和审计日志降低误操作风险

## 核心模型

### Session

每个可被 agent 操作的终端会话都抽象为一个 `session`。

推荐字段：

- `session_id`：MCP 内部稳定 ID
- `name`：人类可读名称
- `kitty_window_id`：绑定的 kitty 窗口 ID
- `kitty_tab_id`：可选，辅助定位
- `source`：`attach` 或 `spawn`
- `cwd`：可选，启动目录
- `command`：可选，初始化命令
- `status`：`attached`、`missing`、`closed`
- `created_at`
- `updated_at`
- `last_seen_at`

### Session Store

第一版使用本地持久化注册表即可，建议使用 JSON 文件保存 `sessions` 信息。

设计要求：

- 使用 `session_id` 作为唯一运行期主键
- `session_id` 到 kitty 窗口 ID 的绑定必须稳定
- kitty 窗口丢失时，保留会话记录并将状态标记为 `missing`

### Audit Log

第一版增加轻量审计日志，记录关键动作：

- 创建或接管会话
- 发送文本
- 发送按键
- 抓取输出
- 注销或关闭会话

可以只记录动作元数据，不强制记录全部明文内容。

## MCP 工具设计

第一版最小可用工具集如下：

### `session_list`

返回所有已注册会话的摘要信息：

- `session_id`
- `name`
- kitty 窗口信息
- `status`
- 最近活动时间

### `session_attach`

把现有 kitty 窗口绑定成 MCP 会话。

输入支持：

- kitty 窗口 ID
- 标题匹配
- 标签匹配
- 自定义会话名称

约束：

- 匹配结果必须唯一
- 多个候选时直接报错并返回候选信息

### `session_spawn`

新建 kitty 窗口或分屏，并可选执行初始化命令，然后注册成会话。

约束：

- 初始化命令只作为普通 shell 命令执行
- MCP 不解析命令语义
- 新建成功后必须返回明确的 `session_id`

### `session_send_text`

向单个会话发送文本。

参数建议：

- `session_id`
- `text`
- `press_enter` 或等价布尔参数

### `session_send_key`

向单个会话发送特殊按键，例如：

- `Enter`
- `Tab`
- `Ctrl-C`
- 方向键

### `session_capture`

抓取目标会话最近输出。

第一版要明确范围语义，例如：

- 最近可见内容
- 最近 N 行

返回结果中应标明抓取范围，避免 agent 误判为完整历史。

### `session_focus`

切换焦点到目标会话窗口。

第一版优先提供 `focus`，暂不提供尺寸管理。

### `session_close`

关闭或注销会话。

需要区分两种行为：

- `detach`：只从 MCP 注销
- `terminate`：同时关闭 kitty 窗口

## 运行机制

### Attach 流程

1. 用户或 agent 提供窗口标识条件
2. MCP 查询 kitty 窗口列表
3. 若唯一匹配，则创建 `session`
4. 记录注册表与审计日志
5. 返回 `session_id`

### Spawn 流程

1. MCP 创建 kitty 窗口或分屏
2. 可选执行初始化命令
3. 获取新窗口 ID
4. 创建 `session`
5. 记录注册表与审计日志
6. 返回 `session_id`

### 运行期操作流程

1. 工具调用传入 `session_id`
2. MCP 从注册表解析绑定的 kitty 窗口
3. 验证窗口是否仍存在
4. 对目标窗口执行发送、抓取或聚焦操作
5. 更新 `last_seen_at` 和审计日志

## 错误处理

第一版要求显式失败，不做隐式兜底。

关键规则：

- `session_id` 不存在时直接返回结构化错误
- kitty 窗口不存在时标记为 `missing` 并返回错误
- `attach` 模糊匹配出现多个候选时返回候选列表
- 所有写操作只允许单一目标会话
- `capture` 必须返回实际抓取范围

推荐错误类别：

- `session_not_found`
- `window_not_found`
- `window_match_ambiguous`
- `kitty_control_error`
- `invalid_request`

## 安全边界

默认模式是全自动，因此安全边界通过约束接口行为实现：

- 只控制显式注册的会话
- 不支持按标题批量发送输入
- 不自动猜测会话程序类型
- 不自动判断命令是否执行完成
- 不对未注册窗口执行写操作

项目定位是“精确终端遥控器”，不是“智能终端代理”。

## 实现建议

技术方向建议如下：

- 使用 `uv` 管理 Python 项目
- 使用 Python 实现 MCP 服务
- 通过 kitty 的远程控制能力与窗口交互
- 把 kitty 交互封装为独立适配层
- 把会话存储与审计日志做成独立模块，避免与 MCP 工具逻辑耦合

推荐模块划分：

- `main`：启动 MCP 服务
- `server`：工具注册与请求处理
- `kitty_client`：封装 kitty 控制接口
- `session_store`：管理注册表持久化
- `audit_log`：记录操作日志
- `models`：定义会话与返回结构

## 测试策略

第一版测试重点放在不依赖真实终端协议的核心逻辑：

- 会话注册与持久化
- `attach` 匹配唯一性规则
- 会话状态流转
- 错误处理分支
- 审计日志写入

测试分层建议：

- 单元测试：`session_store`、`models`、参数校验、错误映射
- 伪集成测试：mock `kitty_client`，验证工具层流程
- 手工验证：在真实 kitty 环境下验证 `spawn`、`attach`、`send_text`、`capture`

## 后续演进

在核心通用会话层稳定后，可以追加这些能力：

- 会话模板
- 更细粒度的窗口筛选条件
- 会话标签与分组
- 更丰富的抓取策略
- 针对特定工具的高层封装

这些都应建立在当前通用模型之上，而不是提前耦合进第一版核心接口。
