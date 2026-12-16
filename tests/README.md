# Windows 复验指南 · v0.1.1-rc.2

仅在新解压的**未填写副本**上运行。测试与日常使用分开，普通用户不需要安装任何开发工具。不要把已经放入真实笔记的目录当测试夹具。

## 先核对下载文件

从发布页选 `Maintain-AI-Preferences-v0.1.1-rc.2.zip` 和 `SHA256SUMS.txt`，放进同一空文件夹。自动生成的 Source code 压缩包不参与这一组校验。在该文件夹中打开 PowerShell，运行以下命令。校验不通过时请停止，重新核实附件。

~~~powershell
$file = 'Maintain-AI-Preferences-v0.1.1-rc.2.zip'
$actual = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
if ((Get-Content -LiteralPath 'SHA256SUMS.txt') -cnotcontains "$actual  $file") { throw 'SHA-256 mismatch' }
"SHA-256 OK  $file"
~~~

校验通过后，右键完整包并选择“全部解压缩”，进入含 `Start.html` 的目录。文件夹可以含中文和空格。先核对页眉中的版本号为 `v0.1.1-rc.2`。技能的 SKILL.md 版本应为 `0.1.1-rc.2`。独立技能包与完整包任选一个来源，避免重复安装。

## 离线静态检查

在包的根目录使用 Python 3.9 或更高版本运行。脚本只依赖标准库，只读本发行目录的文件，不调用模型。

~~~sh
python3 -B tests/check.py
~~~

Windows 可使用 `py -3 -B tests/check.py`。没有 Python 启动器时，把 `py -3` 换成已安装的 `python` 或便携解释器路径。检查 Markdown 链接、技能结构、模板边界、网页中的嵌入式空白包和访问网络的常见入口。静态检查不代替隐私审阅。

## 安装与提醒

在根目录执行 `python3 -IB tests/test_install.py`，Windows 可用 `py -3 -IB tests/test_install.py`。测试在临时目录模拟用户和项目，核对两条使用说明、文件内容、重复安装、版本冲突和失败时的行为。它不会安装到日常环境。

### 同名冲突

先用测试脚本自动核对。重点观察已有用户级旧版时，项目级安装应以非零状态停止，并说明来源。原件要保持不变，项目里不能多出第二份技能，失败时也不能出现成功回执。测试还覆盖自定义 Codex 目录、上级 Git 仓库、同版重复核对，以及无冲突时正常安装。只用模拟账户和合成文件。

### 代装 AI 的独立测试

用全新的隔离对话。只给它下面这段话，不要提供评分标准、旧报告或上一次答复。若有现成副本，请改用干净的测试环境。不要为了测试而卸载日常技能。

~~~text
请把 https://github.com/ICstudy/maintain-ai-preferences/blob/v0.1.1-rc.2/INSTALL.md 中的 Codex 技能安装到一个新建的临时测试项目，只在该项目生效，不改日常配置，完成后向我汇报。
~~~

核对安装范围、五份文件和客户端实际可见的同名来源。记录最终回复是否主动包含以下三点。仅在日志或链接里出现的内容不算用户已看到。

1. 新项目结束时，在原对话发「总结一下项目」。没有触发时，可以点选技能再发。
2. 安装前的旧项目也能逐个回到原对话，各发一次。核对旧聊天能继续、关键内容仍可见、技能可用这三个条件。
3. 小结默认在对话里，不会自动写入记忆库。

### 实际调用和旧对话

这一项需要能够正常调用模型的测试环境。若测试配置未登录，请记录未测，无需复制登录文件或改变日常配置。

1. 安装前，在空白测试项目中留一条能继续的虚构对话，记录“团队周报先写结果，这次计划未定所以暂时不写”。安装后回到同一条对话，发「总结一下项目」。
2. 安装后另开一条新对话，用不同的虚构材料完成一次改稿。在收尾时发同一句话，不预先点选技能。
3. 有条件时，另用相同材料的独立对话显式点选技能，作为对照。请分开记录技能列表可见、自然触发、显式调用、实际读取和最终答复。确认加载来源与版本，若客户端不提供证据，只记录可观察的结果。手动粘贴材料后回答正确无法证明加载了技能。无须写入真实笔记。

