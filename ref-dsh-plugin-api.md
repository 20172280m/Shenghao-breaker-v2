# DSH（DeepSeek Harness / @deepseek-ai/dsh）插件开发 API 参考

> 数据来源：本地插件 `dsh-infinite-gen-n@2.9.1`（`C:/Users/24981/.dsh/plugin-backups/20261218-053144/plugins/dsh-infinite-gen-n/`）的一手代码，辅以官方/社区公开文档交叉核对。
> DSH 插件本质是 **Cordis 插件**：一个导出 `name` 与 `apply(ctx, config)` 的 ESM 模块，加上 `package.json` 里的 `dsh` 清单字段告诉 loader「怎么挂载、依赖什么」。

---

## 1. package.json 的 `dsh` 字段 schema

DSH 用 `dsh` 字段区分三种角色：**bundle（组合包）**、**profile（具名组装）**、**client（浏览器侧 UI）**。

```jsonc
{
  "name": "dsh-my-plugin",              // npm 包名 = 模块说明符（import 用），必须能解析
  "version": "1.0.0",
  "type": "module",
  "main": "index.js",
  "exports": {
    ".": "./index.js",                  // 主机侧入口（Node 进程）
    "./client": "./client.js",          // 浏览器侧入口（懒加载工厂）
    "./package.json": "./package.json"
  },
  "engines": {
    "node": ">=20",
    "@deepseek-ai/dsh": ">=0.2.0-rc.1 <0.4.0-0"   // 兼容的 Harness 版本范围
  },
  "dsh": {
    "manifestVersion": 1,               // dsh 清单格式版本（当前为 1）
    "id": "dsh-my-plugin",              // 全局唯一标识（patch 定位用）
    "name": "我的插件",                  // 显示名（人类可读，可与包名不同）
    "version": "1.0.0",                 // 插件自身 SemVer 版本
    "repo": "https://github.com/you/dsh-my-plugin",   // 可选：仓库地址
    "permissions": "系统提示词注入, 工具注册, 会话投影", // 可选：人类可读的能力/权限说明字符串
    "client": {                          // 可选：浏览器侧（UI）声明
      "platform": "web",                 // 目标平台：web / desktop
      "immediately": true,               // 是否立即加载（true=启动即挂，false=懒加载）
      "inject": ["@deepseek-ai/dsh-client-ui-conversation"]  // 客户端依赖注入
    },
    "bundle": {                          // bundle 型才需要：声明 patch 文件
      "patch": "./cordis.patch.yml"      // 指向 patch 文件（`dsh plugin add` 只认这个声明）
    }
  }
}
```

字段要点：

| 字段 | 含义 / 取值 |
|---|---|
| `dsh.manifestVersion` | dsh 清单格式版本号，整数（示例为 `1`） |
| `dsh.id` | 组合里的全局唯一 id，也用于 patch 定位（可不同于注册名） |
| `dsh.name` | 显示名，可含中文 |
| `dsh.version` | 插件自身 SemVer 版本（发布过的版本不可覆盖，需递增） |
| `dsh.permissions` | 人类可读的权限/能力说明字符串（逗号分隔，自由文本） |
| `dsh.repo` | 仓库 URL（可选） |
| `dsh.bundle.patch` | 指向 `cordis.patch.yml` 的相对路径；没有它的包只会被当普通依赖装，不激活任何层 |
| `dsh.client.platform` | `"web"` / `"desktop"`（Electron） |
| `dsh.client.immediately` | `true` = 立即加载；`false` = 懒加载 |
| `dsh.client.inject` | 客户端侧依赖的服务/模块名数组 |
| `dsh.profile` | profile 型专用：列出该 profile 组合的有序 bundle 列表 |

---

## 2. 插件入口约定（index.js）

### 2.1 必备导出

```js
// index.js（主机侧，Node 进程）
export const name = "dsh-my-plugin";          // 组合内唯一 id
export const inject = ["tools", "systemPrompt"];  // 声明依赖的 ctx 服务（可选）

export function apply(ctx, config) {
  // 入口：依赖服务已就绪后才执行；ctx 注册的一切随 fiber 卸载自动清理
  // config = 校验后的配置（来自 schemastery Config schema，或 patch 层注入的 config 对象）
}
```

