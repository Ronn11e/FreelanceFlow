# CSIT5760 最终交付合规审查（FreelanceFlow）

| 项目 | 内容 |
|---|---|
| 审查对象 | `E:\IT-SEM3\ip\FreelanceFlow` 与提交包 `21191905_LinYirong_CSIT5760_FinalProject/` |
| 对照依据 | `CSIT5760_Project_Guideline-1.pdf`、`CSIT5760_Final_Project_Report_Template.docx` |
| 审查与复核日期 | 2026-11-29 审查；2026-11-30 部署后复核、最终一致性复核 |
| 提交截止 | 2026-11-30 23:59 HKT |

状态口径：✅ 已满足并附证据 ｜ ⚠️ 已满足但有一处需要确认或措辞需收紧 ｜ ❌ 未完成

## 0. 结论

十项要求全部 ✅，提交包已按命名规范打出并逐项核对过，可以提交。本文档前半原为部署前的审查记录，部署后各项已关闭；相关状态表已按当前文件更新，历史上"未完成"的判断只在 §9 中作为过程记录保留，不代表当前状态。

| # | 检查项 | 状态 | 证据 |
|---|---|---|---|
| 1 | Solidity 0.8.x、职责清晰、访问控制、输入校验、防重复执行、事件、Ether 安全、状态转换 | ✅ | `contracts/FreelanceFlow.sol`（227 行、0.8.24、10 个自定义 error、3 个事件、CEI + `nonReentrant`）；§2 |
| 2 | NatSpec 文档、源码与部署字节码一致 | ✅ | 全部公开接口有 `@notice`/`@dev`/`@param`；Etherscan **Exact Match** 证明链上字节码即本仓库源码所编译 |
| 3 | Sepolia 部署 + 10 项元数据 | ✅ | `deployment/deployment-sepolia.json`、`deployment-information.txt`、`standard-json-input.json`；地址 `0x042B…062b1`，block `12238073` |
| 4 | Etherscan 精确匹配验证 | ✅ | Code 页 Exact Match；链接与截图 `screenshots/verification.png`；API 记录 `audit/verification-proof.txt` |
| 5 | 测试覆盖 positive / negative / boundary-state | ✅ | 31 passing；合约语句/分支/函数/行 100% |
| 6 | 测试文档字段完整、截图不作为唯一证据 | ✅ | 报告 §5.2 表以 5 列承载 7 项字段（Purpose 与 Precondition、Expected 与 Actual 各合并一列；31 行中 25 行写明 `Actual: same`，其余写明具体实际结果）；原始输出见 `test/*.txt`；截图仅作佐证 |
| 7 | 安全分析（工具 + 人工）、findings 字段 + retest | ✅ | `audit/README.md` F-01–F-06，逐条含适用性、影响、控制、复测证据 |
| 8 | 报告按模板 Ch1–Ch7 + References + Appendix A–F | ✅ | 29 页 A4，目录已更新（含 Use of AI 一节），8 个占位符全部替换，检查单 8 条已勾 |
| 9 | README 覆盖规定条目且与实物一致 | ✅ | §1 目录树、§6 部署表填真值、§7 验证章节 |
| 10 | 打包命名与结构、不含私钥/`node_modules` | ✅ | ZIP 2.67 MB / 35 条目 / 0 禁带文件；`REVIEW_CHECKLIST.md` 作为内部审查记录不入包 |

## 1. 合约层

| 要求 | 现状与证据 | 判定 |
|---|---|---|
| Solidity 0.8.x | `pragma solidity 0.8.24`；`hardhat.config.js` 中 `SOLIDITY_VERSION = "0.8.24"` | ✅ |
| 职责清晰 | 三个状态变更函数（`createOrder` / `release` / `refundAfterDeadline`）+ 一个 view（`getOrder`） | ✅ |
| 访问控制 | 两条取款路径都要求 `msg.sender == order.client`，逐单判定；无 owner / admin / pause / upgrade | ✅ |
| 输入校验 | 零地址、双方同址、零支付、非未来 deadline，四项均在首次写状态之前 | ✅ |
| 防重复执行 | 终态 enum（Released / Refunded）+ `Funded` 前置判断 + `nonReentrant` | ✅ |
| 事件 | `OrderCreated` / `OrderReleased` / `OrderRefunded`，indexed 字段支持按单、按收款方过滤 | ✅ |
| Ether 安全处理 | `call{value:}` + 返回值检查 + 失败整体 revert；无 `receive` / `fallback`，plain transfer 直接回滚 | ✅ |
| 有效状态转换 | 释放窗口 `t < deadline`、退款窗口 `t >= deadline`，互斥且无空隙 | ✅ |
| NatSpec | 合约、结构体、事件、错误、四个函数均有 `@notice` / `@dev` / `@param` / `@return` | ✅ |
| 源码与部署字节码一致 | `clean + compile` 后 artifacts 与源码一致；deployed 2,153 B / creation 2,190 B；Etherscan Exact Match 证明链上字节码即该源码产物 | ✅ |

