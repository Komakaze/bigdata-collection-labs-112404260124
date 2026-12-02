# 实验三报告：QQ邮箱采集（Playwright版）

- 班级：数据1241
- 姓名：王嘉涛
- 学号：112404260124
- 第1—2课时实验日期：2026-11-20
- 第3—4课时实验日期：2026-11-20
- 第5—6课时实验日期：2026-12-02
- 第7—8课时实验日期：2026-12-02
- 所用工具：Playwright（Python 异步 API）
- 工具版本与运行环境：Playwright 1.62.0；Chromium 151.0.7922.34；Python 3.12；pandas 3.0.5；Docker 容器内 JupyterLab（127.0.0.1:8888），浏览器画面经 `L07_L08_visual` 的 noVNC 显示
- 实验Notebook文件名：`qqmail_lab03_playwright.ipynb`
- GitHub原作业仓库链接：<https://github.com/Komakaze/bigdata-collection-labs-112404260124>
- 数据来源（教师练习邮件 / 自备无敏感练习邮件 / 其他，说明）：本人 QQ 邮箱收件箱中的通知类、推广类邮件（游戏厂商通知、商店促销、登录提醒等），不含私人通信正文

> 四个阶段写在同一份报告中，最后统一提交一次。截图放在 `images/`，关键代码显示文件名、行号或单元位置，用红框标出，每项附2—3句话解释。只填写真实结果；未完成写明原因。截图、CSV和Notebook输出提交前脱敏，不展示登录凭据。

对应教师下发的《实验指导书-Playwright版.md》（本仓库未收录指导书原文）。单元1—2为第一阶段，3—6为第二阶段，7—9为第三阶段，10—12为第四阶段；单元13为选做。

## 第一阶段：扫码登录（第1—2课时）

### 1. 环境和运行方式

- 使用的启动脚本：`start-course-visual.bat`（教师发放的 `L07_L08_visual` 可视化增量包，已安装）
- 运行位置：Docker内JupyterLab的Notebook代码单元
- 自己新建的Notebook文件名：`qqmail_lab03_playwright.ipynb`
- 所选工具版本：Playwright 1.62.0，Chromium 151.0.7922.34（`browser.version` 输出）
- 启动或依赖问题及处理：本仓库把作业放在 `bigdata-collection-labs-112404260124/lab03/`，而 `L07_L08_visual` 在工作区根目录，二者不是同级，因此把 `Path.cwd().parent / "L07_L08_visual"` 改为“从当前目录逐级向上找到 `L07_L08_visual`”，`course_visual.prepare()` 正常返回，浏览器在可视化桌面中显示。

**截图：** 环境成功运行和工具版本，注意遮挡可视化连接中的认证信息。

![](images/01-env-version.png)

图中为单元1的输出：`private_data` 目录解析到 `lab03/private_data`，浏览器版本 151.0.7922.34，说明 Playwright 已连上可视化显示服务并成功启动带窗口的 Chromium。

### 2. 扫码与登录判断

- 人工完成的操作：用手机 QQ 扫描浏览器画面中的二维码，并在手机上确认登录
- 登录成功控件的定位方式和选择器：左侧导航 `page.locator(".sidebar-menus").get_by_text("Inbox", exact=True)`（本次账号界面为英文，对应指导书的“收件箱”）
- 等待条件与最长等待时间：`await inbox.wait_for(timeout=600000)`，最长 10 分钟，元素出现即继续
- 本次实际结果：扫码后约 3 秒左侧 `Inbox` 出现，打印“登录成功”，点击后地址变为 `https://wx.mail.qq.com/home/index?...#/list/1`，收件箱显示 362 封

**截图：** 登录判断代码和真实成功输出；若失败，附实际报错。

![](images/02-login.png)

图中 `timeout=600000` 是 10 分钟的毫秒值；输出区三行分别是“请在浏览器画面中扫码 / 登录成功 / 当前地址”，地址中的会话 `sid` 已打码。

![](images/00-inbox.png)

登录后收件箱的真实画面：左上角 `Inbox` 高亮，右侧显示 362 封，列表按 Today / Yesterday / Last week 分组，每行有发件人、主题、时间和摘要。右上角本人账号已打码。

