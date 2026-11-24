# 图包合同、核对单与返修

参考图做齐后，按这份合同整理目录、写清 `brief.md` 与 `manifest.json`，先跑 `scripts/check_pack.py` 验结构，再逐张看图放行。

## 目录结构与文件规格

1. **一件资产一个版本目录。** 推荐放在 `work/<资产名>/ref-r01/` 下，把干净单图和带标线、带编号的衍生图分目录存放，方便建模直接拖干净图进视口：

```text
work/<资产名>/ref-r01/
  brief.md
  manifest.json
  hero.png
  views/
    front.png
    back.png
    right.png
    top.png
    alignment.png
  dimensions/
    sheet.png
    values.csv
  details/
    index.png
    D01.png
```

2. **路径与版本保留。** `manifest.json` 里的全部路径写成相对 `manifest.json` 的相对路径（用正斜杠 `/`）。主图造型改版时新建 `ref-r02/`，旧版本目录完整留着以便退回对照。
3. **分辨率与传图上限。** 生成参考图与预览图最长边控制在 2048 像素以内；送入会话审看的图片，每张体积控制在 2 MiB 以内。高分辨率原图留在版本目录，单独导出 1280–1600 像素的整体预览或局部裁切来看。照片与渲染图用 JPEG，透明背景、线稿和带文字标注的图用 PNG。

## 简报与一致性核对单

`brief.md` 是整包的文字依据，写清五件事：

1. **成品用途与风格要点**：用途、媒介、写实程度、硬约束，以及每张外部参考的出处和职责。
2. **认可记录**：写明风格板和主图是由用户确认（`user`）、授权代理定稿（`delegated`）还是沿用旧定稿（`previous`），并注明认可范围。
3. **下游适配说明**：手工建模基准姿态或图生 3D 目标入口要求与满足情况。
4. **待定项与已知限制**：列出阻塞或暂缓的 `pending` 尺寸、内部留白和已知差异。
5. **一致性核对单**：做成短表，让建模部门和审核部门按表逐项验形：

| 锚点 | 目标特征与比例要求 | 核对视角 | 冲突仲裁口径 |
|---|---|---|---|
| 整体轮廓 | 底座直径与总高比例约 1:2.9，灯罩呈直锥 | `front`、`right` | 以 `dimensions/values.csv` 为准 |
| 左右不对称 | 翼形锁紧旋钮在右侧，船型开关在正面居中 | `front`、`right`、`back` | 以 `hero.png` 与 `right.png` 为准 |
| 材质分区 | 底座与灯罩为哑光黑漆，关节螺母为拉丝黄铜 | `hero.png`、`details/D01.png` | 以 `hero.png` 为准 |

## manifest.json 合同

完整图包使用下面结构，所有字段与 `scripts/check_pack.py` 一一对应：

```json
{
  "schema_version": 1,
  "asset_id": "desk-lamp",
  "asset_type": "hard-surface",
  "revision": "r01",
  "route": "manual",
  "brief": {"path": "brief.md", "approval": "user"},
  "hero": {
    "path": "hero.png",
    "approval": "user",
    "supplements": []
  },
  "views": {
    "hero_ref": "hero.png",
    "manual": [
      {"id": "front", "path": "views/front.png"},
      {"id": "back", "path": "views/back.png"},
      {"id": "main_side", "path": "views/right.png"},
      {"id": "top", "path": "views/top.png"}
    ],
    "overview": "views/alignment.png"
  },
  "dimensions": {
    "hero_ref": "hero.png",
    "image": "dimensions/sheet.png",
    "table": "dimensions/values.csv"
  },
  "details": {
    "hero_ref": "hero.png",
    "overview": "details/index.png",
    "items": [
      {
        "id": "D01",
        "path": "details/D01.png",
        "view_ref": "views/right.png",
        "provenance": "derived"
      }
    ]
  }
}
```

字段填法：

- `schema_version`：填整数 `1`。
- `asset_id`、`asset_type`、`revision`：填非空标识字符串。
- `route`：按路线选 `manual`、`image_to_3d` 或 `both`。
- `brief.approval` 与 `hero.approval`：取 `user`、`delegated` 或 `previous`，在 `brief.md` 写明确认范围。
- `hero.supplements`：可选数组，放辅助主图路径（PNG/JPEG）。
- `views.hero_ref`、`dimensions.hero_ref`、`details.hero_ref`：全部与 `hero.path` 完全一致。
- `views.manual`：当 `route` 为 `manual` 或 `both` 时必填，至少 4 张不重复 `id` 的单图，必须包含 `front`、`back`、`main_side`，并配 `views.overview`。
- `views.image_to_3d`：当 `route` 为 `image_to_3d` 或 `both` 时必填，包含目标名 `consumer` 和有序列表 `items`（至少 1 项 `{id, path}`）。
- `details`：有局部图时填 `overview` 和 `items`，每项的 `view_ref` 指向本包内的主图、补图或制作视图，`provenance` 写明来源类型；原图已足够清晰、省去局部图时，把 `items` 设为空数组 `[]` 并填写 `none_reason` 说明原因。

## 运行校验脚本与肉眼复核

在图包目录写好 `manifest.json` 后运行脚本：

```powershell
python "./.agents/skills\blender-modeling-reference\scripts\check_pack.py" "<图包目录>\manifest.json"
```

脚本会检查 JSON 无重复键、必填字段合法、全部路径留在图包内且文件非空、PNG/JPEG 尺寸头可读、CSV 表头和数值格式合规、以及所有派生节都指向当前主图。返回 `"status": "pass"` 表示合同和文件齐全。

脚本通过后，再逐项打开实际图像做肉眼复核：

| 复核环节 | 亲眼核对的要点 |
|---|---|
| 准备与简报 | 核对风格方向、用途、各参考职责、硬约束、认可记录与一致性核对单完整。 |
| 主效果图 | 打开全图和局部放大，核对成品观感、轮廓、比例、主结构、材质分区及被遮挡重点。 |
| 制作视图 | 同尺度看单图与叠线总览，逐项查基准姿态、正交投影、关键轮廓、开口、前后左右镜像、配色和部件数量；确认第四张视角目的清楚，轴向尺寸已在对正视图核对。 |
| 尺寸与局部 | 标注图上每个关键尺寸都能回到 `values.csv`，核对数值、单位、基准和来源；抽查局部编号能回到母版或视图，局部与母版一致，待定项一目了然。 |
| 独立交接 | 换一个只看图包的视角，能直接找到当前母版、干净输入图、核对单、限制说明和可独立返修步骤。 |

复核时遇到重大造型漂移、缺少关键视角、把估算值误标为 `confirmed`，或派生图还在引用旧主图，先修清再放行，并在简报记录问题部位和复核结果。

## 单项补图、局部返修与主图换版

1. **单项补图**：接到只补视图、只补尺寸或只补局部的委托时，先核对已有母版版本并沿用。单独交付可先留轻量化工作清单，并入完整资产图包后再运行完整 `check_pack.py`。
2. **局部返修**：只更新出问题的单图以及确实依赖它的下游（例如改了主侧视图后重拼对齐总览并复查相关尺寸），在 `brief.md` 记明哪些图沿用、哪些图已重核。
3. **主图换版**：需要调整已定轮廓、主要结构、材质分区或使用方式时，出同条件前后对照图并列出受影响范围，取得确认后新建版本目录，把受影响的视图、尺寸和局部同步切到新母版。
