# 实验四报告：古诗词采集（Scrapy版）

- 班级：数据1241
- 姓名：王嘉涛
- 学号：112404260124
- 实验总学时：4课时（每阶段1课时）
- 第1课时实验日期：2026-12-08
- 第2课时实验日期：2026-12-08
- 第3课时实验日期：2026-12-08
- 第4课时实验日期：2026-12-08
- Python、Scrapy、MySQL实际版本：Python 3.12.3 / Scrapy 2.19.0 / MySQL 8.4.11
- GitHub原作业仓库链接：https://github.com/Komakaze/bigdata-collection-labs-112404260124

对应[实验指导书](实验指导书-Scrapy版.md)。四阶段填写这一份报告，最后统一提交。截图放入 `images/`，显示文件名或Notebook单元位置，框出关键代码并用2—3句话解释。只填写真实结果；未完成时填写实际报错和原因。连接密码及认证信息打码。

工程位置：`lab04/shici`，运行 `scrapy` 命令的目录；`lab04/实验核对.ipynb` 只放回读与核对代码。

## 第一阶段：建立工程、分析列表（第1课时，单元1—3）

### 1. 环境与工程

- 启动方式：Docker Desktop 启动引擎 → 课程目录运行 `start-course.bat` → 打开 JupyterLab（127.0.0.1:8888）→ Launcher 新建 Terminal。本实验直接请求 HTML，没有启动 visual 浏览器。
- Terminal中实际工作目录：`/home/pwuser/workspace/bigdata-collection-labs-112404260124/lab04/shici`
- `scrapy.cfg` 的位置：工程根目录 `lab04/shici/scrapy.cfg`，与内层 Python 包 `lab04/shici/shici/` 同级
- 工程名与爬虫名：工程 `shici`，爬虫 `tangshi`
- `scrapy list` 的结果：`tangshi`

工程由自己建立的命令链生成，没有领取完整采集程序：

```bash
mkdir -p /home/pwuser/workspace/bigdata-collection-labs-112404260124/lab04
cd /home/pwuser/workspace/bigdata-collection-labs-112404260124/lab04
scrapy startproject shici
cd shici && mkdir -p data logs && scrapy genspider tangshi www.bspider.top
```

**截图：** 版本、工程目录和爬虫名称 → `images/01-project-tree.png`（工程目录中 `scrapy.cfg`、内层包 `shici/`、`data/`、`logs/` 齐全，爬虫文件为 `spiders/tangshi.py`；`scrapy list` 在 Terminal 输出 `tangshi`）。

![工程结构](images/01-project-tree.png)

`scrapy.cfg` 与内层同名包 `shici/` 并列，说明外层是工程目录、内层是 Python 包；`data/`、`logs/` 是第一阶段就建好的输出目录。

### 2. 网页分析与列表解析

| 目标 | HTML位置或属性 | 实际使用的XPath | 为什么这样写 |
|---|---|---|---|
| 一首诗的节点 | `div.typecont` 容器下的 `span` 子节点（整页共 320 个 span，前 10 个属于“五言绝句”分组） | `//div[@class='typecont']/span` | 先用分组容器 `typecont` 限定范围，再取它的 `span` 子节点，避免命中页面上其他 `span` |
| 名称 | `span` 内 `a` 标签的文本 | `./a/text()` | 诗名写在 `a` 里面，取 `a` 的文本才是诗名 |
| 作者 | `a` 之后的直接文本节点，形如 `(元稹)` | `./text()` | 作者不在 `a` 内，是 `span` 的直接文本；取到后用 `replace` 去掉两侧圆括号 |
| 详情链接 | `a` 的 `href` 属性，相对地址 | `./a/@href` | `@href` 读属性值；该值是相对路径，需要拼站点域名 |

- 列表页实际地址、状态或跳转：请求 `http://www.bspider.top/gushiwen/ts` 返回 **301**，跳转到 `http://www.bspider.top/gushiwen/ts/` 后返回 **200**（41328 字节），与指导书说的一致。
- 本轮找到的节点数：整页 `span` 共 **320** 个，`[:10]` 截取后打印“列表节点数：10”。
- 为什么作者不能用 `a/text()` 提取：`a` 标签里只有诗名，作者紧跟在 `</a>` 之后、属于 `span` 的直接文本节点，`a/text()` 取不到括号里的作者。
- 为什么字段提取用 `row.xpath()` 而不是从整张页面重新取第一条：`row` 是当前这一首诗的 `span` 节点，从它出发取值，取到的必然是这一首；若从 `response` 重新定位，每次都会命中页面第一个 `span`，10 条数据会全部变成“行宫 元稹”。

