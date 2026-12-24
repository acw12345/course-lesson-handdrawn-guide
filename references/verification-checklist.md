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

## 阶段 2：指南静态自检

按顺序执行：

```powershell
# 1. 若包含源码/标本文件，重新打包并核对行号
python <skill_dir>/scripts/build_code_data.py <lesson_dir> <key=path...>

# 2. 运行静态自检（行号越界、缺失键、占位符、quiz 索引、SVG 水平线陷阱、零方法论标签、试讲卡 ID 唯一性）
python <skill_dir>/scripts/validate_guide.py <lesson_dir>
```

确认输出 `[PASS] 所有静态自检项全部通过！` 后再进入阶段 3。

---

## 阶段 3：浏览器可视化验收

1. 在 `<lesson_dir>/guide` 下临时启动本机静态服务（后台守护进程）：
   ```powershell
   Set-Location "<lesson_dir>\guide"
   python -m http.server 8788 --bind 127.0.0.1
   ```
2. 委派 `browser` 子代理（默认 `Model: "flash"`）在桌面视口（如 `1366x900`）打开 `http://127.0.0.1:8788/%E5%AD%A6%E4%B9%A0%E6%8C%87%E5%8D%97.html` 检查以下 7 项：
   - [ ] **零错误**：无 JS Console / 未捕获页面错误，全部静态资源 HTTP 200。
   - [ ] **字体生效**：`#font-warn` 保持隐藏，正文、标题、便签、草稿框、SVG 文字均为 `AaManYuShouXieTi-2` 手写体。
   - [ ] **零元术语检查**：确认页面内未出现“第一性原理”“费曼学习法”“费曼”等生硬方法论标签。
   - [ ] **SVG 渲染完整**：所有自定义 SVG 框内文字无贴边/裁切；所有 `.seq` 时序图点击「全部展开」后，角色框、箭头与文字清晰无重叠。
   - [ ] **点读器 / 日志侦探 / 小测 / 情景折叠卡**：逐类点测，确认交互与解析展开正常。
   - [ ] **开口试讲卡持久化**：在 `textarea[data-talk]` 输入测试文字并勾选 `input[data-tchk]`，确认出现「已自动保存」提示，刷新页面后内容与勾选保留，最后清空测试输入保持干净。
   - [ ] **响应式与侧边栏**：桌面宽屏侧边栏完整显示所有站次，掌握度随勾选/答题实时变化。
3. 如有视觉或交互缺陷，修复后复测至 100% 通过。
4. **收尾**：使用 `manage_task` 关闭临时 `http.server` 后台任务，不留下孤儿端口进程（idle 的 browser 子代理无需 kill）。
