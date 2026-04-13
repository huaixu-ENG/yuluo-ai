param(
    [string]$OutputPath = (Join-Path $PSScriptRoot "..\generated\self-distillation-summary.pdf")
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$InvariantCulture = [System.Globalization.CultureInfo]::InvariantCulture

function Format-Number {
    param([double]$Value)
    return $Value.ToString("0.##", $script:InvariantCulture)
}

function Escape-PdfText {
    param([string]$Text)
    if ($null -eq $Text) {
        return ""
    }

    return $Text.Replace("\", "\\").Replace("(", "\(").Replace(")", "\)")
}

function Add-Text {
    param(
        [System.Collections.Generic.List[string]]$Ops,
        [double]$X,
        [double]$Y,
        [string]$Font,
        [double]$Size,
        [string]$Text,
        [string]$Color = "0 0 0"
    )

    $escaped = Escape-PdfText $Text
    $Ops.Add(
        "BT $Color rg /$Font $(Format-Number $Size) Tf 1 0 0 1 $(Format-Number $X) $(Format-Number $Y) Tm ($escaped) Tj ET"
    )
}

function Add-FilledRect {
    param(
        [System.Collections.Generic.List[string]]$Ops,
        [double]$X,
        [double]$Y,
        [double]$Width,
        [double]$Height,
        [string]$Color
    )

    $Ops.Add(
        "q $Color rg $(Format-Number $X) $(Format-Number $Y) $(Format-Number $Width) $(Format-Number $Height) re f Q"
    )
}

function Add-Line {
    param(
        [System.Collections.Generic.List[string]]$Ops,
        [double]$X1,
        [double]$Y1,
        [double]$X2,
        [double]$Y2,
        [string]$Color = "0.82 0.86 0.92",
        [double]$Width = 0.8
    )

    $Ops.Add(
        "q $Color RG $(Format-Number $Width) w $(Format-Number $X1) $(Format-Number $Y1) m $(Format-Number $X2) $(Format-Number $Y2) l S Q"
    )
}

$outputFile = [System.IO.Path]::GetFullPath($OutputPath)
$outputDir = [System.IO.Path]::GetDirectoryName($outputFile)
if (-not [string]::IsNullOrWhiteSpace($outputDir)) {
    [System.IO.Directory]::CreateDirectory($outputDir) | Out-Null
}

$ops = [System.Collections.Generic.List[string]]::new()

Add-FilledRect $ops 0 752 595 90 "0.95 0.97 1"
Add-Line $ops 0 752 595 752 "0.82 0.88 0.95" 1.2

Add-Text $ops 42 802 "F2" 23 "SELF DISTILLATION" "0.13 0.23 0.37"
Add-Text $ops 42 780 "F1" 11 "One-page repo summary built from README, SKILL.md, docs, scripts, assets, and agents/openai.yaml." "0.28 0.34 0.42"
Add-Text $ops 42 764 "F1" 10.2 "This summary only states behaviors and structure supported by the repository itself." "0.28 0.34 0.42"

Add-Text $ops 42 724 "F2" 11.6 "WHAT IT IS" "0.13 0.26 0.45"
Add-Line $ops 42 718 553 718
Add-Text $ops 42 700 "F1" 10.3 "Self Distillation is a Chinese-first skill and Python script set for building a user's digital cognitive proxy model" "0.08 0.08 0.08"
Add-Text $ops 42 686 "F1" 10.3 "and packaging it as a reusable child avatar skill." "0.08 0.08 0.08"

Add-Text $ops 42 654 "F2" 11.6 "WHO IT IS FOR" "0.13 0.26 0.45"
Add-Line $ops 42 648 553 648
Add-Text $ops 42 630 "F1" 10.3 "Primary persona: a user who wants a high-fidelity but partial digital cognitive proxy for mirror" "0.08 0.08 0.08"
Add-Text $ops 42 616 "F1" 10.3 "chat, decision review, and creative copiloting." "0.08 0.08 0.08"

Add-Text $ops 42 584 "F2" 11.6 "WHAT IT DOES" "0.13 0.26 0.45"
Add-Line $ops 42 578 553 578
Add-Text $ops 42 560 "F1" 10.1 "- Guides staged intake, questioning, evidence review, and contradiction calibration." "0.08 0.08 0.08"
Add-Text $ops 42 546 "F1" 10.1 "- Builds a persona model from answers, evidence, and the question bank." "0.08 0.08 0.08"
Add-Text $ops 42 532 "F1" 10.1 "- Generates a mirror report, agent kernel, and memory snapshot." "0.08 0.08 0.08"
Add-Text $ops 42 518 "F1" 10.1 "- Produces 3-7 personalized micro calibration questions." "0.08 0.08 0.08"
Add-Text $ops 42 504 "F1" 10.1 "- Creates Chinese and English launch sheets and user guides." "0.08 0.08 0.08"
Add-Text $ops 42 490 "F1" 10.1 "- Builds a child avatar skill directory and packages skill.zip." "0.08 0.08 0.08"
Add-Text $ops 42 476 "F1" 10.1 "- Creates refresh patches and rebuilds updated child bundles through the parent workflow." "0.08 0.08 0.08"

Add-Text $ops 42 442 "F2" 11.6 "HOW IT WORKS" "0.13 0.26 0.45"
Add-Line $ops 42 436 553 436
Add-Text $ops 42 418 "F1" 10.1 "Single-entry parent skill: SKILL.md defines modes and workflow." "0.08 0.08 0.08"
Add-Text $ops 42 404 "F1" 10.1 "Inputs: question bank, answer JSON, evidence JSON, and refresh patch JSON." "0.08 0.08 0.08"
Add-Text $ops 42 390 "F1" 10.1 "Distill core: build_persona_model -> generate_report -> build_agent_kernel." "0.08 0.08 0.08"
Add-Text $ops 42 376 "F1" 10.1 "Avatar forge: memory + micro questions + launch docs + child skill packaging." "0.08 0.08 0.08"
Add-Text $ops 42 362 "F1" 10.1 "Flow: inputs -> persona -> report/kernel/memory -> child skill dir -> skill.zip." "0.08 0.08 0.08"
Add-Text $ops 42 348 "F1" 10.1 "Refresh flow: existing child skill + patch -> regenerated bundle + repackaged zip." "0.08 0.08 0.08"

Add-Text $ops 42 314 "F2" 11.6 "HOW TO RUN" "0.13 0.26 0.45"
Add-Line $ops 42 308 553 308
Add-Text $ops 42 290 "F1" 10.1 "1. Install Python 3.10+; core Python scripts currently use only the standard library." "0.08 0.08 0.08"
Add-Text $ops 42 276 "F1" 10.1 "2. Verify the setup: python scripts/check_environment.py" "0.08 0.08 0.08"
Add-Text $ops 42 262 "F1" 10.1 "3. Demo run: python scripts/run_demo_pipeline.py --skill-root . --out-dir ./out/demo" "0.08 0.08 0.08"
Add-Text $ops 42 248 "F1" 10.1 "4. Inspect ./out/demo for persona, report, child-skill, and child-dist/skill.zip." "0.08 0.08 0.08"
Add-Text $ops 57 234 "F1" 10.1 "5. One-shot export: run scripts/forge_avatar_bundle.py with --persona and --question-bank ./assets/question_bank.json." "0.08 0.08 0.08"

Add-Text $ops 42 198 "F2" 11.6 "NOT FOUND IN REPO" "0.13 0.26 0.45"
Add-Line $ops 42 192 553 192
Add-Text $ops 42 174 "F1" 10.1 "- A web server, database, or browser UI." "0.08 0.08 0.08"
Add-Text $ops 42 160 "F1" 10.1 "- Automated CI or a cross-platform test matrix." "0.08 0.08 0.08"
Add-Text $ops 42 146 "F1" 10.1 "- Production deployment or hosting instructions." "0.08 0.08 0.08"

Add-Line $ops 42 96 553 96 "0.9 0.9 0.9" 0.6
Add-Text $ops 42 78 "F1" 8.8 "Evidence note: repo shows a skill/package pipeline, not a separate hosted application stack." "0.4 0.4 0.4"

$content = ($ops -join "`n") + "`n"
$contentLength = [System.Text.Encoding]::ASCII.GetByteCount($content)

$objects = @(
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    "<< /Length $contentLength >>`nstream`n$content" + "endstream"
)

$sb = [System.Text.StringBuilder]::new()
[void]$sb.Append("%PDF-1.4`n")

$offsets = [System.Collections.Generic.List[int]]::new()
$offsets.Add(0)

for ($i = 0; $i -lt $objects.Count; $i++) {
    $offsets.Add([System.Text.Encoding]::ASCII.GetByteCount($sb.ToString()))
    [void]$sb.Append(($i + 1).ToString())
    [void]$sb.Append(" 0 obj`n")
    [void]$sb.Append($objects[$i])
    [void]$sb.Append("`nendobj`n")
}

$xrefOffset = [System.Text.Encoding]::ASCII.GetByteCount($sb.ToString())
[void]$sb.Append("xref`n")
[void]$sb.Append("0 ")
[void]$sb.Append(($objects.Count + 1).ToString())
[void]$sb.Append("`n")
[void]$sb.Append("0000000000 65535 f `n")

for ($i = 1; $i -lt $offsets.Count; $i++) {
    [void]$sb.Append(([string]::Format($InvariantCulture, "{0:0000000000} 00000 n `n", $offsets[$i])))
}

[void]$sb.Append("trailer << /Size ")
[void]$sb.Append(($objects.Count + 1).ToString())
[void]$sb.Append(" /Root 1 0 R >>`n")
[void]$sb.Append("startxref`n")
[void]$sb.Append($xrefOffset.ToString($InvariantCulture))
[void]$sb.Append("`n%%EOF")

[System.IO.File]::WriteAllText($outputFile, $sb.ToString(), [System.Text.Encoding]::ASCII)
Write-Output $outputFile