说明：程序如何区分“页面已打开”和“已经登录”？

答：`goto` 只保证登录页 HTML 加载完成，此时页面里只有二维码而没有邮件列表。程序不判断页面是否打开，而是等待“登录后才存在”的元素——左侧导航的 `Inbox`——出现。这个元素由登录后的邮箱主界面渲染，未登录时 DOM 中不存在，所以 `wait_for` 返回就等价于“已进入收件箱”。

## 第二阶段：采集10封邮件并保存CSV（第3—4课时）

### 1. 页面分析与字段提取

| 目标     | 实际使用的定位方式                                       | 取值方法                                                     |
| ------ | ----------------------------------------------- | -------------------------------------------------------- |
| 一封普通邮件 | CSS `.mail-list-page-item`，每行带 `data-mailid` 属性 | `locator(ROW_CSS)`；单封用 `[data-mailid="..."]` 拼回          |
| 发件人    | CSS `.cmp-account-nick`（行内）                     | `inner_text()`                                           |
| 发件人邮箱  | 悬停发件人后浮层中的 CSS `.cmp-email-address`             | `hover()` → `wait_for(state="visible")` → `inner_text()` |
| 主题     | CSS `.mail-subject`                             | `inner_text()`                                           |
| 列表时间   | CSS `.mail-time`                                | `inner_text()`                                           |

- 如何识别并跳过聚合入口：行内若存在 `.gg-unread-count`（广告/聚合入口标记），`count()` 大于 0 就 `return None` 跳过；本账号收件箱未出现该入口，判断保留但未触发。
- 如何确保邮箱属于当前邮件，而不是上一封的卡片：先把鼠标移到本行 `.mail-time`，再 `wait_for(EMAIL_CSS, state="hidden")` 等上一张名片消失；随后 `scroll_into_view_if_needed()` 把发件人滚入可视区，等滚动类 `.ui-float-scroll-body-scrolling` 消失（滚动时页面不响应悬停）；最后才悬停本行发件人并等名片可见再读。

**截图：** 一封邮件的父容器、关键字段定位代码，以及正确解析的一条脱敏样本。

![](images/03-selectors.png)

单元3把 6 个选择器固定成常量。行容器用 `.mail-list-page-item`，`get_row()` 再拼 `[data-mailid="..."]`，这样列表刷新后仍能按 ID 重新定位，而不是抓住旧元素。

![](images/04-parse-functions.png)

`get_ids()` 用 `evaluate_all` 一次性读出整批 `data-mailid`；`read_list_mail()` 依次取发件人、主题、时间，再走“移开鼠标→等旧卡片消失→滚动→悬停→等新卡片→读邮箱”的流程。个别发件人无名片时用 `try/except` 把邮箱留空，避免整批中断。

![](images/05-basic-10.png)

单元5的输出：`成功采集： 10`，并打印前 3 条记录，字段与页面一致。验证码类数字在截图与公开CSV中已打码。

说明：选择一个字段，解释从页面节点到自己代码中选择器的过程。

答：以“邮箱”为例。列表行里直接看得到昵称，但看不到邮箱，说明邮箱要么在摘要里、要么在悬停浮层里。把鼠标放到发件人昵称上，页面弹出一张名片；此时在开发者工具 Elements 面板用“选取元素”点名片上的邮箱文字，定位到 `div.xmail-ui-hyperlink.cmp-email-address`，它是名片里唯一承载地址的节点（同级的 `cmp-basic-nick` 是昵称）。因为它是浮层、全页只有一张，所以代码里用 `page.locator(".cmp-email-address")` 而不是从行内查找；再配合“先等旧名片消失、再悬停本行”保证读到的是当前这封。

### 2. CSV保存与回读

- 原始CSV本地路径：`private_data/mail_basic.csv`
- 公开CSV路径：`data/mail_basic_public.csv`
- 实际表头：`发件人, 邮箱, 主题, 时间`
- 成功采集的普通邮件数：10
- CSV回读数据行数（不含表头）：10
- 是否为10条、每条4字段；若不符，说明原因：是。10 条、每条 4 字段，`len(basic_df)` 输出 10，`list(basic_df.columns)` 为 4 列。

