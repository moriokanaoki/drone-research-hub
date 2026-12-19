$ErrorActionPreference='Stop'
$folder='C:/Program Files (x86)/Mission Planner'
$ap=[Reflection.Assembly]::LoadFrom((Join-Path $folder 'MissionPlanner.ArduPilot.dll'))
$mav=[Reflection.Assembly]::LoadFrom((Join-Path $folder 'MAVLink.dll'))
$state=$ap.GetType('MissionPlanner.CurrentState',$true)
$flags=[Reflection.BindingFlags]'Instance,Static,Public,NonPublic'
$state.GetConstructors($flags) | ForEach-Object ToString
$state.GetMethods($flags) | Where-Object {$_.Name -match 'Packet|Message|Custom' -and $_.Name -notmatch 'get_|set_'} | ForEach-Object ToString
$mav.GetTypes() | Where-Object {$_.Name -eq 'MAVLinkMessage'} | ForEach-Object {$_.FullName; $_.GetConstructors() | ForEach-Object ToString}
$state.GetFields($flags) | Where-Object Name -match 'custom_field|parent' | ForEach-Object ToString
$vehicle=$ap.GetType('MissionPlanner.MAVState',$true)
$vehicle.GetConstructors($flags) | ForEach-Object ToString
$vehicle.GetFields($flags) | Where-Object Name -match 'sysid|compid|cs' | ForEach-Object ToString
$vehicle.GetProperties($flags) | Where-Object Name -match 'sysid|compid|^cs$' | ForEach-Object ToString
$qc=[Reflection.Assembly]::LoadFrom((Join-Path $folder 'MissionPlanner.Controls.dll'))
$qc.GetTypes() | Where-Object Name -eq 'QuickView' | ForEach-Object { $_.FullName; $_.GetProperties($flags) | Where-Object Name -match 'number|desc' | ForEach-Object ToString }
