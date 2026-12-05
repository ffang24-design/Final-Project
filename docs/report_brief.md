# 写报告用的结果说明

这份文档给写报告的人看。代码已经跑完，所有数字都在 `results/tables/`，所有图都在 `results/figures/`。下面按报告的 section 列出该写什么、用哪张图、引用哪个数字。数字都是代码算出来的，引用时请对照表格文件，不要手改。

截止时间：Gradescope 显示 12/12 凌晨 12:15 关闭，也就是 12/11 周五晚上必须交，不接受迟交。

## 一句话的故事

King County 有约 4.5 万名 65 岁以上的老人英语不够好。Sound Generations 的站点在距离上离他们不远，但提供对应语言的站点很少，而且几乎全在西雅图市内。更麻烦的是，站点实际服务最多的语言（东非语言）在人口普查里根本没有单独的数字。

## 三个研究问题的答案（放进 Summary）

1. **哪些语言群体的老年人最需要英语帮助？** 亚太语言群体，30,314 人，占全部需求的 67.5%，在数量和比例上都最高。
2. **Sound Generations 的语言服务覆盖得如何？** 不均衡。48 个站点里只有 23 个能查到语言信息；西语和中文需求最大，但每个站点对应的人数也最多；语言匹配的站点 23 个里有 20 个在西雅图市内。
3. **宽泛的普查分类掩盖了什么？** 掩盖了很大的内部差异（同一大类里需求比例从 31% 到 59%），并且站点记录的 16 种语言里有 10 种在普查里只属于“其他”类别。

## RQ1：需求（表 `rq1_*`，图 fig01–fig05）

**总量（回应老师反馈第 5 条）**

- King County 65 岁以上共 320,899 人，其中 68,322 人（21.3%）在家说英语以外的语言。
- 44,882 人（误差 ±1,640）英语说得不到 "very well"，占全部老年人的 14.0%，占说其他语言的老年人的 65.7%。

**按语言大类（图 fig01）**

| 语言大类 | 需要帮助的人数 | 占全部需求 | 组内比例 |
|---|---|---|---|
| Asian and Pacific Island | 30,314 ± 1,261 | 67.5% | 74.3% ± 2.2 |
| Other Indo-European | 7,187 ± 654 | 16.0% | 48.2% ± 2.1 |
| Spanish | 4,572 ± 628 | 10.2% | 53.5% ± 6.5 |
| Other languages | 2,809 ± 527 | 6.3% | 68.6% ± 9.1 |

- 人数的排名是可靠的：任意两组之间的差距都超过了误差范围（表 `rq1_pairwise_need_tests`）。
- 比例的排名只有一部分可靠：亚太（74%）和 Other languages（69%）之间、Spanish 和 Other Indo-European 之间的差距都在误差范围内，不能说谁更高（表 `rq1_pairwise_rate_tests`）。
- 要区分“人数多”和“比例高”：Other languages 人数最少，但组内比例第二高。

**地理分布（图 fig02–fig05）**

- 需求很集中：495 个 tract 里，89 个就占了一半的需求（图 fig02，表 `rq1_concentration`）。
- 小群体更集中：Spanish 一半的需求在 23 个 tract，Other languages 在 17 个。
- fig03 是人数地图，四个语言组用同一个色标，可以直接比较大小。
- fig04 和 fig05 是比例地图（需要帮助的人占该 tract 全部老年人的百分比），老年人少于 100 人的 tract 标成灰色。这是老师反馈第 2 条要求的。

**必须写的可靠性说明（回应反馈第 3 条）**

- tract 级别的估计几乎都不可靠：按语言组分的 1,980 个 tract 估计里，CV 在 30% 以下的只有 13 个；四组合计后 495 个 tract 里也只有 16 个（表 `rq1_reliability`）。
- CV 缺失是因为估计值为 0，没法计算，不代表可靠。
- 所以地图只能用来看大致的区域格局，不能用来给单个 tract 排名。县级的数字是可靠的。

## RQ2：站点覆盖（表 `rq2_*`，图 fig06–fig08）

**数据来源（Dataset 和 Method 里要写清楚）**

- 老师没有提供 site list，我们从 Sound Generations 官网的 Community Dining 站点页手工整理了 48 个站点地址。
- 语言信息的来源分三种：4 个站点的语言在网页上有明确说明；19 个是根据网页写的社区或菜系推断的（比如 "Vietnamese meals" 记为 Vietnamese）；25 个没有任何语言信息。
- 47 个有地址的站点全部用 Census geocoder 转成了坐标。

