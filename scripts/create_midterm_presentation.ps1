$ErrorActionPreference = "Stop"

$Root = (Get-Location).Path
$Template = Get-ChildItem -Path $Root -Filter "*.pptx" |
    Where-Object { $_.Name -like "*제안서*" } |
    Select-Object -First 1

if (-not $Template) {
    throw "Template PPTX not found. Expected a proposal PPTX file in the repository root."
}

$Output = Join-Path $Root "강화학습개론_중간발표_이지훈_최지욱_20260526.pptx"
$GraphMain = Join-Path $Root "visualization\output\learning_curves_combined.png"
$GraphD0 = Join-Path $Root "visualization\output\d0_compare\learning_curves_combined.png"

function RgbColor([int]$r, [int]$g, [int]$b) {
    return $r + ($g * 256) + ($b * 65536)
}

$MsoTextOrientationHorizontal = 1
$MsoTrue = -1
$MsoFalse = 0
$PpLayoutBlank = 12
$PpSaveAsOpenXMLPresentation = 24

$ColorNavy = RgbColor 28 45 76
$ColorBlue = RgbColor 46 92 168
$ColorLightBlue = RgbColor 231 238 250
$ColorGray = RgbColor 100 100 100
$ColorLightGray = RgbColor 245 247 250
$ColorWhite = RgbColor 255 255 255
$ColorBlack = RgbColor 20 20 20
$FontName = "맑은 고딕"

$script:SlideNo = 0

function AddTextBox($Slide, [string]$Text, [double]$Left, [double]$Top, [double]$Width, [double]$Height, [double]$Size, [int]$Color, [bool]$Bold = $false) {
    $shape = $Slide.Shapes.AddTextbox($MsoTextOrientationHorizontal, $Left, $Top, $Width, $Height)
    $shape.TextFrame.TextRange.Text = $Text
    $shape.TextFrame.TextRange.Font.Name = $FontName
    $shape.TextFrame.TextRange.Font.Size = $Size
    $shape.TextFrame.TextRange.Font.Color.RGB = $Color
    if ($Bold) { $shape.TextFrame.TextRange.Font.Bold = $MsoTrue } else { $shape.TextFrame.TextRange.Font.Bold = $MsoFalse }
    $shape.TextFrame.WordWrap = $MsoTrue
    $shape.TextFrame.MarginLeft = 6
    $shape.TextFrame.MarginRight = 6
    $shape.TextFrame.MarginTop = 4
    $shape.TextFrame.MarginBottom = 4
    return $shape
}

function AddSlideTitle($Slide, [string]$Title, [string]$Section = "") {
    AddTextBox $Slide $Title 38 24 680 42 24 $ColorNavy $true | Out-Null
    if ($Section -ne "") {
        AddTextBox $Slide $Section 38 62 300 22 10 $ColorBlue $false | Out-Null
    }
    $line = $Slide.Shapes.AddShape(1, 38, 86, 650, 1.5)
    $line.Fill.ForeColor.RGB = $ColorBlue
    $line.Line.Visible = $MsoFalse
}

function AddFooter($Slide) {
    $script:SlideNo += 1
    AddTextBox $Slide "강화학습개론 중간발표 | 이지훈 · 최지욱" 38 512 400 16 8 $ColorGray $false | Out-Null
    AddTextBox $Slide "$script:SlideNo / 12" 676 512 54 16 8 $ColorGray $false | Out-Null
}

function AddBullets($Slide, [string[]]$Items, [double]$Left, [double]$Top, [double]$Width, [double]$Height, [double]$Size = 15) {
    $text = ($Items | ForEach-Object { "• $_" }) -join "`r"
    $shape = AddTextBox $Slide $text $Left $Top $Width $Height $Size $ColorBlack $false
    $shape.TextFrame.TextRange.ParagraphFormat.SpaceAfter = 6
    return $shape
}