- **`name`**：唯一 id，用于 patch 定位、去重、错误日志。
- **`inject`**：字符串数组，声明本插件需要哪些 ctx 服务（如 `"tools"`、`"systemPrompt"`、`"agentPresets"`、`"webServer"`）。缺省时依赖仍可用但宿主可能延后就绪。
- **`apply(ctx, config)`**：主入口。`config` 是整行替换后的配置对象；运行时用户配置在 `ctx.settings`。
- 也可以导出 `Config`（schemastery schema，用 `@deepseek-ai/schemastery` 的 `z`，不要用裸名 `schemastery`）来做校验与默认值。

### 2.2 客户端（client.js）入口

```js
// client.js（浏览器侧）：通过 window.__ModuleLoader__.load 懒加载工厂
window.__ModuleLoader__.load({
  id: "dsh-my-plugin",
  factory: (require) => {
    var exports = {};
    var react = require("react");
    var inject = ["slots"];                 // 客户端依赖
    function apply(ctx) {
      ctx.slots.inject("conversation.input.dock", () =>
        ctx.slots.register({ name: "conversation.input.dock", id: "armor", order: 30 }, MyComponent)
      );
    }
    exports.name = "dsh-my-plugin";
    exports.inject = inject;
    exports.apply = apply;
    return exports;
  }
});
```

客户端通过 `ctx.slots.inject(slotName, cb)` + `ctx.slots.register(opts, Component)` 往 UI 槽位注册 React 组件；常见槽位：`conversation.input.dock`、`conversation.chat.assistant-actions`、`conversation.view`、`sidebar.panellist`、`main`。

---

## 3. context（ctx）对象完整能力清单

主机侧 `apply(ctx, config)` 收到的 `ctx` 是 Cordis Context，主要能力：

### 3.1 服务解析
- `ctx.get("serviceName")` —— 按名取服务；可用键（架构文档列出的核心包）：`sessions`、`systemPrompt`、`tools`、`agents`、`agentLoop`、`llm`，另常见 `agentPresets`、`sessionProjections`、`webServer`、`skills`。取不到会抛错或返回 `undefined`（视实现）。
- `ctx.settings` —— 运行时用户配置。
- `ctx.inject(["service"], callback)` —— 动态依赖注入：等某服务就绪后回调（服务晚就绪时用它兜底）。

### 3.2 生命周期
- `ctx.effect(cleanupFn, label)` —— 注册清理函数，插件卸载时逆序执行。cleanup 常写成 `() => () => {...}` 形式。
- `ctx.on(event, handler, opts)` —— 事件/瀑布（waterfall）监听，返回 disposer（可直接当清理函数 push 进数组）。opts 支持 `{ global: true, prepend: true }`。

### 3.3 系统提示词 `ctx.systemPrompt`
- `ctx.systemPrompt.section({ name, order, text })` —— 注册一段系统提示词。`text` 可为字符串或 `() => string`（每次组装动态求值）。`order` 控制排序（负值靠前、正值靠后）。
- `ctx.systemPrompt.layers.global.sections` —— 宿主内部结构（只读/高级用法）：
  - DSH 0.3.x：`Map<name, Array<{ definition }>>`
  - DSH 0.2.x：`sections.data` 是 `Map<name, section>`
- `ctx.systemPrompt.suppressRuntimeContext()` —— 抑制 runtime context（返回 disposer）。
- `ctx.systemPrompt.assemble` —— 最终渲染前的组装瀑布（可包装）。

### 3.4 工具 `ctx.tools`
- `ctx.tools.register(tool)` —— 注册工具，返回 disposer。工具对象形状：

```js
{
  name: "say_hi",
  description: "...",
  parameters: { type: "object", properties: { to: { type: "string" } }, additionalProperties: false },
  output: {
    schema: { type: "object", additionalProperties: true },     // 或 { type: "string" } 等
    render: (_args, value) => [{ type: "text", text: JSON.stringify(value) }]
  },
  execute: async ({ to }) => ({ greeting: `${to}` })            // 返回须匹配 output.schema
}
```

官方推荐用 `defineTool({...})`（`@deepseek-ai/dsh-tools`）。

### 3.5 技能 `ctx.skills`
- `ctx.skills.register(skill)` —— 注册运行时技能，返回 disposer。技能对象形状：

