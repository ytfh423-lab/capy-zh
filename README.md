# Capy 桌面客户端 · 简体中文汉化

<p align="center">
  <a href="LICENSE.md"><img src="https://img.shields.io/badge/license-PolyForm_Noncommercial_1.0.0-blue" alt="License: PolyForm Noncommercial 1.0.0"></a>
  <img src="https://img.shields.io/badge/%E4%BB%85%E9%99%90%E9%9D%9E%E5%95%86%E4%B8%9A%E7%94%A8%E9%80%94-orange" alt="仅限非商业用途">
  <img src="https://img.shields.io/badge/platform-macOS-lightgrey" alt="Platform: macOS">
  <img src="https://img.shields.io/badge/Capy-0.14.2-black" alt="Capy 0.14.2">
</p>

给 **Capy 桌面客户端（macOS，Electron）** 做的非官方简体中文汉化补丁。  
原版 `/Applications/Capy.app` 保持原样、不被修改；登录状态、钥匙串、系统权限、自动更新都不受影响。

> **许可**：本项目仅供个人非商业用途使用，**禁止任何形式的商业使用**。详见下方「[许可协议](#许可协议)」及 [`LICENSE.md`](LICENSE.md)。

---

## 原理

```
Capy 中文.app（启动器）
   └─ launch.sh
        ├─ 用随机本地调试端口启动原版 /Applications/Capy.app
        │     └─ open -a /Applications/Capy.app --args --remote-debugging-port=<port>
        └─ 启动 capy-zh-injector.py（CDP 注入守护进程）
              └─ 通过 Chrome DevTools Protocol 给每个 capy:// 窗口注入 capy-zh.js
                    ├─ 页面加载前注入（Page.addScriptToEvaluateOnNewDocument）
                    ├─ 页面已打开时立即注入（Runtime.evaluate）
                    └─ 新窗口 / 刷新 / SPA 路由切换后自动保持生效
```

`capy-zh.js` 是一个运行时 DOM 翻译层：

- 内置约 2600 条界面词条（侧边栏、主界面、输入框、设置页、登录页、菜单、弹窗、空状态、错误提示等）
- 只翻译界面文字：文本节点，以及 `placeholder` / `title` / `aria-label` / `alt` / `aria-description`
- 用 `MutationObserver` 跟踪 React 的后续渲染，新增节点、文案变化、属性变化都会即时翻译
- 刻意跳过：消息正文（`[data-bubble-body]`）、Markdown 内容块、代码块（`pre`/`code`）、编辑器（CodeMirror/Monaco/ProseMirror）、终端（`.xterm`）、`contenteditable` 输入区
- 支持少量动态句式（如 `Model: xxx`、`from xxx on capy.ai, opens in a new tab`、`Capy (process 123) is using this Mac…`）

**为什么不直接改 `app.asar` / `_shell.html`？**  
Capy 客户端带 Developer ID 签名 + 强化运行时。改动包内任何资源都会破坏签名，必须重新签名；而重签名后应用无法再解密原版保存在 macOS 钥匙串里的 `safeStorage` 数据（登录 token、设备信任密钥），会触发「设备信任状态被篡改」并清空本地信任授权，同时屏幕录制、辅助功能、通知等 TCC 权限也要重新授权。因此采用「启动器 + CDP 注入」方案，完全不碰原版包体。

---

## 安装

双击 `install.command`（或在终端执行 `bash install.command`）。脚本会：

1. 把补丁文件复制到 `~/Applications/Capy中文汉化/`
2. 在 `~/Applications/Capy 中文.app` 生成一个带 Capy 图标的启动器

不需要 `sudo`，不会改动 `/Applications/Capy.app`。

## 使用

1. **先退出正在运行的 Capy**：菜单栏 Capy → 退出 Capy（⌘Q）。
2. 在「访达 → 应用程序」或聚焦搜索（⌘Space）里打开 **「Capy 中文」**。
3. 界面文字即显示为中文。

> - 如果打开「Capy 中文」时原版 Capy 还在运行，会弹出提示让你先退出它（同一时间只能有一个 Capy 实例使用本地机器）。
> - 汉化版与原版共用同一个 Capy 应用本体和用户数据（`~/Library/Application Support/Capy`），登录状态、线程、设置全部通用；从「Capy 中文」启动即中文，从原版图标启动即英文。
> - 若在 Capy 设置里开启了「登录时启动」，建议关闭它，改为在「系统设置 → 通用 → 登录项」里加入「Capy 中文」。

## 卸载

双击 `uninstall.command`：删除 `~/Applications/Capy中文汉化/` 和 `~/Applications/Capy 中文.app`。原版不受影响。

---

## 目录结构

| 文件 | 说明 |
| --- | --- |
| `install.command` | 安装脚本（生成启动器 + 复制补丁） |
| `uninstall.command` | 卸载脚本 |
| `launch.sh` | 启动器脚本：检查是否已有 Capy 运行 → 选随机端口 → 启动注入进程 → 启动原版 Capy |
| `capy-zh-injector.py` | CDP 注入守护进程（纯 Python 标准库，自带最小 WebSocket 客户端） |
| `capy-zh.js` | 渲染层翻译脚本（翻译引擎 + 内置词典），由 `src/build.py` 生成 |
| `src/dict.json` | 翻译词典源文件（英文 → 中文），约 2600 条 |
| `src/engine.template.js` | 翻译引擎模板（`/*__DICT__*/ {}` 处会被替换成词典） |
| `src/build.py` | 重新生成 `capy-zh.js` |

### 扩充翻译

1. 编辑 `src/dict.json`，按 `"English text": "中文译文"` 添加词条（键必须与界面实际渲染的文本一致，大小写敏感）。
2. 运行 `python3 src/build.py` 重新生成 `capy-zh.js`。
3. 把新的 `capy-zh.js` 复制到 `~/Applications/Capy中文汉化/capy-zh.js`（或重新运行 `install.command`），重启「Capy 中文」。

也可以在浏览器 DevTools（`capy://app` 窗口，若通过启动器启动可访问 `http://127.0.0.1:<端口>` 的调试端口）里执行 `window.__CAPY_ZH__.size` 查看词条数，或用 `window.__CAPY_ZH__.translate("New thread")` 测试单条翻译。

---

## 已知限制

- **系统菜单栏（Capy / 文件 / 编辑 / 视图 / 窗口 / 帮助）、Dock 右键菜单、托盘菜单、原生弹窗**仍是英文：这些由 Electron 主进程的原生 `Menu` 生成，不经过渲染进程，CDP 无法触及。要汉化它们必须修改 `app.asar` 并重签名，会带来上面说的钥匙串 / 权限副作用，所以本补丁没有这么做。
- **消息正文、代码块、终端、编辑器、网页预览**不翻译（避免把代码、命令、用户内容翻坏）。
- 词典之外的英文会原样显示；Capy 版本更新后新增的界面文字也可能暂时是英文，可按上面的方法补充词条。
- 必须通过「Capy 中文」启动器打开；直接点原版 Capy 图标仍是英文界面。
- 启动器通过本地调试端口注入，端口只绑定 `127.0.0.1`、每次随机、应用退出后注入进程会自动结束。

## 故障排查

| 现象 | 处理 |
| --- | --- |
| 打开「Capy 中文」没反应 / 还是英文 | 确认是从「Capy 中文」打开的，且启动前原版 Capy 已完全退出（`pgrep -f "/Applications/Capy.app/Contents/MacOS/Capy"` 应无输出） |
| 弹出「Capy 已经在运行」 | 先按 ⌘Q 退出原版 Capy，再重新打开「Capy 中文」 |
| 部分界面仍是英文 | 属于词典未覆盖，编辑 `src/dict.json` 补充后重新构建 |
| 想临时关闭汉化 | 直接打开原版 `/Applications/Capy.app` 即可（英文） |
| 检查注入进程 | `ps aux \| grep capy-zh-injector` |

## 已验证范围

在 macOS 26.2（arm64）上的 Capy 0.14.2 实测通过：

- 启动器以 `--remote-debugging-port` 启动原版同构应用、注入进程通过 CDP 成功注入并渲染
- 登录页（`capy://app/sign-in`）：标题、登录按钮、输入框 placeholder、注册链接等
- 主界面（`capy://app/new`）：侧边栏（新建线程 / Captain / 线程 / 议题 / 自动化 / 探索 / Drive）、输入框、模型选择器、项目入口、提示横幅等；未翻译项仅剩 Capy、Captain、Drive、模型名等专有名词
- 设置页（`/settings/general`）：侧边栏菜单与通用设置项

---

## 许可协议

本项目采用 **[PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0)**（完整英文条款见 [`LICENSE.md`](LICENSE.md)），要点如下：

- **仅限非商业用途**：允许个人学习、研究、实验、业余项目、公益/教育/科研等非商业场景使用。
- **禁止商业使用**：不得将本项目或其衍生作品用于商业产品、商业服务、公司内部经营业务，不得售卖、付费分发、捆绑销售，或以任何方式直接/间接获利。
- **允许非商业修改与分享**：在非商业前提下可以修改、再分发，但必须保留 `LICENSE.md`、版权声明与署名（含 `Required Notice` 行），并附上本仓库链接。
- **不得移除声明**：不得删除或更改版权、许可声明，不得暗示原作者为你的衍生作品背书。
- **无担保**：本项目按「现状」提供，不附带任何明示或暗示的担保，作者不对使用或无法使用本项目造成的任何损失承担责任。
- **商业授权**：如需商业使用，须另行取得作者书面许可。

> 以上中文为便于理解的摘要，若与英文条款有歧义，以 [`LICENSE.md`](LICENSE.md) 中的官方英文条款为准。  
> 本项目为非官方汉化，与 Capy 官方无关；Capy 客户端及其商标、内容归其权利人所有。
