# 从参考图估尺寸，单独核对保留视角

先核对原图出处、版本、姿态和端点含义。像素坐标从整图左上开始，向右、向下为正。裁切和留白会改变原点的图上位置，等比缩放后也要换算焦距或像素尺度。畸变、方向或非等比缩放尚未校正时，仅记录图上比例。不要用生成补全层测算被挡住的边。

## 选对相机和证据

| 已知条件 | `camera` 与能求的量 |
|---|---|
| 已证实正交、有独立比例尺 | `ortho` 需要 `px_per_mm`。可求被观测方向的毫米尺寸。 |
| 已校正的透视图 | `pinhole` 需要像素焦距 `focal_px` 和光心到原点距离 `distance_mm`。仅支持方像素、水平光轴、绕 Z 轴转动且朝向同一已知原点的相机。 |
| 普通图片、缺尺度或只知焦距 | 用 `{"type":"image","basis":"原图出处和限制"}`。只求单图投影比例，透视缩短与实物尺寸仍未知。 |

公制输入还要提供 `unit="mm"`、`rectified=true`、标定依据 `basis`、每坐标的标定误差预算 `calibration_error_px`、原点的图上位置 `center_px` 和角度 `yaw_deg`。0° 沿 +Y 看，90° 从 +X 看。使用者负责核实标定。不能从包装长宽推断照片正交。

`roots` 按原始拍摄分组。裁切、镜像、衍生版本同组。带留出内容的板图整板留出。程序只能核对声明的分组和文件摘要，无法识别隐瞒来源的改图。训练清单的 `views` 只放训练图，`predict` 只放保留机位的 `id, roots, wh, camera`。留出原图、实测值、点位和路径单独保管。没有独立机位时给 `predict=[]`，跳过独立核对。

## 用两张合成线框练习