**截图：** 框出 `pd.DataFrame()`、`to_csv()`、`read_csv()`，以及 `index=False`、编码和条数统计。

![](images/06-save-csv.png)

单元6中 `save_records()` 用 `pd.DataFrame(records, columns=...)` 建表、`to_csv(path, index=False, encoding="utf-8-sig")` 保存，`read_records()` 用 `pd.read_csv(..., dtype=str, keep_default_na=False)` 全部按字符串回读，避免“02:05”被当成时间、长数字被转成浮点。输出显示表头 4 列、记录数 10，并展示回读后的 10 行。

### 3. 样本核对

选第一封、中间一封和最后一封，逐字段对照页面与CSV。

| 样本 | 邮件位置或脱敏代号             | 发件人、邮箱、主题、时间是否一致                                                                                         | 差异与处理          |
| -- | --------------------- | -------------------------------------------------------------------------------------------------------- | -------------- |
| 1  | 第 1 行（Today 分组，02:05） | 一致：Tom Clancy's Rainbow Six Siege / <news@updates.ubisoft.com> / Season 4 Has Officially Arrived / 02:05 | 无              |
| 2  | 第 6 行（Nov 26）         | 一致：info / <info@passport.yostar.co.jp> / 【Yostar】メールアドレスの認証コードは \*\*\*\*\** / Nov 26                     | 主题内验证码已打码，其余一致 |
| 3  | 第 10 行（Nov 20）        | 一致：Steam Team / <noreply@steampowered.com> / Steam 上有新的登录操作 / Nov 20                                     | 无              |

**截图：** 脱敏后的3条核对证据。

![](images/05-basic-10.png)

上图为单元5的输出（第一封、第二封、第三封），字段与页面逐项一致；中间一封（第 6 行 `info`，Nov 26）与最后一封（第 10 行 `Steam Team`，Nov 20）在 `images/00-inbox.png` 的列表中位置、发件人、主题、时间均可逐行对应。

### 第二阶段检查记录

- [x] 扫码登录和登录状态判断完成。
- [x] 10封普通邮件采集、CSV保存和核对完成。
- [x] 源码、原始数据、截图和本报告已在本地保存。

未完成项与下一次需要继续的工作：无。

## 第三阶段：滚动采集与邮件ID去重（第5—6课时）

### 1. 滚动与等待

- 滚动容器选择器：`.mail-list-page .ui-float-scroll-body`（页面上另有一个侧栏滚动容器 `.ui-float-scroll-body.sidebar-menus`，必须加 `.mail-list-page` 前缀限定）
- 每批开始位置如何记录：`top = await get_box().evaluate("box => box.scrollTop")`，采集前先读
- 下一屏位置如何计算：`next_top = min(top + clientHeight, scrollHeight - clientHeight)`，并用 `scrollHeight - clientHeight` 卡住末尾
- 怎样判断新一批已更新：滚动后 `wait_for_function` 在浏览器里比对滚动前后的 `data-mailid` 数组，`JSON.stringify` 不相等才继续
- 实际停止原因（完成3批 / 末尾 / 异常，说明）：完成 3 批（`batch == 2` 时提前 `break`）；本次未到列表末尾

**截图：** 滚动、等待列表ID变化、停止条件的代码与真实日志。

![](images/07-scroll-code.png)

单元7的 `collect_batches()`：每批先记录 `scrollTop`，采集后计算下一屏位置，写入 `scrollTop` 并用 `wait_for_function` 等 ID 列表真的变化。实测 `scrollHeight` 为 27698、可视高 512（视口 1000×760），说明列表是长列表虚拟滚动。

![](images/08-batches.png)

单元8的真实日志三行：第1批新增10、第2批新增9、第3批新增8，累计 27；随后 `read_csv` 回读 27 条、唯一 ID 27、重复 ID 0。

### 2. 邮件ID与去重

- 邮件ID来自哪个属性：列表行 `div.mail-list-page-item` 的 `data-mailid` 属性
- `seen_ids` 在哪里创建，怎样跨批次共用：在 `collect_batches()` 内 `records, seen_ids = [], set()` 创建一次，作为参数传进每一次 `parse_batch()`，三批共用同一个集合
- ID何时加入集合：`read_list_mail()` 成功返回记录、`result.append(record)` 之后立即 `seen_ids.add(mail_id)`；被跳过（聚合入口）或已存在的 ID 不加入

