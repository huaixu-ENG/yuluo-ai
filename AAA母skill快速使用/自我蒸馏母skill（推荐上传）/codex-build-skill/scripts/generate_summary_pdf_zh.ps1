param(
    [string]$OutputPath = (Join-Path $PSScriptRoot "..\generated\self-distillation-summary.zh-CN.pdf")
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Get-BrowserPath {
    $candidates = @(
        "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "C:\Program Files\Google\Chrome\Application\chrome.exe",
        "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    )

    foreach ($path in $candidates) {
        if (Test-Path $path) {
            return $path
        }
    }

    throw "No supported browser found for PDF rendering."
}

$outputFile = [System.IO.Path]::GetFullPath($OutputPath)
$outputDir = [System.IO.Path]::GetDirectoryName($outputFile)
[System.IO.Directory]::CreateDirectory($outputDir) | Out-Null

$htmlPath = [System.IO.Path]::Combine($outputDir, "self-distillation-summary.zh-CN.html")
$browser = Get-BrowserPath

$html = @'
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>Self Distillation 中文摘要</title>
  <style>
    @page {
      size: A4;
      margin: 9mm;
    }

    * {
      box-sizing: border-box;
    }

    html, body {
      margin: 0;
      padding: 0;
      background: #f4f7fb;
      color: #14212f;
      font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
    }

    body {
      font-size: 11.3px;
      line-height: 1.36;
    }

    .page {
      width: 100%;
      min-height: 100%;
      background: white;
      border: 1px solid #d7e0ea;
      padding: 18px 20px 14px;
    }

    .hero {
      background: linear-gradient(135deg, #eef5ff 0%, #f8fbff 100%);
      border: 1px solid #d7e6fb;
      border-radius: 12px;
      padding: 14px 16px 12px;
      margin-bottom: 12px;
    }

    .eyebrow {
      font-size: 10px;
      letter-spacing: 0.08em;
      color: #4f6b88;
      margin-bottom: 4px;
    }

    h1 {
      margin: 0 0 6px;
      font-size: 22px;
      line-height: 1.1;
      color: #17324f;
    }

    .subtitle {
      margin: 0;
      color: #415669;
      font-size: 11px;
    }

    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px 14px;
    }

    .section {
      break-inside: avoid;
    }

    .full {
      grid-column: 1 / -1;
    }

    h2 {
      margin: 0 0 6px;
      font-size: 12.2px;
      color: #1b4d7a;
      padding-bottom: 4px;
      border-bottom: 1px solid #dbe5ee;
    }

    p {
      margin: 0;
    }

    ul, ol {
      margin: 0;
      padding-left: 16px;
    }

    li {
      margin: 0 0 4px;
    }

    .note {
      color: #506274;
    }

    .box {
      background: #f8fafc;
      border: 1px solid #e3eaf1;
      border-radius: 10px;
      padding: 9px 10px;
    }

    .footer {
      margin-top: 10px;
      padding-top: 8px;
      border-top: 1px solid #e5e9ef;
      color: #617181;
      font-size: 10px;
    }
  </style>
</head>
<body>
  <div class="page">
    <div class="hero">
      <div class="eyebrow">基于仓库内容整理的单页摘要</div>
      <h1>Self Distillation</h1>
      <p class="subtitle">依据 README、SKILL.md、docs、scripts、assets、agents/openai.yaml 生成；只写仓库里能直接看出来的内容。</p>
    </div>

    <div class="grid">
      <section class="section">
        <h2>它是什么</h2>
        <p>这是一个“中文优先”的自我蒸馏技能包和脚本集合，用来把用户的回答、材料和校准结果整理成一个较高拟真度的“数字认知分身模型”。它还能继续把这个模型打包成可复用的子 skill，方便后续对话、辅助决策和持续更新。</p>
      </section>

      <section class="section">
        <h2>适合谁用</h2>
        <p>主要面向想把自己的思考方式、价值取向和行为偏好沉淀成“数字认知代理”的用户，尤其适合希望拿它做镜像对话、创作协作、决策复盘的人。</p>
      </section>

      <section class="section full">
        <h2>它能做什么</h2>
        <div class="box">
          <ul>
            <li>分阶段做信息采集、问答、材料审阅和矛盾校准。</li>
            <li>根据题库、答案和证据，生成 persona model。</li>
            <li>输出镜像报告、agent kernel、memory snapshot。</li>
            <li>生成 3 到 7 个个性化的微校准问题。</li>
            <li>生成中英文 launch sheet 和用户说明。</li>
            <li>构建子 avatar skill 目录，并打包成 <code>skill.zip</code>。</li>
            <li>支持根据新材料生成 refresh patch，并通过母 skill / 外部工作流重新打包新版子 skill。</li>
          </ul>
        </div>
      </section>

      <section class="section">
        <h2>怎么工作的</h2>
        <div class="box">
          <ul>
            <li><strong>入口</strong>：仓库把 <code>SKILL.md</code> 作为单入口父 skill。</li>
            <li><strong>输入</strong>：题库、回答 JSON、证据 JSON、刷新 patch JSON。</li>
            <li><strong>蒸馏核心</strong>：<code>build_persona_model.py</code> → <code>generate_report.py</code> → <code>build_agent_kernel.py</code>。</li>
            <li><strong>分身导出</strong>：再生成 memory、微校准题、launch docs、child skill 与压缩包。</li>
            <li><strong>数据流</strong>：输入材料 → persona → report/kernel/memory → child skill 目录 → <code>skill.zip</code>。</li>
            <li><strong>刷新流</strong>：已有 child skill + patch → 新的 memory/kernel/report/launch sheets → 重新打包后的新 zip。</li>
          </ul>
        </div>
      </section>

      <section class="section">
        <h2>怎么运行</h2>
        <div class="box">
          <ol>
            <li>先安装 Python <strong>3.10+</strong>。核心 Python 脚本当前只依赖标准库。</li>
            <li>先跑环境自检：<code>python scripts/check_environment.py</code></li>
            <li>再跑演示流程：<code>python scripts/run_demo_pipeline.py --skill-root . --out-dir ./out/demo</code></li>
            <li>查看输出目录，里面会有 persona、report、child-skill 和 <code>child-dist/skill.zip</code>；如果已有 persona，也可以再运行 <code>scripts/forge_avatar_bundle.py</code> 做一次性导出。</li>
          </ol>
        </div>
      </section>

      <section class="section full">
        <h2>仓库里没看到的内容</h2>
        <div class="box note">
          <ul>
            <li>独立的 Web 页面、后端服务或数据库。</li>
            <li>自动化 CI 或跨平台测试矩阵。</li>
            <li>正式部署、上线或托管说明。</li>
          </ul>
        </div>
      </section>
    </div>

    <div class="footer">说明：从仓库证据看，它更像“技能包 + 导出流水线”，而不是一个已经搭好的在线应用。</div>
  </div>
</body>
</html>
'@

[System.IO.File]::WriteAllText($htmlPath, $html, [System.Text.Encoding]::UTF8)

$htmlUri = [System.Uri]::new($htmlPath).AbsoluteUri
$arguments = @(
    "--headless",
    "--disable-gpu",
    "--print-to-pdf=$outputFile",
    "--print-to-pdf-no-header",
    $htmlUri
)

$process = Start-Process -FilePath $browser -ArgumentList $arguments -Wait -PassThru -NoNewWindow
if ($process.ExitCode -ne 0) {
    throw "Browser PDF rendering failed with exit code $($process.ExitCode)."
}

if (-not (Test-Path $outputFile)) {
    throw "PDF was not generated: $outputFile"
}

Write-Output $outputFile