function AddTable($Slide, [object[]]$Rows, [double]$Left, [double]$Top, [double]$Width, [double]$Height, [double]$FontSize = 11) {
    $rowCount = $Rows.Count
    $colCount = $Rows[0].Count
    $shape = $Slide.Shapes.AddTable($rowCount, $colCount, $Left, $Top, $Width, $Height)
    $table = $shape.Table
    for ($r = 1; $r -le $rowCount; $r++) {
        for ($c = 1; $c -le $colCount; $c++) {
            $cell = $table.Cell($r, $c)
            $cell.Shape.TextFrame.TextRange.Text = [string]$Rows[$r - 1][$c - 1]
            $cell.Shape.TextFrame.TextRange.Font.Name = $FontName
            $cell.Shape.TextFrame.TextRange.Font.Size = $FontSize
            $cell.Shape.TextFrame.MarginLeft = 4
            $cell.Shape.TextFrame.MarginRight = 4
            $cell.Shape.TextFrame.MarginTop = 3
            $cell.Shape.TextFrame.MarginBottom = 3
            if ($r -eq 1) {
                $cell.Shape.Fill.ForeColor.RGB = $ColorNavy
                $cell.Shape.TextFrame.TextRange.Font.Color.RGB = $ColorWhite
                $cell.Shape.TextFrame.TextRange.Font.Bold = $MsoTrue
            } else {
                if (($r % 2) -eq 0) { $cell.Shape.Fill.ForeColor.RGB = $ColorLightGray }
                else { $cell.Shape.Fill.ForeColor.RGB = $ColorWhite }
                $cell.Shape.TextFrame.TextRange.Font.Color.RGB = $ColorBlack
            }
        }
    }
    return $shape
}

function AddPill($Slide, [string]$Text, [double]$Left, [double]$Top, [double]$Width, [double]$Height, [int]$FillColor = $ColorLightBlue) {
    $shape = $Slide.Shapes.AddShape(5, $Left, $Top, $Width, $Height)
    $shape.Fill.ForeColor.RGB = $FillColor
    $shape.Line.ForeColor.RGB = $ColorBlue
    $shape.TextFrame.TextRange.Text = $Text
    $shape.TextFrame.TextRange.Font.Name = $FontName
    $shape.TextFrame.TextRange.Font.Size = 13
    $shape.TextFrame.TextRange.Font.Bold = $MsoTrue
    $shape.TextFrame.TextRange.Font.Color.RGB = $ColorNavy
    $shape.TextFrame.TextRange.ParagraphFormat.Alignment = 2
    $shape.TextFrame.VerticalAnchor = 3
    return $shape
}

function AddNewSlide($Presentation) {
    $slide = $Presentation.Slides.Add($Presentation.Slides.Count + 1, $PpLayoutBlank)
    $slide.FollowMasterBackground = $MsoTrue
    return $slide
}

$ppt = New-Object -ComObject PowerPoint.Application
$ppt.Visible = $MsoTrue
$ppt.DisplayAlerts = 1