**截图：** ID读取、重复跳过和集合更新代码。

![](images/09-replay.png)

单元9用同一批 `page_records` 的前 5 个 ID 再走一次 `parse_batch(replay_ids, seen_ids)`：输出“重复采集新增： 0”，并且保存后 `before == page_path.read_bytes()` 为 `True`，说明文件字节级未变。

| 批次 | 本批新增唯一邮件数 | 累计唯一邮件数 |
| -- | --------- | ------- |
| 1  | 10        | 10      |
| 2  | 9         | 19      |
| 3  | 8         | 27      |

- 原始CSV：`private_data/mail_pages.csv`
- 公开CSV：`data/mail_pages_public.csv`
- CSV列数及表头（应为5列：邮件ID、发件人、邮箱、主题、时间）：5 列，`邮件ID, 发件人, 邮箱, 主题, 时间`
- CSV数据行数：27
- 唯一ID数量：27
- 重复ID数量：0
- 在同一运行中重复采集已有批次，新增条数：0
- 重复采集后，CSV是否增加记录：否（`CSV内容未变： True`，文件字节不变）

**截图：** 回读数量、ID唯一性核对，以及同一次运行中重复采集新增0条的证据。

![](images/08-batches.png)

`len(page_df)=27`、`nunique()=27`、`duplicated().sum()=0` 三行同时成立，说明 27 条记录对应 27 个唯一邮件，没有把同一封采两次。

说明：为什么这项验证能证明去重，而仅仅关闭程序后重新覆盖CSV不能证明？

答：单元9是在**同一次运行、同一个 `seen_ids` 集合**里，主动把已经采过的 5 个 ID 再送进 `parse_batch()`。如果去重逻辑有效，这 5 个 ID 命中 `if mail_id in seen_ids: continue` 被跳过，新增必须是 0；同时因为没有任何新记录，重新保存后的文件与之前字节相同。若只是关掉程序重跑再覆盖 CSV，即使没有去重，文件看起来也可能“没有重复”——因为新一次运行是从头覆盖写，旧的重复被覆盖掉了，看不出跳过的过程。区别在于：前者验证的是“集合能否识别已采 ID”，后者只验证了“文件被重写”。

## 第四阶段：邮件详情与正文采集（第7—8课时）

### 1. 进入详情并返回

- 试采CSV本地路径：`private_data/mail_details_trial.csv`（仅本地核对，不要求提交）
- 先行测试的3封邮件代号：`ZC0002_UlDNNvOMBSEu32sAiX~TR10`、`ZC0001_gYPNPfiMBCAu32sArC7fw10`、`ZC0028_u7nNtnOMAycu32sALM7Yu10`
- 点击详情的定位方式：`get_row(mail_id).locator(".mail-subject").click()`，点主题进入阅读视图
- 正文容器选择器：`.xmail-html-render-content`（在 `.mail-detail-content > .detail-content-box > .xmail-html-render-shadow-wrap` 内异步渲染）
- 返回列表和恢复位置的方法：`page.get_by_text("Back", exact=True).click()` 返回，再 `get_box().evaluate("(box, value) => box.scrollTop = value", top)` 恢复进入前的滚动位置
- 怎样重新定位滚动后的元素：返回后统一调用 `get_row(mail_id)` 重新构造 `[data-mailid="..."]` 定位器，并 `wait_for(state="attached")` 等它重新出现在 DOM，不复用旧句柄

**截图：** 进入详情、读取正文、返回和恢复列表位置的关键代码。

![](images/10-detail-code.png)

单元10的 `read_detail()`：先记录 `scrollTop`，点击主题，`wait_for(state="visible", timeout=30000)` 等正文容器渲染完成再 `inner_text()`；`finally` 里必定返回列表、恢复滚动位置、重新等待该行挂载，保证一封失败也不影响下一封。

![](images/14-detail-page.png)

详情视图的真实画面：上方是主题、发件人、时间与收件人，中间 `.xmail-html-render-content` 位置渲染正文，左上角有返回按钮 `Back`。本人地址已打码。

### 2. 接入批次循环并核对