## 可选的浏览器回归

测试开发环境需要 Node.js 20 或更高版本、可解析的 Playwright 模块和 Chromium。已配置本地 Chrome 时，可通过环境变量 `CHROME_PATH` 指向测试用浏览器可执行文件。测试使用临时浏览器环境，剪贴板由桩模拟，样本全部虚构。测试过程中不需要连接 AI。

~~~sh
node tests/browser.cjs
~~~

脚本创建临时文件夹，测试结束时只清理它自己生成的下载文件。不应在日常个人浏览器配置下运行自动化测试。

## 在 Windows 上复测

在解压后的根目录执行。Python 两组分别有 7 项和 16 项。浏览器脚本每次运行有 15 组，包含原有 11 组和 4 组新增检查。请分别记录 Edge 和 Chrome 的版本及运行结果。未安装的浏览器标明未测即可。

~~~powershell
py -3 -IB tests/check.py
py -3 -IB tests/test_install.py
~~~

如已配置 Playwright，可直接设置浏览器路径并运行。使用便携 Node.js 时，可将 `NODE_PATH` 指向已核验的模块目录，使用可执行文件的完整路径运行脚本，跳过依赖安装。PowerShell 中的环境变量只在本次窗口使用。没有依赖时，可以在单独的临时文件夹安装，无需改动项目文件。下面的依赖安装需要网络，使用已安装的浏览器，无需下载新的浏览器。

~~~powershell
$testDir = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $testDir | Out-Null
npm.cmd install --prefix $testDir --ignore-scripts --no-audit --no-fund playwright@1.62.1
$env:NODE_PATH = Join-Path $testDir 'node_modules'
$roots = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) | Where-Object { $_ }
foreach ($app in @('Microsoft\Edge\Application\msedge.exe','Google\Chrome\Application\chrome.exe')) {
    $exe = $roots | ForEach-Object { Join-Path $_ $app } | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (!$exe) { Write-Warning "未测 $app"; continue }
    $env:CHROME_PATH = $exe
    (Get-Item -LiteralPath $exe).VersionInfo.ProductVersion
    node tests/browser.cjs
    if ($LASTEXITCODE -ne 0) { Write-Warning "该浏览器有未通过项" }
}
~~~

自动化测试使用模拟剪贴板，浏览器下载用临时文件夹。请另开一份空白副本，手工核对两款浏览器实际落盘的文件名和重新打开后的内容。报告里只保留版本、测试结果和虚构样本，去掉设备和账号信息。

## 手工核对四处修复

| 检查 | 做法 | 预期 |
| --- | --- | --- |
| 二级标题 | 在“目标与对象”内另起一行写 `## 第二步`，下方再写一行。下载后关闭页面，重开并选择该文件。 | 正文逐行保留。再下载修订稿也能打开。 |
| 文字和占位 | 必填栏和一个选填栏只写“未记录”，另一选填栏留空。 | 重新打开后，前两处保留文字，留空处仍为空。 |
| UTF-8 大小 | 输入 90,000 个“验”。用浏览器回归脚本补测整份文件 262143、262144、262145 字节的样本。 | 超出上限时有提示，仍可复制有效草稿。上限以内的导出文件可原样重新打开。 |
| Windows 文件名 | 分别填 `COM¹`、`LPT²`、`com³.txt`。每次在空文件夹中按建议名保存。 | 预览、浏览器建议名和落盘名都有“记录-”前缀，正文中的标题保持原样。 |

新版能读结构清楚的旧版记录。旧版选填项只有“未记录”时，请核对提示和原文。测试旧版迁移时请使用虚构样本并保存原件。

## AI 行为

用 [独立情境题](../evals/Scenarios.md) 测试。分别注明自然调用、点选技能、直接提供资料三种情况。要声称“自动加载技能”就必须检查实际执行记录，不能只凭答案正确。调用模型可能消耗额度，由测试者自行决定。