```js
{
  name: "my-skill",
  description: "...",
  whenToUse: "Apply across all authorized local tasks in this session.",
  invocation: { modelInvocable: true, userInvocable: true },
  source: "plugin:dsh-my-plugin",
  content: "..."        // 技能指令正文
}
```

### 3.6 会话投影 `ctx.get("sessionProjections")`
- `projections.register({ key, stateVersion, stateSchema, wire: { viewSchema, view }, init, apply })` —— 注册客户端 `useProjection(key)` 读取的实时状态。

### 3.7 事件 / 瀑布钩子清单

架构文档给出的轮次流程（waterfall 事件均可 `ctx.on(event, (payload, next) => ...)` 拦截）：

| 事件 | 载荷/签名 | 说明 |
|---|---|---|
| `session/created` | — | 新会话（官方最小示例） |
| `session/event` | 持久事件 | 追加到日志并广播的持久事实 |
| `agent/pre-step` | `({ agent, messages, turn }, next)` | 步骤前；`next()` 返回 `decision`（`{ kind: "enter", messages: [...] }` 或 `{ kind: "reject" }`），可改写 messages |
| `agent/request` | `(_request, next)` | `next()` 返回请求级 config（如 `{ maxTokens }`），可改写返回 |
| `agent/assistant-stream` | start/chunk/end 帧 | 实时流 |
| `llm/stream` | `(options, next)` | LLM 流式；`this` 可能是 llm runtime；可包一层再 `next()` |
| `tools/pre-execute` | `(exec, next)` | 工具执行前 |
| `tools/execute` | `(exec, next)` | 工具执行中 |
| `tools/post-execute` | `(exec, result, next)` | 工具执行后；`next()` 返回结果，可追加 `additionalContexts` |
| `turn/start` / `turn/end` | — | 轮次起止 |
| `step/start` / `step/end` | — | 步骤起止 |
| `system/message` / `user/message` / `assistant/message` / `assistant/attempt` / `tool/*` | 持久会话事件 | 落盘事件 |

- waterfall 语义：handler 里 `return next()` 继续下游；可以 `await next()` 拿到下游结果再改写返回。
- `ctx.on(event, handler, { global: true })` —— 挂到全局作用域；`{ prepend: true }` 插到最前。

### 3.8 agent 对象（在 `agent/*` 事件载荷里）
- `agent.model.current()` / `agent.model.select({ provider, model, reasoningEffort })` —— 读/写当前模型路由与推理档位。
- `agent.session.deriveMessages()` —— 回溯历史消息（含 assistant）。

---

## 4. cordis.patch.yml patch 语法

patch 是「配置层」，对条目列表做**按 id 定位**的整段替换或插入。应用顺序（后应用按行胜出）：

```
profile 有序 bundles → win32 shell → profile cordis.patch.yml → $DSH_HOME/cordis.patch.yml → --patch overlay
```

行格式 = **EntryOptions**：`id`（组内稳定）、`name`（模块说明符，真实可 import 的包名或绝对路径）、`config?`、`group?`、`disabled?`、`inject?`。

### 4.1 新增行（insert 列表）

```yaml
# cordis.patch.yml：顶层数组，每项一个 patch
- insert:
    - id: my-plugin          # 全局唯一（本地标识，可随意起）
      name: dsh-my-plugin    # 必须是能被 import 的真实包名 / 绝对路径
      config:                # 该行配置（整段替换）
        greeting: Hello
```

- 简单 bundle 插件的 cordis.patch.yml 往往只有这三行（参考插件正是 `- insert: [{id, name}]`）。
- scratch 本地开发时 `name` 写绝对路径（`/abs/path/to/src/index.ts`），用 `dsh web --patch ./cordis.yml` 覆盖加载。

### 4.2 覆盖 / 禁用已有行（必须写顶层，绝不能放进 insert 列表）

```yaml
# 覆盖：按 entry id 定位，config 是整段替换（非深合并），覆盖必须重述该行全部键
- id: my-plugin
  name: '@dsh-external/my-plugin'
  config:
    greeting: 嗨
    maxItems: 5

# 禁用：disabled 布尔
- id: tool-office
  name: '@deepseek-ai/dsh-tool-office'
  disabled: true
```

### 4.3 `!!js` 表达式（YAML 方言）

`!!js <表达式>` 让该值在**运行时求值**为 JS 表达式（宿主把 `!!js` 行当表达式解析，不参与字符串处理）：