- 计划采集批次（通常3批；提前到末尾时说明）：3 批（`collect_batches(include_details=True)` 默认 3 批）
- 正文CSV列数及表头（应为7列：邮件ID、发件人、邮箱、主题、时间、正文、附件文件）：7 列，`邮件ID, 发件人, 邮箱, 主题, 时间, 正文, 附件文件`
- 实际保存正文记录数：27
- 有可见文字的正文数：27
- 空正文或失败数及原因：0（正文长度最短 227 字符、最长 1634 字符）
- 与阶段3邮件ID范围不同的原因（相同时写“一致”）：一致（两个 CSV 的 ID 集合对称差为 0）
- 原始CSV：`private_data/mail_details.csv`
- 公开CSV：`data/mail_details_public.csv`

| 样本 | 邮件代号              | 正文实际字符数 | 与详情可见文字是否一致                    | 返回后能否继续   |
| -- | ----------------- | ------- | ------------------------------ | --------- |
| 1  | ZC0002_UlDNN…TR10 | 929     | 一致（英文推广邮件，含 "View in browser"） | 能，下一封正常打开 |
| 2  | ZC0001_gYPNP…fw10 | 227     | 一致（EA 安全代码通知，短正文）              | 能         |
| 3  | ZC0028_u7nNt…Yu10 | 823     | 一致（Ubisoft 商店促销）               | 能         |

**截图：** CSV回读数量、正文长度及脱敏后的正文核对样本。不要展示私人正文原文。

![](images/11-detail-trial.png)

单元11先用 `max_mails=3` 试采：日志“第1批，新增3，累计3”，输出三封的正文长度 929 / 227 / 823，确认短正文、长正文都能读到，且返回后能继续。

![](images/12-detail-final.png)

单元12正式跑 3 批：新增 10 + 9 + 8 = 27，7 列，记录数 27，重复 ID 0，正文非空 27，与阶段三的 27 个 ID 完全一致。

说明：怎样确认保存的是正文，而不是主题、摘要或整个页面？正文含换行时怎样统计邮件记录数？

答：正文容器用的是 `.xmail-html-render-content`，它只包裹邮件正文的渲染区，不含主题（`.mail-detail-subject`）、发件人信息（`.mail-detail-basic`）和底部按钮（`.mail-detail-reply`）；如果误取 `.mail-list-page-reader`，读到的 209 个字符里会混进 “More options / Reply All / Forward” 这些按钮文字，与页面正文对不上。验证方式是拿三封样本的字符数与详情页可见文字逐字对照（929 / 227 / 823），并检查首句与页面一致。正文含大量换行，因此记录数一律用 pandas 的 `len(df)` 统计，不数文本行；`mail_details.csv` 有 955 个物理行，但 `len(detail_df)` 是 27，正是这个原因。

### 3. 选做：附件下载

- 是否选做：未选做
- 选做试采CSV：`private_data/mail_attachments_trial.csv`（本次未生成）
- 使用的无敏感练习附件类型：无
- 成功下载文件数：0
- 文件大小及完成状态：未执行
- 没有附件的邮件如何处理：未选做，`DOWNLOAD_ATTACHMENTS` 保持 `False`，`附件文件` 列统一写空字符串

未选做不影响正文必做项。正文 CSV 中 `附件文件` 列 27 条全为空。

![](images/13-public-csv.png)

提交用的三份公开 CSV 由单元最后一步生成：邮箱本地部分打码（`n***@updates.ubisoft.com`）、正文截断到 30 字符并加“已脱敏截断”、账号、昵称与验证码数字替换为 `***`。

## 问题与解决

- 遇到的问题、定位过程、修改及实测结果（没有可写“无”）：