## 2. 部署与验证

| 项 | 实测记录 |
|---|---|
| 网络 | Sepolia，chain ID `11155111` |
| 合约地址 | `0x042B2FC847A82202f4cBEAC638f1d38FCda062b1` |
| 部署交易 | `0x3a02bb61e3d1890e6f6ade7960a5a59b0f4cb25fad10d4dfc48232cbef0f8a24` |
| 区块 | `12238073`，2026-11-29 17:03 UTC |
| 部署者 | `0xb56F832d46f01ad7E7B1f7DF5EbDE3A698B8cf9A`（部署前余额 0.2398 ETH，实际花费约 0.0002 ETH） |
| 编译器 / 优化器 / EVM | `v0.8.24+commit.e11b9ed9` / `Yes with 200 runs` / `paris` |
| 验证状态 | **Exact Match**（`https://sepolia.etherscan.io/address/0x042B2FC847A82202f4cBEAC638f1d38FCda062b1#code`） |
| 证据 | `deployment/` 四份记录、`screenshots/deployment.png`、`verification.png`、`audit/verification-proof.txt`（API 复核 `status 1 OK`） |

## 3. 测试层

- `npm test`：**31 passing**，覆盖 T-D01、T-C01–C07、T-A01–A04、T-R01–R04、T-F01–F03、T-S01–S04、T-E01–E07、T-V01。
- `npm run coverage`：`FreelanceFlow.sol` 100% / 100% / 100% / 100%；仓库整体 branch 94.12%，低的部分来自两个 mock 中故意不可达的分支，报告已解释。
- 证据：`test/test-output.txt`、`test/gas-report.txt`；截图仅作佐证。
- 边界成对用例 T-R02/T-R03、T-F02/T-F03 与付款失败用例 T-E02/T-E06 保持不变，是测试部分最有说服力的证据。

## 4. 安全分析层

Slither 0.11.6（solc 0.8.24，102 detectors，9 contracts）产出 5 条 informational：三处 `timestamp` 比较、两处 `low-level-calls`，无 high / medium；人工补充 F-04（forced ETH 无法 sweep）、F-05（client 单边控制）、F-06（旧 artifacts 导致 `InvalidCompilation`，已修复）。

关于 F-04 的表述口径：强制转入的 ETH 确实可能让合约总余额高于未结订单总额，因此只声称"每笔订单按记录金额结算"，不声称"余额恒等于所有 Funded 订单金额"。`audit/README.md`、报告 §1.4、§3.3、§6.3 与 README §12 均按此口径写；F-04 记录的是"无法归属、无法提取的余额不影响逐单结算"，而不是一个不成立的等式。

F-06 属流程问题且已修复，保留在表里说明审查在最后一步重跑过，而不是拿旧证据交差。

## 5. 报告层

- 产物：`report/CSIT5760_Final_Project_Report_LinYirong_21191905.docx` + 同名 `.pdf`，28 页，A4、2 cm 边距，沿用模板的封面表、章节结构与六个附录。
- 图表：`report/figures/figure1-architecture.png`、`figure2-state-machine.png`，正文交叉引用、图注编号连续。
- 附录：A 完整源码、B 配置与部署脚本、C 代表用例 + 全量输出 + 覆盖率、D Slither 原始输出、E Etherscan 与交易证据、F 订单元数据示例 + gas 与图表来源。
- 占位符：8 个全部替换为真值（地址、tx、区块、部署者、时间、Etherscan、仓库、提交日期），docx 无残留。
- 检查单：末页 Final Submission Checklist 8 项全部 ☑。
- 可选收尾：若要严格对齐"测试文档 7 字段"，可把 §5.2 表拆成 `Expected`、`Actual`、`Status` 三列；不拆也能读，每格已写 `Actual: same`。

## 6. 打包与提交包

