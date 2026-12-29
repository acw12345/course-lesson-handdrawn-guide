# 手绘 HTML 指南架构、数据格式与 SVG 避坑规范

本参考手册定义手绘学习指南的统一视觉风格、双课型站点结构、HTML/JS 组件契约以及已踩过的渲染坑。

---

## 1. 视觉与字体规范（与样板 100% 一致）

- **主字体**：`AaManYuShouXieTi-2`（Aa 漫语手写体）。`assets/style.css` 已内置 `@font-face`，优先读本机已安装字体，回退到 `guide/fonts/AaManYuShouXieTi-2.ttf`。运行 `scripts/scaffold_guide.py` 会自动把字体复制到 `guide/fonts/`。全页字体统一走 CSS 变量 `--hand-font`（自定义 SVG 文字请用 `font-family: var(--hand-font)`，不要写死字体名），以便「正文字体」按钮整页切换；手写体缺失时静默回退楷体，不显示任何提示。
- **内置手绘要素**（`assets/style.css` 与 `assets/engine.js` 已原生提供，无需在 HTML 里重复手写）：
  - 网格笔记本纸背景（`--paper: #fbf8ef`）与 SVG `#rough` 抖动滤镜
  - 胶带便利贴 `.sticky`（`.pink` / `.sky` / `.mint` / `.yellow`）、手绘框 `.sketch` 与手绘配图框 `figure.diagram` + `figcaption`
  - 荧光笔 `.hl` / `.hl-pink` / `.hl-blue` 与红波浪线 `.wavy`
  - 参考资料来源小标签 `.src-bar` > `.src-pill`（`.anth` / `.spec` / `.ms` / `.mf` / `.cl`）与锁箱胶囊 `.lock-box` > `.lock-tag`
  - 开口试讲卡 `.talk-card`（沿途轻停顿变体 `.talk-card.quick`）、横线手写草稿框 `textarea.talk-input[data-talk]`、自查勾 `.talk-checks`、`[data-saved]` 自动保存提示、`.jump-back` 回跳链接（**纯自由练习，不计入掌握度**）
  - 暗色终端卡 `.terminal`、协议报文解剖 `.msg > .row`、多语言逐行点读器 `.code-reader`（自动识别 `.py`/`.md`/`.json`/`.yaml`/`.xml`/`.sh`/`.txt` 或显式 `data-lang`）、动画时序图 `.seq`、日志侦探 `.logbox`、随堂小测 `.quiz`
  - 左侧固定目录与加权掌握度进度条（**章节 40% + 小测 50% + 精选核心清单 10%**）+ 「正文字体切换」（手写体 / 楷体 / 黑体，整页含代码区统一生效）+ 「清空学习进度」

---

## 2. 双课型站点结构（全程不出现任何学习法名称）

### 2.1 实战编码课结构（约 10~13 站）

| 站次 | 标题方向 | 必备内容与组件 |
| :--- | :--- | :--- |
| 第 0 站 | 开始之前 | 零超纲锁箱、配套目录与文件清单、路线图 `.roadmap`、运行命令 `.terminal`、常见环境坑 `.sticky.pink` |
| 第 1 站 | 从源头想清楚（为什么需要它） | 贴近生活的痛点对比（`.cols` + `.sketch`）→ 核心机制手绘 SVG → 一句话金句卡 → 2 道 `.quiz` → 1 张轻停顿 `.talk-card.quick` |
| 第 2~4 站 | 前置小积木 A/B/C | **只讲本节代码真正用到的**格式/概念/语法，配真实抓包或短代码 `pre.py` + 2 道 `.quiz`（关键站末尾可加轻停顿卡） |
| 第 5 站 | 项目地图 | 读代码六步法 + 架构分层地图 `.map` + 模块职责卡 + 2 道 `.quiz` |
| 第 6~7 站 | 逐行精读源码 | 多个 `.code-reader`（覆盖全部核心文件）+ 模拟表格 `table.hand` + 2~3 道 `.quiz` |
| 第 8 站 | 跟着流程走 | 2~3 张 `.seq` 动画时序图（正常流 + 慢/复杂流 + 异常/取消流）+ 1 道 `.quiz` + 1 张轻停顿卡 |
| 第 9 站 | Log 怎么打 | 黄金埋点表 + `.logbox` 日志侦探（**必须用真实终端日志**）+ 1 道 `.quiz` |
| 第 10 站 | 动手实验室 | 6~9 个“先猜 → 再改 → 对照 `details.reveal`”实验（**所有报错必须先实测**） |
| 倒数第 2 站 | 试着讲给别人听 | 3~4 张 `.talk-card` 真实追问试讲卡（纯自由练习不绑进度，含自动保存草稿、自查勾、口语参考、回看锚点）+ 「3 句话串讲全节」便签 |
| 终点站 | 毕业考 & 核心清单 | 6~8 道 `.quiz.final`（终点站题数 ≤ 总题数 50%）+ **4~6 条**精选 `ul.checklist`（占掌握度 10%）+ `#cert` 毕业证书 |