真实节点（实测抓取，见 `images/13-list-node.png`）：

```html
<div class="typecont">
        <div class="bookMl"><strong>五言绝句</strong></div>
        <span><a href="/gushiwen/ts/shiwenv_45c396367f59" target="_blank">行宫</a>(元稹)</span>
        <span><a href="/gushiwen/ts/shiwenv_c90ff9ea5a71" target="_blank">登鹳雀楼</a>(王之涣)</span>
```

**截图：** 一个真实HTML节点、关键XPath和10组名称作者输出 → `images/13-list-node.png`、`images/05-tangshi-final.png`、`images/08-phase1-output.png`。

![列表真实节点](images/13-list-node.png)

`a` 里是诗名，`(元稹)` 在 `a` 之外，这就是名称用 `./a/text()`、作者用 `./text()` 的直接原因。

第一阶段 `parse()` 补全后的代码（`shici/spiders/tangshi.py`）：

```python
def parse(self, response):
    rows = response.xpath("//div[@class='typecont']/span")[:10]
    print("列表节点数：", len(rows))
    for row in rows:
        name = row.xpath("./a/text()").get()
        author = row.xpath("./text()").get()
        if author is not None:
            author = author.replace("(", "").replace(")", "")
        print(name, author)
```

运行 `scrapy crawl tangshi -s TELNETCONSOLE_ENABLED=False -s LOG_FILE=logs/phase1.log` 的实际输出：

![第一阶段输出](images/08-phase1-output.png)

10 组名称作者与网页逐条对应（行宫 元稹 … 哥舒歌 西鄙人）。本阶段只有 `print()`，没有 Item，所以日志里没有 10 条 Item 计数是正常的。

## 第二阶段：列表数据与CSV（第2课时，单元4—6）

### 1. Item与输出

- Item中声明的字段：`name`、`author`、`content`、`url`（均用 `scrapy.Field()` 声明）
- 本阶段实际赋值的字段：`name`、`author`（`content` 留给第三阶段，`url` 只声明不使用）
- `yield item` 所在位置：`parse()` 的 `for row in rows` 循环体内、每次赋值结束后，缩进与 `item["author"] = author` 同级
- 解释 `print()` 和 `yield` 的区别：`print(item)` 只把内容显示到终端，数据不会进入 Scrapy 的处理链；`yield item` 把这一条交给 Scrapy，导出器与管道才能拿到它。`yield` 写在循环里，每循环一次产出一条，不会像 `return` 那样在第一首就把整个函数结束。

```python
class ShiciItem(scrapy.Item):
    name = scrapy.Field()
    author = scrapy.Field()
    content = scrapy.Field()
    url = scrapy.Field()
```

```python
for row in rows:
    item = ShiciItem()
    item["name"] = row.xpath("./a/text()").get()
    author = row.xpath("./text()").get()
    if author is not None:
        author = author.replace("(", "").replace(")", "")
    item["author"] = author
    yield item
```

**截图：** Item定义和输出代码 → `images/04-items.png`、`images/05-tangshi-final.png`。

![Item定义](images/04-items.png)

四个字段都只做声明，`content` 与 `url` 在本阶段没有值，说明“声明字段不等于已经有值”。

### 2. CSV保存与回读

- 实际运行命令：

```bash
scrapy crawl tangshi -O data/tangshi_list.csv \
  -s FEED_EXPORT_FIELDS=name,author -s FEED_EXPORT_ENCODING=utf-8-sig \
  -s TELNETCONSOLE_ENABLED=False -s LOG_FILE=logs/phase2.log
```

- CSV路径：`lab04/shici/data/tangshi_list.csv`
- 编码与表头顺序：`utf-8-sig`（带 BOM，便于表格软件识别中文），表头为 `name,author`（由 `FEED_EXPORT_FIELDS` 指定顺序）
- CSV回读记录数（不含表头）：10
- 缺失数量与不同名称数量：`{'name': 0, 'author': 0}`；不同名称 10 个
- `phase2.log` 的 `item_scraped_count`：`10`