**按语言对比（图 fig06，表 `rq2_coverage_detailed`）**

| 语言类别 | 需要帮助的人数（5 岁以上） | 站点数 | 每个站点对应人数 |
|---|---|---|---|
| Spanish | 61,573 | 3 | 20,524 |
| Chinese | 47,733 | 2 | 23,867 |
| Other Asian and Pacific Island | 25,302 | 4 | 6,326 |
| Vietnamese | 24,413 | 2 | 12,207 |
| Other Indo-European | 20,687 | 1 | 20,687 |
| Russian, Polish, or other Slavic | 20,129 | 2 | 10,065 |
| Other and unspecified | 17,789 | 8 | 2,224 |
| Korean | 11,820 | 3 | 3,940 |
| Tagalog | 9,304 | 1 | 9,304 |
| Arabic | 3,901 | 0 | — |
| French, Haitian, or Cajun | 2,198 | 0 | — |
| German or other West Germanic | 1,118 | 0 | — |

- 需求最大的两类（Spanish 和 Chinese）每个站点对应的人数最多，是 Other and unspecified 的约 10 倍。
- Other and unspecified（主要是东非语言）只占需求的 7.2%，却占了语言站点的 30.8%。
- Arabic、French、German 三类没有查到对应站点。
- 表里还有按每周供餐天数算的版本（`need_per_site_day`），结论相同。这是回应 proposal 反馈里“站点规模不同”的问题，但供餐天数只是粗略指标。

**按距离（图 fig07、fig08，表 `rq2_distance_summary`）**

这是最有说服力的一组结果。

| | 到最近站点的中位距离 | 5 公里内的需求占比 | 10 公里内的需求占比 |
|---|---|---|---|
| 任意站点（全部需求） | 3.2 km | 64.5% | 91.5% |
| Other languages | 4.3 km | 53.7% | 70.0% |
| Asian and Pacific Island | 6.5 km | 42.0% | 69.0% |
| Other Indo-European | 11.9 km | 17.6% | 39.1% |
| Spanish | 12.5 km | 19.6% | 41.2% |

- 如果不看语言，站点离需求很近：91.5% 的需求在 10 公里内有站点。
- 如果要求语言匹配，情况完全不同：西语老年人到最近的西语站点中位距离是 12.5 公里，只有五分之一住在 5 公里内。
- 原因在 fig07 上能直接看到：23 个有语言信息的站点里 20 个在西雅图市内，3 个西语站点全在西雅图，而东边（Bellevue 一带）和南边有大片需求没有语言匹配的站点。
- 距离是直线距离，从 tract 内部的一个点量到站点，不是实际路程。

**这一节不能写的话（回应反馈第 4 条）**

- 不能写“某语言没有服务”。只能写“没有查到记录”。25 个没有语言信息的站点很可能也在服务非英语老人。
- 不能把站点数等同于服务能力。
- 5 岁以上的需求人数不是老年人的需求人数（见 RQ3）。

## RQ3：分类掩盖了什么（表 `rq3_*`，图 fig09、fig10）

**先写清楚年龄限制（回应反馈第 1 条）**

C16001 的 12 个细分语言是 5 岁以上全部人口的数据，不是老年人的数据。这一节的所有数字描述的是整个语言社区，不能说成是老年人的情况。普查没有“按细分语言的老年人”这个数字，这本身就是发现之一。

**大类内部的差异（图 fig09，表 `rq3_broad_group_spread`）**

- 亚太大类里，Vietnamese 有 59.1% 的人需要帮助，Other Asian and Pacific Island 只有 30.7%，相差 28 个百分点。
- Other Indo-European 大类里，Russian/Polish/Slavic 是 41.7%，German 是 10.9%，相差 31 个百分点。
- 亚太大类里 Chinese 占需求的 40.3%，Vietnamese 占 20.6%，Korean 占 10.0%，Tagalog 占 7.8%。
- 所以“亚太语言 74%”这一个数字，背后是需求差别很大的几个社区。

**站点语言在普查里的可见性（图 fig10，表 `rq3_site_language_visibility`）**

- 站点记录了 16 种语言。只有 5 种（Spanish、Korean、Chinese、Vietnamese、Tagalog）在普查里有自己的类别，Russian 在一个合并类别的名称里。
- 其余 10 种只存在于“其他”类别里：Amharic、Tigrinya、Oromo、Somali、Hmong、Japanese、Lao、Nepali、Tongan、Ukrainian。
- 站点数最多的两种语言（Amharic 和 Tigrinya，各 4 个站点）都没有普查数字。
- 这是连接 RQ2 和 RQ3 的核心论点：Sound Generations 实际服务最多的社区，恰好是普查数据看不见的社区，所以没法用普查数据判断这些服务够不够。