1. **登录等待一直超时。** 账号界面是英文，左侧写 `Inbox` 而不是“收件箱”，`get_by_text("收件箱")` 永远等不到。在页面里确认文字后改为 `get_by_text("Inbox", exact=True)`，并把容器限定在 `.sidebar-menus`，避免命中邮件正文里的同名单词；改后扫码数秒即打印“登录成功”。
2. **一屏只有 8 封，采不满 10 封。** 列表是虚拟滚动，DOM 中同时只渲染可视区附近的行，视口 1000×620 时只有 8 行。实测 620/720/760/800 四种高度分别渲染 8/10/10/11 行，最终把视口高度改为 760（可视高 512，每行约 64px），单元5一次循环即可取满 10 封。
3. **悬停 `.mail-sender` 不弹名片，EA、info 两类发件人邮箱为空。** 起初把“悬停区域”写成 `.mail-sender`（整个发件人单元格），结果名片不出现，8 封里 2 封邮箱为空。对照实验发现只有悬停在昵称 `.cmp-account-nick` 上才弹出 `.cmp-basic-account`，改为 `.cmp-account-nick` 后 EA 得到 `EA@e.ea.com`、info 得到 `info@passport.yostar.co.jp`，问题解决。**重跑时仍有个别行会漏**：最后一次运行中第 5 行（第二封「ブルーアーカイブ」）悬停 8 秒名片未弹出，`try/except` 把邮箱留空并继续，最终 10 封里 9 封有邮箱。这类失败是浮层渲染时机问题，不影响其他字段，也不中断整批；若要求 10/10，可对该行重试或把 `timeout` 从 8000 提高到 15000。
4. **正文读出来是 0 个字符。** 一开始按直觉取 `.detail-content-box` / `.mail-detail-content`，`inner_text()` 都是空，但页面截图明明有正文。逐层检查发现内容挂在 `.xmail-html-render-shadow-wrap` 里、是异步渲染，且真实容器名是 `.xmail-html-render-content`；改为 `wait_for(state="visible", timeout=30000)` 等渲染完成后再读，27 封全部读到正文。
5. **作业目录与可视化目录不同级。** 仓库把实验放在 `lab03/`，`L07_L08_visual` 在工作区根目录，指导书里的 `Path.cwd().parent / "L07_L08_visual"` 找不到模块。改为向上逐级查找 `L07_L08_visual` 后 `course_visual.prepare()` 正常，浏览器能显示窗口。


- 尚未解决的问题或未完成步骤（没有可写“无”）：附件下载（单元13，选做）未做；无其他遗留。

## 思考题

1. 人工扫码完成了什么？程序如何判断已经登录？为什么不能只用固定等待？

   答：扫码完成的是“把手机上的登录态授权给浏览器会话”——二维码里带一次性票据，手机确认后服务端下发 Cookie，浏览器后续请求才会被识别为已登录用户，这一步无法由脚本代替。程序判断登录不靠时间，而是等待登录后才会出现的元素（左侧 `Inbox`）通过 `wait_for`：未登录时它不在 DOM 里，出现即说明主界面已渲染。固定等待两端都不安全：网速慢、扫码慢时等 10 秒仍停在二维码页，后续 `locator` 全部超时；网络快时又要白等。条件等待是“事件驱动”，快则立即继续，慢则一直等到上限。
2. 为什么按邮件ID去重，而不按发件人或主题？结合自己的实测说明。

   答：发件人和主题都不唯一。本次实测里 `info` 这个发件人出现 3 次、`【公式】ブルーアーカイブ` 出现 2 次，同一个人还会重复发不同主题的推广（`news@updates.ubisoft.com` 同时发了 “Season 4” 和 “Black Friday”）。若按“发件人+主题”去重，会把不同邮件误判为重复而漏采；反过来同一封邮件在不同批次里主题可能被截断显示，又会被当成新邮件重复采。`data-mailid` 是邮件在服务端的唯一标识（形如 `ZC0002_UlDNNvOMBSEu32sAiX~TR10`），滚动前后同一封的 ID 不变、不同邮件必不同，所以用它做键最稳。
3. 列表摘要和详情正文有什么区别？返回列表后如何避免失效元素和漏采？

   答：列表摘要来自 `/list/maillist` 那一层的行数据，只有发件人、主题、时间、摘要片段，且是虚拟滚动渲染的“当前屏”元素；详情正文是点击后单独请求并渲染到 `.xmail-html-render-content` 的完整内容，长度、结构都与摘要不同（本次最短 227、最长 1634 字符，摘要只有几十字）。返回列表后旧句柄会失效，因为虚拟列表把行节点回收重建了，所以代码里不保存元素对象，只用 `mail_id` 重新构造 `get_row(mail_id)` 并 `wait_for(state="attached")`；同时返回后先把 `scrollTop` 恢复到进入前的位置，保证下一封还在可视区、能被悬停和点击，避免“返回后列表跳回顶部导致后面几封漏采”。