try {
    $pres = $ppt.Presentations.Open($Template.FullName, $MsoFalse, $MsoFalse, $MsoFalse)
    while ($pres.Slides.Count -gt 0) {
        $pres.Slides.Item(1).Delete()
    }

    # 1. Title
    $s = AddNewSlide $pres
    AddTextBox $s "강화학습개론 중간발표" 42 58 620 44 28 $ColorNavy $true | Out-Null
    AddTextBox $s "단순 자율주행 강화학습의 MDP 문제 정의 및 알고리즘에 따른 비교" 42 112 620 36 18 $ColorBlue $false | Out-Null
    AddTextBox $s "CARLA Lane Following RL 구현 진행상황" 42 168 620 40 22 $ColorBlack $true | Out-Null
    AddTextBox $s "컴퓨터공학부 202672412 이지훈 · 202672414 최지욱`r2026. 05. 26." 42 394 620 48 13 $ColorGray $false | Out-Null
    AddFooter $s

    # 2. 목차
    $s = AddNewSlide $pres
    AddSlideTitle $s "목차" "중간발표 구성"
    AddTable $s @(
        @("순서", "내용"),
        @("1", "프로젝트 목적과 제안서 대비 현재 목표"),
        @("2", "MDP/POMDP 문제 정의와 구현상 결정"),
        @("3", "CARLA-Gymnasium 환경 및 학습 파이프라인"),
        @("4", "실험 설정과 구현 진행상황"),
        @("5", "검증 항목과 예비 학습 결과"),
        @("6", "현재 이슈와 향후 계획")
    ) 74 122 600 300 14 | Out-Null
    AddFooter $s

    # 3. 프로젝트 목적
    $s = AddNewSlide $pres
    AddSlideTitle $s "프로젝트 목적" "제안서 목표 유지"
    AddBullets $s @(
        "복잡한 full autonomous driving 대신 Lane Following Task로 범위를 제한",
        "Learning to Drive in a Day의 camera-based lane following 아이디어를 CARLA에서 재구성",
        "Observation, action space, reward, algorithm 선택이 학습 특성에 미치는 영향 비교",
        "최종 목표는 최고 성능 주장보다 MDP 정의와 학습 파이프라인 분석"
    ) 52 118 640 180 16 | Out-Null
    AddTable $s @(
        @("구분", "제안서", "현재 중간목표"),
        @("Task", "Lane Following", "Town11 route 기반 Lane Following 환경 구축"),
        @("비교", "MDP 정의 + 알고리즘", "실험 config와 학습/평가 파이프라인 준비"),
        @("결과", "성능 비교", "학습 신호 확인 및 구현 안정화")
    ) 52 326 640 126 11 | Out-Null
    AddFooter $s

    # 4. MDP table
    $s = AddNewSlide $pres
    AddSlideTitle $s "MDP / POMDP 문제 정의" "RGB-only policy input"
    AddTable $s @(
        @("항목", "구현 정의"),
        @("State", "차량 pose, speed, map, weather, route 등 CARLA 내부 상태"),
        @("Observation", "전방 RGB image only, 84x84, 1-frame 또는 4-frame"),
        @("Action", "steering only: continuous [-0.5, 0.5] 또는 discrete 11-bin"),
        @("Reward", "target route 기준 lateral error + heading error + steering smoothness"),
        @("Transition", "CARLA simulator dynamics"),
        @("Termination", "route completion, lane departure, wrong heading, collision, timeout/stuck")
    ) 42 112 666 270 12 | Out-Null
    AddTextBox $s "핵심 원칙: speed, waypoint, lateral error, heading error는 policy input에 넣지 않고 reward/termination/metric 계산에만 사용" 54 414 630 52 15 $ColorBlue $true | Out-Null
    AddFooter $s

    # 5. Environment design
    $s = AddNewSlide $pres
    AddSlideTitle $s "CARLA 환경 구성" "Town11 학습 · Town12 일반화 평가"
    AddTable $s @(
        @("항목", "설정"),
        @("Simulator", "CARLA 0.9.14"),
        @("Train", "Town11, ClearNoon/CloudyNoon weather pool"),
        @("Evaluation", "seen, unseen weather, unseen route, unseen town(Town12)"),
        @("Vehicle", "Tesla Model3, fixed throttle 0.35, steering only"),
        @("Sensor", "RGB camera 84x84, FOV 70/90/110, collision sensor"),
        @("Route", "spawn_config + target waypoint route completion")
    ) 46 112 650 254 12 | Out-Null
    AddBullets $s @(
        "nearest lane waypoint reward 대신 target route waypoint 기준 reward 사용",
        "spawn point와 hero anchor를 분리하여 긴 route와 안정적인 시야 확보",
        "Town12는 unseen-town 평가용으로 별도 config 구성"
    ) 56 394 630 88 14 | Out-Null
    AddFooter $s

    # 6. Pipeline
    $s = AddNewSlide $pres
    AddSlideTitle $s "구현 파이프라인" "CARLA ↔ Gymnasium ↔ Stable-Baselines3"
    AddPill $s "CARLA Server`nphysics / rendering" 52 142 130 68 | Out-Null
    AddTextBox $s "→" 192 164 34 26 22 $ColorBlue $true | Out-Null
    AddPill $s "Gymnasium Env`nreset / step / info" 230 142 135 68 | Out-Null
    AddTextBox $s "→" 374 164 34 26 22 $ColorBlue $true | Out-Null
    AddPill $s "SB3 Agent`nPPO · DDPG · TD3 · DQN · A2C" 410 142 160 68 | Out-Null
    AddTextBox $s "→" 580 164 34 26 22 $ColorBlue $true | Out-Null
    AddPill $s "VehicleControl`nsteering command" 612 142 120 68 | Out-Null
    AddTable $s @(
        @("모듈", "역할"),
        @("carla_env/env.py", "reset/step/close, frame stack, action mapping"),
        @("route_manager.py", "route waypoint 생성, closest index, completion 계산"),
        @("reward.py / termination.py", "dense reward와 episode 종료 조건 분리"),
        @("train/*.py", "알고리즘별 학습 entrypoint"),
        @("eval/*.py / visualization", "checkpoint 평가, CSV 저장, learning curve 생성")
    ) 54 270 640 178 11 | Out-Null
    AddFooter $s

    # 7. Experiment matrix
    $s = AddNewSlide $pres
    AddSlideTitle $s "실험 설계" "모든 조합이 아니라 조건을 고정한 단계별 비교"
    AddTable $s @(
        @("실험군", "비교 내용", "구현 config 예시"),
        @("Observation", "RGB1, RGB4, interval stack, FOV 70/90/110", "O1~O5"),
        @("Continuous algorithms", "DDPG, TD3, PPO", "B0, C1, C2, C3"),
        @("Discrete algorithms", "DQN, A2C, PPO with 11-bin steering", "D1, D2, D3"),
        @("Evaluation split", "seen, unseen weather, unseen route, unseen town", "eval_*.yaml")
    ) 46 118 650 180 12 | Out-Null
    AddTextBox $s "중간발표 기준 메시지" 54 328 220 24 16 $ColorNavy $true | Out-Null
    AddBullets $s @(
        "실험 조합을 config 파일로 분리하여 재현 가능하게 구성",
        "PPO continuous/discrete를 연결고리로 action space 영향을 우선 확인",
        "DDPG/TD3/DQN/A2C는 최종 비교 확장을 위한 entrypoint 구현"
    ) 54 362 640 98 14 | Out-Null
    AddFooter $s

    # 8. Implementation status
    $s = AddNewSlide $pres
    AddSlideTitle $s "구현 진행상황" "현재 dev 브랜치 기준"
    AddTable $s @(
        @("구현 항목", "상태"),
        @("CARLA client-server 연결 / Town11·Town12 load script", "완료"),
        @("Gymnasium 환경 reset/step/close", "완료"),
        @("RGB camera, collision sensor, frame stack", "완료"),
        @("route waypoint reward / termination", "완료"),
        @("PPO/DDPG/TD3/DQN/A2C 학습 script", "완료"),
        @("checkpoint 평가, CSV, learning curve 시각화", "완료"),
        @("대표 주행 영상/GIF", "추가 예정")
    ) 52 112 640 268 12 | Out-Null
    AddTextBox $s "현재 구현은 최종 성능 확정 단계가 아니라, 반복 가능한 실험을 수행하기 위한 환경과 검증 루프를 갖춘 상태" 58 414 624 48 15 $ColorBlue $true | Out-Null
    AddFooter $s

    # 9. Verification
    $s = AddNewSlide $pres
    AddSlideTitle $s "검증 항목" "VERIFICATION.md 기반"
    AddTable $s @(
        @("분류", "확인 내용"),
        @("Static", "module import, config include chain, 12개 experiment config load"),
        @("Observation", "RGB1: (84,84,3), RGB4: (84,84,12), interval stack shape"),
        @("Action", "continuous range, discrete 11-bin steering"),
        @("Evaluation", "CSV column, ALGO_MAP(PPO/DDPG/TD3/DQN/A2C)"),
        @("CARLA integration", "reset observation, step, route completion, termination"),
        @("Result handling", "checkpoint 저장, evaluate_checkpoints, learning curve plot")
    ) 46 118 654 250 12 | Out-Null
    AddBullets $s @(
        "README만 보고 static test와 CARLA test를 분리해서 재현 가능",
        "중간발표 이후에는 모든 seed/condition에 대해 동일 verification protocol 적용"
    ) 56 398 620 70 14 | Out-Null
    AddFooter $s

    # 10. Learning signal
    $s = AddNewSlide $pres
    AddSlideTitle $s "예비 학습 결과" "학습 신호 확인"
    if (Test-Path $GraphMain) {
        $s.Shapes.AddPicture($GraphMain, $MsoFalse, $MsoTrue, 42, 108, 430, 300) | Out-Null
    }
    AddBullets $s @(
        "여러 설정에서 mean episode reward와 episode length가 증가하는 경향 확인",
        "환경이 reward signal을 만들고 agent 학습 루프가 작동함을 확인",
        "일부 설정은 중간에 성능 collapse가 보여 reward/termination/spawn 안정성 추가 검증 필요",
        "따라서 현재 결과는 최종 성능 순위가 아니라 예비 학습 신호로 해석"
    ) 492 118 218 248 12 | Out-Null
    AddTextBox $s "발표 메시지: 성능 결론보다 학습 가능한 실험 환경이 만들어졌다는 점을 강조" 492 396 210 54 12 $ColorBlue $true | Out-Null
    AddFooter $s

    # 11. Debugging and issues
    $s = AddNewSlide $pres
    AddSlideTitle $s "구현 중 발견한 이슈" "중간 점검에서 얻은 교훈"
    AddTable $s @(
        @("이슈", "대응"),
        @("nearest lane reward 문제", "target route waypoint 기준 reward로 변경"),
        @("spawn point 품질 편차", "spawn_config와 hero anchor 생성 script 추가"),
        @("Town12 map dependency", "AdditionalMaps 필요성 문서화 및 eval config 분리"),
        @("discrete action 거칠음", "3-command 대신 11-bin discrete를 기본 비교로 사용"),
        @("성능 해석 위험", "reward만 보지 않고 route completion/lateral error/success 함께 평가")
    ) 46 118 650 220 12 | Out-Null
    if (Test-Path $GraphD0) {
        $s.Shapes.AddPicture($GraphD0, $MsoFalse, $MsoTrue, 72, 356, 260, 130) | Out-Null
    }
    AddTextBox $s "대표 주행 영상/GIF는 최종 발표 자료에 삽입 예정" 380 390 280 42 14 $ColorBlue $true | Out-Null
    AddFooter $s

    # 12. Plan and conclusion
    $s = AddNewSlide $pres
    AddSlideTitle $s "향후 계획 및 결론" "최종발표까지의 작업"
    AddTable $s @(
        @("단계", "내용"),
        @("1", "Town11 seen condition 평가 안정화"),
        @("2", "unseen weather / unseen route / Town12 unseen-town 평가"),
        @("3", "PPO continuous vs PPO discrete 중심 비교 정리"),
        @("4", "DDPG, TD3, DQN, A2C 결과 추가"),
        @("5", "학습 곡선, 평가 표, 대표 성공/실패 영상 정리")
    ) 56 116 620 188 13 | Out-Null
    AddTextBox $s "결론" 58 334 120 24 17 $ColorNavy $true | Out-Null
    AddTextBox $s "현재까지는 CARLA 기반 lane following RL 실험을 반복 가능하게 수행하기 위한 환경, MDP 정의, 학습/평가 파이프라인을 구축했다. 예비 학습 곡선에서 reward와 episode length 증가가 관찰되어 학습 신호를 확인했으며, 이후에는 seen/unseen 조건에서 observation/action/algorithm 선택의 영향을 정량적으로 비교한다." 58 366 620 94 14 $ColorBlack $false | Out-Null
    AddFooter $s

    $pres.SaveAs($Output, $PpSaveAsOpenXMLPresentation)
    $pres.Close()
    $ppt.Quit()
    Write-Output "Saved presentation: $Output"
} catch {
    if ($pres) { $pres.Close() }
    if ($ppt) { $ppt.Quit() }
    throw
}