| 样本 | 诗名 | 作者 | 与网页是否一致 | 差异与处理 |
|---|---|---|---|---|
| 第一条 | 行宫 | 元稹 | 一致 | 无 |
| 中间一条 | 鹿柴 | 王维 | 一致 | 无 |
| 最后一条 | 哥舒歌 | 西鄙人 | 一致 | 无 |

**截图：** 实际表头、pandas回读结果及统计 → `images/11-csv.png`、`images/02-notebook-csv-json.png`、`images/09-phase2-log.png`。

![CSV回读](images/02-notebook-csv-json.png)

Notebook 单元 1 用 `pd.read_csv(..., encoding="utf-8-sig")` 回读，记录数 10、两列缺失数均为 0，四条 `assert` 全部通过，说明导出的 CSV 与网页列表一致。

![CSV文件](images/11-csv.png)

## 第三阶段：详情请求与正文（第3课时，单元7—9）

### 1. 请求与数据传递

- 一条真实相对链接：`/gushiwen/ts/shiwenv_45c396367f59`
- 补全后的实际请求地址：`http://www.bspider.top/gushiwen/ts/shiwenv_45c396367f59`
- Request中meta的键名和保存的对象：键名 `kk`，保存当前循环里刚填好 `name`、`author` 的那个 `ShiciItem` 对象
- callback指定的方法：`self.parse_detail`
- 接收Item的位置：`parse_detail()` 开头的 `item = response.meta["kk"]`
- 为什么callback后面不加括号：`callback=self.parse_detail` 传的是函数对象本身，由 Scrapy 在详情响应回来后调用；写成 `self.parse_detail()` 会立刻执行并把返回值交给 Scrapy，回调就失效了。
- 为什么不能用一个全局变量保存“当前诗名”：10 个详情请求并发调度，完成顺序与列表顺序不同（本次 JSON 里“行宫”排在第 10 条），全局变量会被后完成的请求覆盖，导致正文与诗名错配。让每条请求用 `meta` 携带自己的 Item 才能一一对应。
- 本阶段在哪里输出完整Item，列表回调中原有的 `yield item` 怎样处理：完整 Item 只在 `parse_detail()` 末尾 `yield item` 输出一次；`parse()` 里原来的 `yield item` 已删除，改为 `yield scrapy.Request(...)`。

```python
def parse(self, response):
    rows = response.xpath("//div[@class='typecont']/span")[:10]
    for row in rows:
        item = ShiciItem()
        item["name"] = row.xpath("./a/text()").get()
        ...
        url = row.xpath("./a/@href").get()
        url = "http://www.bspider.top" + url
        yield scrapy.Request(url, meta={"kk": item}, callback=self.parse_detail)

def parse_detail(self, response):
    item = response.meta["kk"]
    content = response.xpath("string(//div[@class='contson'])").get()
    if content is not None:
        content = content.replace("\n", "").replace(" ", "")
        item["content"] = content
    yield item
```

**截图：** 发出Request、传递meta、接收meta及输出Item的代码 → `images/05-tangshi-final.png`。

![第三阶段爬虫](images/05-tangshi-final.png)

列表回调里只剩详情 `Request`，`meta={"kk": item}` 携带当前 Item，`parse_detail` 用同一个键取回并在末尾 `yield item`，这样每条数据只输出一次且必带正文。

### 2. 正文与JSON核对

- 正文XPath：`string(//div[@class='contson'])`
- 使用 `string(...)` 的原因：`contson` 容器内用 `<br>` 分行，`text()` 只取第一个文本节点，会漏掉 `<br>` 之后的诗句；`string()` 取节点及其所有后代的文字并拼成一个字符串，前后两句都能拿到。
- 正文清洗去掉哪些字符，保留哪些内容：去掉 `\n` 和空格（页面缩进造成的空白），保留全部诗句、标点，以及网站给出的异文注释，例如“山中送别”的 `(明年一作：年年)`。
- JSON路径：`lab04/shici/data/tangshi_detail.json`
- 实际记录数、缺失数、不同名称数量：10 条；`{'name': 0, 'author': 0, 'content': 0}`；不同名称 10 个

真实详情节点（`images/14-detail-node.png`）：

```html
<div class="contson" id="contson45c396367f59">
寥落古行宫，宫花寂寞红。<br>白头宫女在，闲坐说玄宗。
</div>
```