4. 结合所选工具，说明一次真实问题的定位与修改。若使用AI，写明哪些建议经过自己的运行核对。

   答：以“正文读不出来”为例。现象是 `read_detail()` 返回空字符串，但截图里正文可见。定位过程：先在页面执行 `document.querySelector('.detail-content-box').innerText.length` 得到 0，再逐层向上找，发现 `.mail-detail-content` 也是 0；用文本节点反查祖先链，看到真正承载文字的是 `.xmail-html-render-content`（`textContent` 长度 8663），而它的父层 `.xmail-html-render-shadow-wrap` 序列化出来只有一个空 `div`，说明内容是点击后异步渲染的。修改分两步：选择器换成 `.xmail-html-render-content`，等待条件从“元素存在”改成 `wait_for(state="visible")` 并给 30 秒超时。实测 3 封试采得到 929/227/823 字符，与页面逐字对照一致，正式跑 27 封全部非空。AI 在这里给的是排查思路（检查 iframe、shadow DOM、异步渲染）和选择器候选，是否成立都以我在容器里跑出来的 `count()`、`innerText` 长度和最终 CSV 为准；中途它一度判断“正文在 iframe 里”，实测 `page.frames` 只有主框架，这条被推翻，因此没有采用。

## 最终统一提交检查

- [x] 四阶段在同一份报告中，已区分必做和选做；未完成项如实说明。
- [x] 原仓库 `lab03/` 中包含自己补全的 `qqmail_lab03_playwright.ipynb`、三份公开CSV、报告和脱敏截图。
- [x] 原始邮件和私人附件保留在本地，未上传Cookie、登录态文件、账号密码、`.env`或认证连接地址。
- [x] Notebook输出已检查，图片和数据能正常打开。
- [ ] 四阶段结束后统一上传实验三，学习通提交原作业仓库链接。（本次按要求先不上传，文件已在本地就绪）

数据和截图的脱敏方法；各CSV之间怎样保持ID及字段对应关系：

脱敏分三处：① 原始 CSV 只留在 `private_data/`（已被 `.gitignore` 忽略），公开版本写进 `data/`，规则是邮箱保留首字母、本地部分换成 `***`，正文截断到 30 字符并标注“已脱敏截断”，本人账号、昵称、6 位以上验证码数字统一替换为 `***`；② Notebook 输出在提交前把地址里的 `sid` 会话参数替换成 `***`，避免泄露登录态；③ 截图里的账号、昵称、验证码用同一个替换脚本在页面文字层遮盖后再截，保留可读性。

三份 CSV 的对应关系靠 `邮件ID`（`data-mailid`）贯通：`mail_basic.csv` 是前 10 封的 4 字段子集；`mail_pages.csv` 在同样 4 字段前加 `邮件ID`，覆盖 3 批 27 封；`mail_details.csv` 在 5 字段后再加 `正文`、`附件文件`，记录仍是那 27 封，行序与批次顺序一致。核对方式是集合运算：两个阶段的 ID 集合对称差为 0、`duplicated().sum()` 为 0，所以任意一行都能用 `邮件ID` 精确回指到同一封邮件的列表行与详情正文。

如使用AI，简述它帮助了什么，以及自己编写、修改、运行和核对了什么：

使用了 AI 辅助。它帮忙的是：讲解指导书里的空位该填什么、把“选择器该怎么找”拆成“开发者工具里看节点 → 写成 CSS → 用 `count()` 验证命中数”的步骤、以及第 4 题里排查正文容器的思路。自己完成并核对的是：在容器里逐条实测每个选择器的命中数量（如 `div[data-mailid]` 命中 8、`.mail-subject` 命中 8、`.cmp-email-address` 悬停后命中 1）；发现英文界面后改用 `Inbox`；实测四种视口高度确定 760；实测 `.mail-sender` 与 `.cmp-account-nick` 的悬停差异；把 10 封、3 批、重复验证、27 封正文逐项跑通并核对条数与字符数；三次扫码登录均由本人完成，AI 无法代替。
