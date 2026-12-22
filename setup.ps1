# 한 번만 실행하는 설치 스크립트: GitHub 연결 + 매주 자동 실행 등록 + 첫 수집 시작
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Root = $PSScriptRoot
Set-Location $Root
$Remote = "https://github.com/taejuncheon-tech/sns-trend-archive.git"

Write-Host "1/4 git 저장소 준비..."
if (-not (Test-Path "$Root\.git")) { git init | Out-Null }
git branch -M main
if (-not (git config user.name))  { git config user.name "taejuncheon-tech" }
if (-not (git config user.email)) { git config user.email "taejuncheon-tech@users.noreply.github.com" }
git add .
git commit -m "init" 2>$null | Out-Null
if (-not (git remote)) { git remote add origin $Remote }

Write-Host "2/4 GitHub에 올리기 (브라우저 로그인 창이 뜨면 로그인해 주세요)..."
git push -u origin main
if ($LASTEXITCODE -ne 0) { throw "GitHub 업로드 실패. 로그인 후 이 스크립트를 다시 실행하세요." }

Write-Host "3/4 매주 월요일 10시 자동 실행 등록..."
& "$Root\scripts\register_task.ps1"

Write-Host "4/4 첫 수집을 백그라운드로 시작합니다 (10~30분)..."
Start-ScheduledTask -TaskName "SNS Trend Weekly"

Write-Host ""
Write-Host "설치 완료! 이 창은 닫아도 됩니다."
Write-Host "대시보드: https://taejuncheon-tech.github.io/sns-trend-archive/"