在 Windows 的 PowerShell 7 中进入 [blenderctl](https://github.com/tsist/blenderctl) 根目录。以下两段依次运行，每次新建目录。用内置绘图组件画同一矩形的两幅正交投影，A、B 分别是左上、右上角，C 是右下角。原点在矩形中心，平面为 Y=0。例子只检查接口和计算，不能证明真实照片的精度。

请先把 `BLENDER_EXE` 设为 Windows Blender 5.3.0 的可执行文件绝对路径。数值计算需要 NumPy，下例在当前 PowerShell 会话中选用已包含 NumPy 的 Blender Python。

```powershell
$ctl = './blenderctl.ps1'
$blender = $env:BLENDER_EXE
$env:BLENDERCTL_PYTHON = Join-Path (Split-Path -Parent $blender) '5.3/python/bin/python.exe'
$d = Join-Path $PWD ('fit-' + [guid]::NewGuid().ToString('N'))
$jobs = Join-Path $d 'jobs'
New-Item -ItemType Directory -Path $jobs | Out-Null
Add-Type -AssemblyName System.Drawing
function New-FitOutline([string]$Path, [int]$Left, [int]$Width) {
    $bmp = [Drawing.Bitmap]::new(400,300)
    $g = [Drawing.Graphics]::FromImage($bmp)
    try {
        $g.Clear([Drawing.Color]::White)
        $g.DrawRectangle([Drawing.Pens]::Black,$Left,90,$Width,120)
        $bmp.Save($Path,[Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $g.Dispose()
        $bmp.Dispose()
    }
}
function Get-FitSource([string]$Path) {
    @{file=(Get-Item -LiteralPath $Path).FullName; expected_sha256=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
New-FitOutline "$d/front.png" 100 200
$cam = @{type='ortho'; unit='mm'; rectified=$true; basis='synthetic, 2 px/mm'
         px_per_mm=2; center_px=@(200,150); yaw_deg=0; calibration_error_px=0}
$side = $cam.Clone()
$side.yaw_deg = 60
$fit = @{
    schema='reference.fit/1'; asset='rectangle'; parameters=@('width','height')
    points=@{A=@(@{width=-0.5},0,@{height=0.5})
             B=@(@{width=0.5},0,@{height=0.5})
             C=@(@{width=0.5},0,@{height=-0.5})}
    views=@(@{id='front'; roots=@('camera-0'); wh=@(400,300); camera=$cam
              image=(Get-FitSource "$d/front.png"); error_px=1
              marks=@{A=@(100,90); B=@(300,90); C=@(300,210)}})
    predict=@(@{id='oblique'; roots=@('camera-60'); wh=@(400,300); camera=$side})
    ratios=@{aspect=@{view='front'; numerator=@('A','B','u'); denominator=@('B','C','v')}}
    missing=@('rear edge')
}
$fit | ConvertTo-Json -Depth 12 | Set-Content "$d/fit.json" -Encoding utf8
$f = & $ctl --blender $blender --jobs-dir $jobs model reference-fit --manifest "$d/fit.json" | ConvertFrom-Json
if ($LASTEXITCODE -or !$f.ok) { throw $f.error.message }
$frozen = $f.data.report
(Get-Content -LiteralPath $frozen.file -Raw | ConvertFrom-Json).result | ConvertTo-Json -Depth 10
```

先保存 `$frozen` 中的报告路径和摘要，再用独立命令核对。真实任务宜由另一方保管留出资料。看过留出图并据此调参后，要换新的独立资料复核。

```powershell
New-FitOutline "$d/oblique.png" 150 100
$truth = @{
    schema='reference.truth/1'; asset='rectangle'; parameters=@{width=100; height=60}
    views=@(@{id='oblique'; roots=@('camera-60'); wh=@(400,300)
              image=(Get-FitSource "$d/oblique.png")
              marks=@{A=@(150,90); B=@(250,90); C=@(250,210)}})
}
$truth | ConvertTo-Json -Depth 10 | Set-Content "$d/truth.json" -Encoding utf8
$check = @{schema='reference.check/1'; frozen=$frozen; truth=(Get-FitSource "$d/truth.json")}
$check | ConvertTo-Json -Depth 10 | Set-Content "$d/check.json" -Encoding utf8
$c = & $ctl --blender $blender --jobs-dir $jobs model reference-check --manifest "$d/check.json" | ConvertFrom-Json
if ($LASTEXITCODE -or !$c.ok) { throw $c.error.message }
(Get-Content -LiteralPath $c.data.report.file -Raw | ConvertFrom-Json).scores | ConvertTo-Json -Depth 10
```

打开两张 PNG，确认画幅和对应角点。例中预期宽 100 mm、高 60 mm，正面宽高比约 1.667，斜视投影宽度减半，`scores.views.oblique.rms_px` 应接近零。求解器使用提供的地标，图像尺寸与摘要校验不会替你辨认角点。

## 判断哪些结果能用

- 逐张核对留出资料的来源和图片摘要。同一张留出图改名、另设标识后可能被重复计入。相同拍摄只计一次，补足独立视角后再报告验证范围。
- 约束中没有任何可观测方向时，求解器会返回 `No observable directions`。先检查地标表达式与投影方向，补充能看到对应边的视角。只有普通照片时转为图上比例，不补猜毫米值。

- 看 `result.estimates` 的 `sources`、`interval`、`usable`，再查 `unresolved`、`warnings` 和 `residuals_px`。区间按给定点位与标定预算做一阶传播，不具备统计置信度。可观测部分条件数超过 25 或任一坐标残差超过预算三倍时，估计仅供排查。小残差也不能排除系统性标定错误。
- `points` 用 X、Y、Z 三个线性表达式定义同一地标。重复正面不能求深度。只见前伸总量时可定义 `"derived":{"projection":{"gap":1,"thickness":1}}`，缺少后缘就不能分别认定厚度和间隙。仅求投影比例时 `parameters=[]`、`points={}`，每段用两个点名和 `u`、`v` 或 `length`。分母太短时改选更长基准，缺项写入 `missing`。
- [图上定位](https://github.com/tsist/blenderctl/blob/main/skills/blender-cli/references/view-mark.md)用于模型内测量时，先指定对象与 `purpose="measurement"`，核对原图和回显。仅取同版 `located` 且 `measurement` 非空的点。用 `records` 按点名绑定报告文件和摘要，替换 `marks`。每个视图只取同一格，整板 `tiles` 每格均标 `train`。相机用 `viewport`，给出真实 `mm_per_unit`、单位、校正标识、误差预算和基准面依据。模型回拍必须单独求解，不能混入实物资料或独立留出。外部照片的定位记录只作批注，另从原图人工读取地标。
- 交给 `model reference-plan` 时只引用 `usable=true` 的公制估计。由投影比例拟定的尺寸应标为设计值或估值并保留来源。原有 `reference.stage` 仍用于布置 4–8 张具名正交图及尺寸表，求参没有这项张数要求。