### 2.2 概念入门 / 多文档精华提炼课结构（约 8~9 站）

| 站次 | 标题方向 | 必备内容与组件 |
| :--- | :--- | :--- |
| 第 0 站 | 开始之前 | 零超纲锁箱 `.lock-box` + **随堂官方文档精华地图 `table.hand`**（`.src-pill` 附原文链接）+ `.roadmap` |
| 第 1 站 | 为什么需要它 | 痛点对比卡片 → 生活化经典类比 → 手绘全景 SVG → 2 道 `.quiz` → 轻停顿 `.talk-card.quick` |
| 第 2~3 站 | 全局站位与概念大辨析 | 架构演进 SVG + 易混概念手绘对比表 `table.hand` + 协同工作场景串烧 + 随堂 `.quiz` + 轻停顿卡 |
| 第 4 站 | 揭开面纱（眼见为实） | 最朴素物理形态鸟瞰 + 极简 10~20 行静态标本 `.code-reader`（不超纲展开语法规范）+ 超越旧方案的核心优势 + `.quiz` |
| 第 5 站 | 宏观走一遍流程 | 2 张对比 `.seq` 步进动画（命中 vs 未命中 / 正向 vs 反向）+ `.quiz` + 轻停顿卡 |
| 第 6 站 | 实战判别场 | 常见类型/来源 + 6 道真实情景互动判别卡（`details.reveal` 先猜再揭晓）+ 安全/工程意识便签 + `.quiz` |
| 第 7 站 | 试着讲给别人听 | 4 张模拟对话试讲卡 `.talk-card`（纯自由练习不绑进度，含自动保存草稿 + 自查勾 + 口语示范 + 回看跳转）+ 3 句话串讲总复述 |
| 第 8 站 | 毕业考 & 核心清单 | 6~8 道 `.quiz.final`（终点站题数 ≤ 总题数 50%）+ **4~6 条**精选 `ul.checklist`（占掌握度 10%）+ `#cert` 毕业证书 |

> **掌握度加权设计原则**：`engine.js` 按 **章节打卡 40% + 全部小测 50% + 精选核心清单 10%** 计算掌握度（缺省模块自动归一化，未全部完成前最高封顶 99%）。请把基础检验题尽量分散在前面各站，使读者刚踏入终点站时进度已自然达到 **70%~75%**，而不是被最后一页吞掉一半以上。

---

## 3. HTML 组件与 `guide-data.js` 数据契约

### 3.1 核心交互组件标记

- **代码点读器**（自动按 `data-label` 后缀识别语言；也可显式加 `data-lang="py|md|json|yaml|xml|sh|text"`）：
  ```html
  <div class="code-reader" data-file="skill" data-label="SKILL.md" data-from="1" data-to="20" data-notes="s_head"></div>
  ```
