# 代码实测与浏览器可视化验收清单

每一小节交付前，**必须完成以下全部 3 阶段验证**，不允许“靠想象写报错”或“写完 HTML 没看过就交差”。

---

## 阶段 1：内容与样例实测（按课型执行）

### 课型 A：实战编码课
1. **依赖安装与纯净运行**：
   - 使用 `uv sync` 在当前小节目录创建独立 `.venv`。
   - 跑通所有正常演示路径与边界路径（如中途取消、未知参数等）。
2. **Windows PowerShell 5.1 避坑**：
   - 不支持 `&&`，命令拼接用 `;`；捕获 Python 子进程 stdout 时设置 `$env:PYTHONUNBUFFERED = "1"`。
   - 启动后端前先检查端口占用，避免误杀用户终端：
     ```powershell
     Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
     ```
3. **动手实验室逐项实跑**：
   - 每个“故意改坏代码看报错”实验必须真实跑一次，记录**逐字准确的异常类型与报错文本**写入 `details.reveal`，跑完清理临时脚本。

### 课型 B：概念入门 / 多文档提炼课
1. **多源资料准确度核对**：确认所有关键概念、对比与链接均真实出自参考文档，未混入后续小节的超纲字段或底层深挖。
2. **PPT 截图可读性核对**：若用户上传的拼图 PPT 被压缩导致文字模糊不可读，严禁猜测内容，在交付说明里如实提醒。
3. **静态标本核对**：若包含 `.code-reader` 标本文件，确认已通过 `build_code_data.py --print-lines` 生成 `code-data.js` 且行号精确对齐。

---

## 阶段 2：指南双层静态体检（改到零错误 + 零告警）

按顺序执行：

```powershell
# 1. 若包含源码/标本文件，重新打包并核对行号
python <skill_dir>/scripts/build_code_data.py <lesson_dir> <key=path...>

# 2. 运行严格模式静态自检（errors + warnings 必须全部为空；也可用 --json 获取结构化输出）
python <skill_dir>/scripts/validate_guide.py <lesson_dir> --strict
```

只有退出码为 `0` 且输出 `[PASS] 所有硬检查与体验体检全部通过！` 后，才允许进入阶段 3。

---

## 阶段 3：浏览器真机验收（DOM 几何自动体检 + 三屏必查）

1. 在 `<lesson_dir>/guide` 下临时启动本机静态服务（后台守护进程）：
   ```powershell
   Set-Location "<lesson_dir>\guide"
   python -m http.server 8788 --bind 127.0.0.1
   ```
2. 委派 `browser` 子代理（默认 `Model: "flash"`）在桌面视口（如 `1366x900`）打开 `http://127.0.0.1:8788/%E5%AD%A6%E4%B9%A0%E6%8C%87%E5%8D%97.html`，执行以下检查：

### 3.1 DOM 几何自动体检（使用 Playwright Locator `boundingBox` / `viewportSize`，无需 `page.evaluate`）
让 `browser` 子代理按以下 4 条规则检测（若环境允许 `evaluate` 也可直接跑脚本，禁止 `evaluate` 时用 Locator API 等效检测），确认全部 0 异常：
1. **无页面横向溢出**：文档宽度 ≤ 视口宽度（`1366px`）。
2. **清单 / 试讲自查勾 `<code>` 无竖排挤断**：遍历 `ul.checklist code, .talk-checks code`，每个可见元素的 `boundingBox()` 不得出现窄高竖条（`width < 90 && height > 70`）。
3. **自定义 SVG 无文字溢框**：遍历非 `.seq-svg` 的 `main svg`，每段 `<text>` 的 `boundingBox` 左右边界不超出其所在 `<rect>` 超过 `3px`。
4. **点读器非空且高亮正确**：每个 `.code-reader` 均渲染了 `.cl` 代码行，且 Markdown/JSON 等非 Python 标本高亮类名符合预期（如 `.md` 标题为 `.tk-hd` 而非 `.tk-com`）。

### 3.2 三屏肉眼必查与核心交互
- [ ] **第 1 屏（首屏 + 侧边栏）**：无 JS Console / 资源 404 错误；侧边栏站次完整；点击「正文字体」可在 手写体 / 楷体 / 黑体 间整页统一切换且刷新保留（本机未装手写体时静默回退楷体属正常通过）。
- [ ] **第 2 屏（核心图表 + 点读器 + 动画时序图）**：自定义 SVG（含 `figure.diagram`）文字无贴边/裁切；所有 `.seq` 点「全部展开」后角色框、微弧箭头与标签清晰无重叠；`.code-reader` 源码高亮语言正确（如 `SKILL.md` 的 `# 标题` 呈标题色而非注释灰），点读切换正常。
- [ ] **第 3 屏（页面底部：开口试讲 + 毕业考 + 精选核心清单）**：
  - 开口试讲草稿输入 + 勾选自查勾后出现「已自动保存」，刷新保留，测完清空恢复干净；
  - **必看末尾 `ul.checklist` 截图**：4~6 条单列排版整齐，行内 `<code class="i">` 正常折行绝不竖排碎裂；
  - 点测掌握度加权变化（打勾 1 章 / 答对 1 题 / 勾 1 条清单后进度条实时联动，最后清空测试进度恢复初始 0%）。
3. 如有视觉或交互缺陷，修复后复测至 100% 通过。
4. **收尾**：使用 `manage_task` 关闭临时 `http.server` 后台任务，不留下孤儿端口进程（idle 的 browser 子代理无需 kill）。
