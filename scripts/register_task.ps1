# 매주 월요일·목요일 오전 10시 자동 실행을 윈도우 작업 스케줄러에 등록합니다. (한 번만 실행)
# 실행: 이 폴더에서  powershell -ExecutionPolicy Bypass -File scripts\register_task.ps1
$Root = Split-Path -Parent $PSScriptRoot
$Script = Join-Path $Root "scripts\run_weekly.ps1"

$Action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`"" `
    -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Thursday -At 10:00
# StartWhenAvailable: 10시에 PC가 꺼져 있었으면 다음에 켜질 때 바로 실행
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)

Register-ScheduledTask -TaskName "SNS Trend Weekly" -Action $Action -Trigger $Trigger `
    -Settings $Settings -Description "SNS 트렌드 아카이브 자동 수집 (월: 지난주 최종, 목: 이번 주 중간)" -Force | Out-Null

Write-Host "등록 완료: 매주 월요일·목요일 10:00 (꺼져 있었으면 켜질 때 실행)"
Write-Host "확인: 작업 스케줄러 > 작업 스케줄러 라이브러리 > 'SNS Trend Weekly'"