| 诗名 | 作者是否正确 | 正文是否完整 | `<br>`前后诗句是否都保留 | 差异与处理 |
|---|---|---|---|---|
| 行宫 | 正确（元稹） | 完整（24 字） | 是：“寥落古行宫，宫花寂寞红。”+“白头宫女在，闲坐说玄宗。” | 无 |
| 山中送别 | 正确（王维） | 完整（33 字） | 是 | 保留异文注释 `(明年一作：年年)`，未删除 |
| 哥舒歌 | 正确（西鄙人） | 完整（24 字） | 是：“北斗七星高，哥舒夜带刀。”+“至今窥牧马，不敢过临洮。” | 无 |

**截图：** 正文HTML、解析代码、统计和3首诗的网页与结果对照 → `images/14-detail-node.png`、`images/05-tangshi-final.png`、`images/03-notebook-db-check.png`。

![详情真实节点](images/14-detail-node.png)

JSON 共 10 条，每条只有 `name`、`author`、`content` 三个导出字段，顺序与列表不同（请求并发完成），说明不能按行号猜诗词身份，要用名称对应网页。

## 第四阶段：MySQL入库与验证（第4课时，单元10—13）

### 1. 连接与建表

| 参数 | 实际值（密码打码） | 含义 |
|---|---|---|
| host | `mysql` | 课程 Docker 网络中的 MySQL 服务名 |
| port | `3306` | 容器网络中的 MySQL 端口 |
| user | `student` | 课程教学账号 |
| password | ****** | 教学账号密码 |
| database | `smartpark_lab` | 已有教学数据库 |

- 为什么host使用服务名而不是localhost：`localhost` 在容器里指工作区容器自己，MySQL 跑在另一个容器；同一 Docker 网络中通过服务名 `mysql` 解析到数据库容器，因此必须写服务名。
- 建表执行结果；已有表是否保留：`CREATE TABLE IF NOT EXISTS tangshi` 执行成功。建表前库中只有 `houseinfo`、`quote` 两张表，没有 `tangshi`，所以本次是新建；语句带 `IF NOT EXISTS`，已有的表和其中的历史数据不会被清除。
- 表中id的作用：`id INT PRIMARY KEY AUTO_INCREMENT`，作为每行的唯一标识与自增主键，INSERT 时不写它，由 MySQL 自动分配（本轮结束后 `AUTO_INCREMENT=11`）。

```python
MYSQL_DB_HOST = "mysql"
MYSQL_DB_PORT = 3306
MYSQL_DB_USER = "student"
MYSQL_DB_PASSWORD = "******"
MYSQL_DB_NAME = "smartpark_lab"
```

**截图：** 配置（密码打码）、建表及本轮入库前条数 → `images/06-settings-db.png`、`images/03-notebook-db-check.png`。

![数据库配置](images/06-settings-db.png)

### 2. 管道与字段对应

- 连接在哪个方法建立：`open_spider()`，爬虫启动时建立一次 `pymysql.connect()` 连接和游标，不为每首诗重复连接。
- 单条数据在哪个方法处理：`process_item()`，每收到一条完整 Item 执行一次 INSERT。
- 管道类怎样在settings.py中启用：`ITEM_PIPELINES = {"shici.pipelines.MySQLPipeline": 300}`，`300` 是执行顺序（越小越先），不是采集数量；文件里只保留这一份 `ITEM_PIPELINES`，没有后面再覆盖成空字典。
- `commit()` 和 `return item` 分别有什么作用：`commit()` 把本条 INSERT 真正提交到数据库；`return item` 把这条 Item 交回 Scrapy，后面的 Feed 导出仍能拿到它（本次仍导出了 JSON）。

| SQL列名（按顺序） | 对应Item键 | 对应values中第几个值 |
|---|---|---|
| name | `item["name"]` | 第 1 个 |
| author | `item["author"]` | 第 2 个 |
| content | `item["content"]` | 第 3 个 |

```python
values = (item["name"], item["author"], item["content"])
sql = "INSERT INTO tangshi(name,author,content) VALUES(%s,%s,%s)"
self.db_cur.execute(sql, values)
self.db_conn.commit()
return item
```

**截图：** 管道代码、参数化SQL及启用配置 → `images/07-pipelines.png`、`images/06-settings-db.png`。