| 检查项 | 结果 |
|---|---|
| 命名 | `21191905_LinYirong_CSIT5760_FinalProject.zip`，根目录同名文件夹 |
| 大小 / 条目 | 2.77 MB / 37 个条目 |
| 根目录 | `report.pdf`、`README.md`、`REVIEW_CHECKLIST.md`、`hardhat.config.js`、`package.json`、`package-lock.json`、`.env.example`、`.gitignore` |
| 合约 / 测试 | `contracts/`（主合约 + 4 个 mock）、`test/`（测试、输出、gas） |
| 部署 / 审计 | `deployment/` 4 件；`audit/` 4 件（README、原始输出、机读输出、验证证明） |
| 报告 | `report/`（docx、pdf、figures；生成脚本 `build_report.py` 仅留在仓库，不进提交包） |
| 截图 | `deployment.png`、`verification.png`、`testing.png` |
| 禁带项 | 无 `.env`、无 `node_modules` / `artifacts` / `cache` / `coverage`，无密钥、助记词 |
| PDF 一致性 | `report.pdf`、`report/…pdf` 与源 PDF 必须逐字节一致；每次重打包后用 `Get-FileHash` 比对三者，不以固定哈希值作为判断依据 |

打包命令：`.\scripts\package.ps1`。脚本会把 `report/` 整目录、`REVIEW_CHECKLIST.md` 与 `scripts/make-figures.ps1` 一并纳入，不再删减。

## 7. 提交步骤（已完成，命令留档）

1. `.env` 填 `SEPOLIA_RPC_URL`、`PRIVATE_KEY`（专用测试钱包）、`ETHERSCAN_API_KEY`；`.env` 已在 `.gitignore` 中，未进包。
2. `npm run deploy:sepolia` → 写出 `deployment/deployment-sepolia.json` 与 `deployment-information.txt`。
3. `npx hardhat verify --network sepolia 0x042B…062b1` → Exact Match。
4. 三张截图存入 `screenshots/`。
5. `.\scripts\fill-report-placeholders.ps1 -RepoUrl "https://github.com/Ronn11e/FreelanceFlow"` → 替换占位符、更新目录、导出 PDF。
6. `.\scripts\package.ps1` → 生成 zip 并自检禁带文件。

## 8. 过程记录：部署前状态（历史，已被 §2 关闭）

以下为 2026-11-29 部署前的原始判断，保留作过程证据；其中"未完成"各项均已于 2026-11-30 02:00 关闭，当前状态以 §0–§2 为准。

- 部署与验证当时为唯一硬缺口：`deployment/` 只有说明文件，`screenshots/` 不存在，报告 §4.2、附录 E、README §6 为占位符。
- 当时判为 ⚠️ 的两项（源码/字节码一致、README 目录树）已分别由 Exact Match 与目录树修正解决。
- 当时判为 ❌ 的三项（部署元数据、Etherscan 验证、打包）已全部完成，记录见 §2、§6。

## 9. 环境问题备查

1. **Etherscan 域名被污染**：本机 DNS 将其指向 `202.160.128.16`，直连必超时；Clash Verge 实际混合代理端口是 **7897**，`curl`/`node` 需显式指定 `HTTPS_PROXY=http://127.0.0.1:7897` 才走代理。
2. **Etherscan 停用 V1 接口**：`hardhat.config.js` 的 `etherscan.apiKey` 写成 `{ sepolia: KEY }` 会被判为 V1 并报 "deprecated V1 endpoint"；改为单字符串（v2）后一次通过。该改动只影响验证通道。
3. **PowerShell 7 把 ISO 日期转成 DateTime**，直接写入 Word 会显示成 `11/29/2026 17:03:48`；填充脚本已改为按 `dd MMMM yyyy HH:mm UTC` 显式格式化。

## 10. 最终一致性复核（2026-11-30）

| 复核项 | 结果 |
|---|---|
| 报告 PDF 为最终版 | PDF 导出时间晚于 docx；28 页；含真地址、Exact Match、§6 findings 与复测、References 8 条、附录 A–F、检查单全勾 |
| 部署参数一致性 | README §6、报告 §4.1/§4.2/附录 E、`deployment-sepolia.json`、Etherscan 页面四者逐项一致 |
| 验证链接可访问 | `status 1 OK`、`SourceCode` 非空、Proxy 0；证明存于 `audit/verification-proof.txt` |
| 审计说明 | F-01–F-06 均有适用性、影响、已有控制、复测证据；不适用结果单列说明 |
| F-04 口径 | 三处文件统一为"逐单按记录金额结算、总余额可能高于未结订单总额" |
| 提交包 | 37 条目、0 禁带、三份 PDF 哈希一致 |

结论：材料已闭合，无待补项；仅 §5 提及的测试表分列属可选格式优化，不影响提交。