- **手绘配图框**：`<figure class="diagram"><svg ...>...</svg><figcaption>图注说明</figcaption></figure>`（`style.css` 已内置边框、圆角与居中图注样式）。
- **动画时序图**：`<div class="seq" data-seq="fast"></div>`
- **日志侦探**：`<div class="logbox" data-logs="server"></div>`（概念课无真实日志时省略）
- **小测验**：`data-q` 全页唯一，`data-ans` 为 0-based 正确索引。
- **开口试讲卡（`engine.js` 原生自动持久化至 `localStorage`）**：
  ```html
  <div class="talk-card"> <!-- 沿途轻停顿加 .quick 类 -->
    <span class="talk-who">🙋 场景 1 · 小白朋友追问</span>
    <p class="talk-q">“……” </p>
    <textarea class="talk-input" data-talk="t1" placeholder="试着用大白话写下来……"></textarea>
    <ul class="talk-checks">
      <li><label><input type="checkbox" data-tchk="t1a">用生活比喻说清了核心</label></li>
    </ul>
    <div class="talk-foot">
      <span class="talk-saved" data-saved="t1">✓ 已自动保存</span>
      <span>卡壳了？回看 <a class="jump-back" href="#ch1">第 1 站 ↩</a></span>
    </div>
    <details class="reveal"><summary>💡 听听老司机怎么用大白话聊</summary><p>……</p></details>
  </div>
  ```
  - `data-talk` 全页必须唯一；`data-tchk` 全页必须唯一；`data-saved` 须对应同一卡片的 `data-talk`。
  - 可在试讲站放一个 `<button class="btn" id="clearTalkBtn" type="button">清空本页手写草稿</button>`，由 `engine.js` 自动接管清空草稿与勾选；点击侧边栏「清空学习进度」时也会一并清空。

### 3.2 `guide/assets/guide-data.js` 结构

```javascript
window.GUIDE_DATA = {
  storageKey: "lesson-ch3-01-what-is-skill-v1", // 每小节必须唯一！
  defaultActors: ["左侧角色", "右侧角色"],
  logWho: { s: "我们的服务端 LOG", c: "我们的客户端 LOG", u: "框架自带" },
  notes: {
    s_import: [[10, 10, `第 10 行讲解...`]],
  },
  seqActors: {
    demo_flow: ["左侧角色（≤8字）", "右侧角色（≤8字）"],
  },
  seq: {
    demo_flow: [
      { t: "c2s", label: "左→右箭头文字", note: "步骤讲解..." },
      { t: "s",   label: "右侧自循环文字", note: "步骤讲解..." },
      { t: "s2c", label: "右→左箭头文字", note: "步骤讲解..." },
      { t: "c",   label: "左侧自循环文字", note: "步骤讲解..." },
      { t: "cut", label: "红色虚线断开",   note: "连接关闭..." },
    ],
  },
  logs: {}, // 编码课填真实日志；概念课留空对象 {}
};
```

---

## 4. 必须遵守的五大技术与体验避坑

1. **❌ 严禁将水平 `<line y1==y2>` 单独包在 `filter="url(#rough)"` 里**
   - 水平线高度为 `0`，Chromium 的 `objectBoundingBox` 会把它裁成 `0px` 导致彻底消失。自定义 SVG 箭头统一改用微弧 `<path d="M x1,y Q mid,y±2.5 x2,y" stroke-linecap="round"/>`（不单独套 `#rough`）。
2. **❌ 严禁在 `ul.checklist label` 或 `.talk-checks label` 上使用 `flex` 布局**
   - 一旦 `<label>` 里混排文本与多个 `<code class="i">`，`flex` 会把每个片段拆成并排列并压成单字竖条。始终使用 `assets/style.css` 内置的 `block/inline-block + absolute checkbox` 样式，且精选清单严格控制在 **4~6 条**。
3. **❌ 手写体较宽，SVG 方框必须多留 25%~35% 余量**
   - 时序图角色名（`seqActors`）控制在 7~8 个汉字以内，确保 `190px` 角色框内绝不溢边；自定义 SVG 中文字请用 `font-family: var(--hand-font)`。
4. **❌ 严禁在 HTML 里用 `fetch()` 动态读本地源码**
   - 双击 `file://` 打开会被 CORS 拦截；一律通过 `build_code_data.py` 打包为 `assets/code-data.js` 引入。
5. **✅ 增量迭代用户正在看的指南时，必须保留已有进度 ID**
   - 当用户要求往已生成的指南里增补章节或卡片时，保持原有 `storageKey`、既有章节 `id`（`ch0..chN`）、既有 `data-q` 与 `data-k` 不变，让用户直接按 `F5` 刷新即可保留全部已答进度！
