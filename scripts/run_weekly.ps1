# 주간 SNS 트렌드 수집 — 작업 스케줄러가 매주 월요일 10시에 실행합니다.
# 수동 실행: 이 폴더에서  powershell -ExecutionPolicy Bypass -File scripts\run_weekly.ps1
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
New-Item -ItemType Directory -Force -Path "$Root\data\logs" | Out-Null
$Stamp = Get-Date -Format "yyyy-MM-dd_HHmm"
$RunLog = "$Root\data\logs\run_$Stamp.txt"
Start-Transcript -Path $RunLog -Append | Out-Null

try {
    # claude 실행 파일 찾기 (PATH에 없으면 기본 설치 위치)
    $Claude = (Get-Command claude -ErrorAction SilentlyContinue).Source
    if (-not $Claude) { $Claude = "$env:USERPROFILE\.local\bin\claude.exe" }
    if (-not (Test-Path $Claude)) { throw "claude 실행 파일을 찾지 못했습니다. README의 설치 단계를 확인하세요." }

    $Prompt = "CLAUDE.md의 '주간 수집 절차'를 처음부터 끝까지 수행해. 오늘은 $(Get-Date -Format 'yyyy-MM-dd dddd')이야. 질문하지 말고 끝까지 진행하고, 마지막에 국가별 개수만 짧게 보고해."
    $Allowed = "WebSearch,WebFetch,Read,Write,Edit,Glob,Grep,Bash(python scripts/merge_week.py:*),Bash(py scripts/merge_week.py:*),Bash(python scripts/youtube_shorts.py:*),Bash(py scripts/youtube_shorts.py:*),Bash(python scripts/tiktok_cc.py:*),Bash(py scripts/tiktok_cc.py:*),Bash(python scripts/reels_watch.py:*),Bash(py scripts/reels_watch.py:*)"

    # GitHub(웹에서 고친 디자인·영상 체크 등)을 기준으로 맞추기
    # 중간에 꼬인 상태가 있어도 정리하고 시작한다
    cmd /c "git rebase --abort >nul 2>&1"
    cmd /c "git merge --abort >nul 2>&1"
    git fetch origin
    git reset --hard origin/main

    Write-Host "== Claude Code 수집 시작: $(Get-Date)"
    & $Claude -p $Prompt --allowedTools $Allowed
    if ($LASTEXITCODE -ne 0) { throw "Claude Code가 오류 코드 $LASTEXITCODE 로 끝났습니다." }

    # 데이터가 바뀌었으면 GitHub에 올리기
    $Changes = git status --porcelain
    if ($Changes) {
        git add -A
        git commit -m "트렌드 업데이트 $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
        git push origin main
        if ($LASTEXITCODE -ne 0) {
            # 그사이 웹에서 바뀐 게 있으면 받아서 다시 올리기
            git fetch origin
            git rebase origin/main
            if ($LASTEXITCODE -ne 0) { cmd /c "git rebase --abort >nul 2>&1"; throw "GitHub 올리기 충돌. 데이터는 PC에 남아 있습니다." }
            git push origin main
            if ($LASTEXITCODE -ne 0) { throw "GitHub 올리기 실패" }
        }
        Write-Host "== GitHub에 게시 완료"
    } else {
        Write-Host "== 바뀐 데이터가 없어 게시하지 않았습니다."
    }
}
catch {
    Write-Host "!! 실패: $_"
    exit 1
}
finally {
    Stop-Transcript | Out-Null
}