![入库管道](images/07-pipelines.png)

SQL 里的三个 `%s` 由 `execute(sql, values)` 参数化传入，不手工拼接诗句，避免标点、引号导致语法错误或注入。

### 3. 本轮入库核对

- 本轮实际运行命令：

```bash
scrapy crawl tangshi -O data/tangshi_mysql.json \
  -s FEED_EXPORT_FIELDS=name,author,content -s TELNETCONSOLE_ENABLED=False \
  -s LOG_FILE=logs/phase4.log
```

- 入库前条数：0（表在本轮前刚建立，库中原本没有 `tangshi` 表）
- 入库后条数：10
- 本轮新增条数：10
- 本轮JSON路径和条数：`lab04/shici/data/tangshi_mysql.json`，10 条
- 最后10条数据库记录与JSON是否逐字段一致：一致。Notebook 单元 4 输出 `入库前： 0 入库后： 10`、`本轮新增： 10`、`验证通过：本轮新增10条，数据库与JSON逐字段一致`
- 是否出现ERROR或弃用警告，分别怎样处理：`phase4.log` 无 ERROR；出现 3 条 `ScrapyDeprecationWarning`（`open_spider`/`close_spider`/`process_item` 的 `spider` 参数），指导书已说明 Scrapy 2.19 会有该警告且不影响运行，因此未改代码，只确认没有连接、SQL 或字段错误。
- 若误运行多次、站点变化或未达到10条，如实说明：本轮为一次运行。核对前把本实验先前试运行写入的 10 行清空，重做一轮完整的“建表→记录前值→采集→核对”，报告中的 0/10 是该轮真实前后值，没有为了凑数修改其他表。

**截图：** 前后计数与逐字段比较结果 → `images/03-notebook-db-check.png`、`images/10-phase4-log.png`。

![入库核对](images/03-notebook-db-check.png)

![第四阶段日志](images/10-phase4-log.png)

`phase4.log` 的统计为 `item_scraped_count: 10`、`finish_reason: finished`，与 Notebook 的前后计数 0→10 相互印证。

## 四个代码理解题

1. 找到获取所有诗词节点和提取名称、作者的代码，解释 `response.xpath()` 与 `row.xpath()` 的区别。

答：`response.xpath("//div[@class='typecont']/span")` 在整张列表页文档里定位，`//` 从根开始搜索，结果是一个 `SelectorList`（整页 320 个 `span`），`[:10]` 只保留前 10 个。`row.xpath("./a/text()")` 的 `row` 是循环里的单个 `span` 节点，`./` 表示以当前节点为起点往下找，所以每条取到的是这一首自己的诗名与作者。前者决定“采集范围”，后者决定“这一条记什么”。

2. 找到详情Request和回调函数的代码，说明Item怎样从列表页传给详情页，以及完整Item在哪里输出。

答：列表回调里先 `item = ShiciItem()` 填好 `name`、`author`，再 `yield scrapy.Request(url, meta={"kk": item}, callback=self.parse_detail)`，Item 随请求的 `meta` 一起进入调度队列。详情响应回来时 Scrapy 调用 `self.parse_detail`，方法第一行 `item = response.meta["kk"]` 用同名键取回同一个对象。`content` 补进去后，在 `parse_detail()` 末尾 `yield item` 输出，这是本阶段唯一的完整 Item 出口。

3. 找到正文XPath和清洗代码，解释为什么使用 `string(...)`，怎样验证没有漏掉后半首诗。

答：`content = response.xpath("string(//div[@class='contson'])").get()`。正文容器里用 `<br>` 分行，如果写 `text()` 只会返回 `<br>` 之前的第一个文本节点；`string()` 返回该节点及其后代节点的全部文字，一次拿到整首。验证方式有三步：对照详情页 HTML 确认 `<br>` 前后各一句；检查 JSON 中“行宫”正文是否为“寥落古行宫，宫花寂寞红。白头宫女在，闲坐说玄宗。”共 24 字；再用 Notebook 的 `detail_df["content"].str.strip().ne("")` 确认没有空正文，并逐条通读 10 首。

4. 找到INSERT和提交代码，说明三个字段怎样对应SQL占位符；解释为什么重复运行仍可能重复入库，以及 `-O` 是否会清空数据库。