## Access barrier 扩展：听力困难（待补）

代码已经写好并通过测试，但数据还没下载，因为 Census API 需要一个 key。拿到 key 之后运行 `data_cleaning.py`、`analysis.py`、`visualizations.py`，会多出表 `barrier_overlap_summary` 和图 `fig11_barrier_overlap`，内容是语言需求和听力困难在哪些 tract 重叠。数据出来前这一节先不要写。

## Impact and Limitations 要写的点

- **估计值不等于实际需求**（proposal 反馈第 1 条）：ACS 数的是自己报告英语不够好的人，不是实际来求助的人。有人需要帮助但不会来，也有人有家人翻译。
- **抽样误差**：县级可靠，tract 级不可靠，见 RQ1。
- **站点表的局限**：手工整理、只有 Community Dining 一个项目、语言大多是推断的、只反映 2026 年 12 月网页的内容。
- **年龄不匹配**：细分语言没有老年人的数字。
- **距离是直线距离**，没考虑交通。Sound Generations 有接送服务（Hyde Shuttle），实际可达性可能更好。
- **谁受益**：Sound Generations 可以用来考虑在东边和南边增加语言匹配的服务。
- **谁可能被忽略或受损**：小语种和被归入“其他”的社区在数字上不显眼，如果只按人数分配资源，他们会被排在后面。没有查到站点的语言不能被解读为“不需要”或“没有服务”。

## Challenge Goals 要写的点

- **Multiple Datasets**：五个来源合并使用。两张 ACS 表按语言类别合并；ACS 和 tract 边界按 GEOID 合并（495 个全部匹配）；站点表按语言映射到 ACS 类别；站点坐标和 tract 做空间距离计算；听力困难表按 GEOID 合并。
- **Messy Data**：ACS 的变量标签解析和负数缺失码；站点表是手工从网页整理的，语言字段要拆分、标准化、去重，并映射到 12 个普查类别；地址要 geocode；原网页有拼写和邮编错误。
- 和 proposal 相比的变化：site list 没有由合作方提供，改成自己整理；增加了距离分析和听力困难扩展。

## Testing 要写的点

- 三个测试文件共 29 个测试函数，全部通过：`test_data_cleaning.py`（10 个）、`test_analysis.py`（14 个）、`test_eda_stats.py`（5 个）。
- 测试方法：用手工构造的小数据，答案可以手算。比如构造一个 1,000 人的县，手算出需求 210 人、误差 11.18，再检查函数结果。
- 误差公式、显著性检验、加权中位数、距离计算（用 3-4-5 三角形）都有单独的测试。
- 真实数据上的检查：495 个 tract 全部匹配边界；47 个 geocode 的站点全部落在 King County；各语言组的需求加起来等于县总数 44,882。
- `flake8 src` 没有任何报错。

## 图的清单和建议的 caption

| 图 | 内容 | 放在哪 |
|---|---|---|
| fig01 | 四个语言大类的需求人数和组内比例，带误差线 | RQ1 |
| fig02 | 需求集中度曲线 | RQ1 |
| fig03 | 四个语言大类的需求人数地图，共用色标 | RQ1 |
| fig04 | 全部语言合计的人数地图和比例地图 | RQ1 |
| fig05 | 四个语言大类的比例地图，共用色标 | RQ1 或附录 |
| fig06 | 12 个语言类别的需求和站点数 | RQ2 |
| fig07 | 站点叠加在需求地图上 | RQ2 |
| fig08 | 到最近语言匹配站点的距离 | RQ2 |
| fig09 | 12 个细分语言的需求人数和比例 | RQ3 |
| fig10 | 站点语言在普查里的可见性 | RQ3 |
| fig11 | 语言需求和听力困难的重叠（待补） | 扩展 |

15 页放不下全部 11 张图。建议正文用 fig01、fig02、fig04、fig06、fig07、fig08、fig09、fig10，其余放附录。每张图都要有编号、标题、caption，并在正文里提到。

## 还需要你们自己补的内容

- Motivation：从 proposal 改，加上 Sound Generations 的背景。
- Work Plan Evaluation：原计划 35 小时，需要每个人报实际工时。
- Citations and Collaboration：数据来源的网址、用过的参考资料、AI 工具的使用情况按课程要求如实写。
- 旧文档里要改的错：数据链接要写 ACS 5-year（不是 1-year），表名是 `C16001`。