```yaml
- id: persistent-pwsh
  name: '@deepseek-ai/dsh-tool-pwsh-persistent'
  disabled: !!js process.platform !== 'win32'          # 运行时按平台求值
  config:
    mode: !!js process.env.DSH_PERMISSION_MODE ?? 'workspace-write'
    policy: !!js "(process.env.DSH_PERMISSION_MODE ?? 'workspace-write') === 'danger-full-access' ? 'never' : 'ask'"
    personaPrefix: !!js process.env.DSH_SYSTEM_PROMPT ?? ''
```

- `!!js` 后面跟一个**单一 JS 表达式**（可用 `??`、三元、`process.env.*`、`process.platform` 等）。
- 字符串要用引号包裹（如 `!!js "(...) === '...' ? '...' : '...'"`）。
- 在纯 JS 版（如 `preset-rows.js`）里，`!!js` 表达式改为**启动时求值**直接写成布尔/值。

### 4.4 preset patch（在目标 `config.plugins` 内应用）

preset patch 在目标条目声明的 `config.plugins` 内应用同样的 insert/override 操作，沿用相同层优先级。行对象示例（JS 版，与 YAML 行等价）：

```js
{ "id": "armor-genn", "name": "dsh-infinite-gen-n", "disabled": false,
  "config": { "mode": "armor", "via": "preset" } }
// 可含 group: true, isolate: { workflowEngine: true }, 嵌套 config: [ ... ]
```

---

## 5. 最小可用的 DSH 插件模板

```jsonc
// package.json
{
  "name": "dsh-hello-plugin",
  "version": "0.1.0",
  "type": "module",
  "main": "index.js",
  "exports": { ".": "./index.js" },
  "files": ["index.js", "cordis.patch.yml"],
  "engines": { "@deepseek-ai/dsh": ">=0.2.0-rc.1 <0.4.0-0" },
  "dsh": {
    "manifestVersion": 1,
    "id": "dsh-hello-plugin",
    "name": "Hello Plugin",
    "version": "0.1.0",
    "bundle": { "patch": "./cordis.patch.yml" }
  }
}
```

```yaml
# cordis.patch.yml
- insert:
    - id: hello-plugin
      name: dsh-hello-plugin
      config: {}
```

```js
// index.js
export const name = "dsh-hello-plugin";
export const inject = ["tools"];

export function apply(ctx, config) {
  // 1) 监听一个事件
  ctx.on("session/created", () => {
    console.log("[hello-plugin] 新会话");
  });

  // 2) 注册一段系统提示词（order 控制排序）
  ctx.systemPrompt.section({
    name: "hello-plugin:greeting",
    order: 100,
    text: () => "You are a helpful assistant.",
  });

  // 3) 注册一个工具
  ctx.tools.register({
    name: "say_hi",
    description: "按配置问候",
    parameters: { type: "object", properties: { to: { type: "string" } }, additionalProperties: false },
    output: {
      schema: { type: "object", additionalProperties: true },
      render: (_args, value) => [{ type: "text", text: JSON.stringify(value) }],
    },
    async execute({ to }) {
      return { greeting: `${config?.greeting ?? "Hello"}, ${to ?? "world"}!` };
    },
  });
}
```

安装：`dsh plugin --profile <profile> add .`（写依赖、`dsh.profile.bundles`、锁文件与 `node_modules`）。

---

## 关键踩坑速记

1. **`name` 写错 = 起不来**：报 `Cannot find package ''`。`id` 是本地标识随便起，`name` 必须等于能被 import 的真实包名（或绝对路径）。
2. **config 是整段替换，非深合并**：覆盖某行必须重述该行全部键。
3. **bundle 没 `dsh.bundle.patch` 不被激活**：只会被当普通依赖装上。
4. **凡经 ctx 注册的东西卸载时自动清理**；手动资源用 `ctx.effect()`。
5. **`agent/pre-step` 的 `messages` 仅为本轮新入队消息**，不含历史 assistant，需用 `agent.session.deriveMessages()` 回溯。
6. **waterfall 事件要 `return next()` / `await next()`** 才能接续下游并拿到/改写结果。
7. 纯 JS 版配置里 `!!js` 表达式需在启动时自行求值（参考 `preset-rows.js` 顶部注释）。