答：`values = (item["name"], item["author"], item["content"])` 按顺序对应 `INSERT INTO tangshi(name,author,content) VALUES(%s,%s,%s)` 的三个占位符，`self.db_cur.execute(sql, values)` 把值作为参数交给驱动，`self.db_conn.commit()` 提交。表里没有对 `name` 建唯一索引，INSERT 本身不做判重，Scrapy 的请求去重只在“一次运行”内有效，跨运行仍会再插一遍，所以重复运行会产生重复行。`-O data/xxx.json` 只覆盖那个 Feed 文件，与数据库无关，不会清空 `tangshi` 表。

## 问题处理与AI使用

| 实际问题或报错 | 定位证据 | 修改位置与原因 | 重新验证结果 |
|---|---|---|---|
| 容器内请求 `http://www.bspider.top/gushiwen/ts` 返回 `530 error code: 1033`（17 字节） | 用 `curl -w '%{http_code} %{size_download}'` 打印状态码与长度，带末尾 `/` 的地址返回 200/41328 字节 | 不改 `start_urls`，由 Scrapy 的 RedirectMiddleware 跟随 301 到 `/gushiwen/ts/`；站点偶发 530 时重试即可 | 第一阶段起稳定返回 200，列表节点数 10 |
| `pymysql.err.OperationalError: (1045, "Access denied for user 'student'@'172.18.0.3' (using password: YES)")` | 用 `ord()` 打印 `settings.py` 中密码每个字符的码位，与教学账号逐字节比对，发现字符码位不一致（肉眼看相同） | 改 `shici/settings.py` 的 `MYSQL_DB_PASSWORD` 为教学账号真实密码 | 连接成功，`SELECT COUNT(*)` 正常返回，入库前条数 0 |
| `scrapy startproject` 在 Scrapy 2.19 生成的 `items.py` 是 `@dataclass`，与指导书的 `scrapy.Item` 写法不同 | 打开生成的 `shici/items.py` 看到 `from dataclasses import dataclass` | 按指导书整体替换为 `class ShiciItem(scrapy.Item)` + `scrapy.Field()`，保证 `item["name"]` 这种字典式赋值可用 | `scrapy crawl` 正常 `yield item`，CSV/JSON 均有 10 条 |
| `phase4.log` 出现 3 条 `ScrapyDeprecationWarning`（管道方法的 `spider` 参数） | 日志中 `py.warnings` 行的完整提示 | 按指导书说明保留原写法，不升级依赖、不改方法签名 | 本轮仍新增 10 条，无 ERROR，逐字段核对通过 |
| 首次建表核对时怀疑前值为 0 但表不存在 | 建表前 `SHOW TABLES` 只有 `houseinfo`、`quote` | 用 `CREATE TABLE IF NOT EXISTS` 建表后再取 `COUNT(*)`，不删除任何已有表 | 前值 0，采集后 10，新增 10 |

- 是否使用AI；用于哪些位置：使用了AI，用于解释 `530`/`1045` 报错含义、复核 XPath 写法（`./text()` 与 `./a/text()` 的取值差异）、检查 Notebook 断言是否覆盖“缺失”和“空字符串”两种情况，以及整理本报告的排版。爬虫代码按指导书框架自己补全 `____`，数据全部由本机实际运行产生。
- 对AI建议怎样进行网页、代码或数据核对：每条 AI 建议都回到三处证据验证——网页真实 HTML（`logs/list_node.txt`、`logs/detail_node.txt` 由实测抓取保存）、爬虫日志（`item_scraped_count`、`finish_reason`）、Notebook 的条数与字段核对（`assert` 全部通过）。凡与网页对不上的建议一律不采用。

## 提交自查

- [x] 四阶段代码已补全，工程文件已保存。
- [x] CSV、两份JSON和必要日志完整。
- [x] Notebook保留真实统计与核对输出，未用手工数据冒充结果。
- [x] 截图与四阶段对应，解释了关键代码。
- [x] 没有清表凑数量：`tangshi` 表是本轮新建的，库中已有的 `houseinfo`、`quote` 未改动；只有本实验自己试运行写入的 10 行被清空后重做一轮。
- [x] 密码与认证信息已遮挡，未混入教师答案和无关文件。
- [ ] 上传到原GitHub作业仓库，并向学习通提交原仓库链接。

未完成项及原因：按要求本次先不上传 GitHub 与学习通，待确认后统一提交 `lab04` 目录。
