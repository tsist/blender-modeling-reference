# 图包交接与验收

## 资产图包

每件资产使用一个版本目录。原图和带标线的版本分别保存。内部路径相对图包根，创建新造型版本时保留可恢复的旧定稿。多视图、尺寸和细节都引用当前主图。认可范围、硬约束、参考职责、待定事项与会影响制作的例外写在简报或同目录审图记录，能直接找到关键文件即可。

完整包可使用以下 `manifest.json` 结构。`brief.path` 指向风格与来源记录，`hero.path` 指向定稿原图。按用途将 `route` 设为 `manual`、`image_to_3d` 或 `both`。完整包通过以下示例对应的 `scripts/check_pack.py` 检查路径与结构。单项补图可以保留局部工作清单，合并到完整包再运行完整检查。

```json
{
  "schema_version": 1,
  "asset_id": "asset-slug",
  "asset_type": "hard-surface",
  "revision": "r01",
  "route": "manual",
  "brief": {"path": "brief.md", "approval": "user"},
  "hero": {"path": "hero.png", "approval": "user"},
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
  "dimensions": {"hero_ref": "hero.png", "image": "dimensions/sheet.png", "table": "dimensions/values.csv"},
  "details": {
    "hero_ref": "hero.png",
    "overview": "details/index.png",
    "items": [{"id": "D01", "path": "details/D01.png", "view_ref": "views/right.png", "provenance": "derived"}]
  }
}
```

`approval` 取 `user`、`delegated` 或 `previous`，简报注明对应确认或授权及范围。`hero.supplements` 是可选的图片路径列表。`views.image_to_3d` 填 `consumer` 和 `items`（有序的 `{id,path}` 对象），另在交接说明具体入口的要求与本包是否满足。`details.items[].provenance` 简记是原图裁出、按固定设计派生、有来源补充或待确认的提案。已有图都足够清晰时 `details.items` 可为空，用 `details.none_reason` 解释。审图记录体现实有内容与缺口。

```text
python <skill>/scripts/check_pack.py <pack>/manifest.json
```

检查器通过表示清单和文件合同可读。图像是否真的正交、比例是否一致、数值是否正确落在图上、审美是否达标，仍需实际看片核对。

## 首轮验收

选造型难点不同的代表性资产依次试跑，例如有左右差异的角色、带开口和活动关系的硬表面、带顶视或层高的建筑。冻结简报、输入、接受范围与要看的关键点。开发时看过的样例可以作为回归，另留至少一个未被用来改技能的用例供独立试跑。验收样例的艺术批复与生产委托的用户批复分别记录。

| 验收对象 | 看图和验收证据 |
|---|---|
| 准备 | 核对风格及用途、各参考的职责、关键硬约束和认可记录。用缺少风格确认的请求验证会停在准备阶段。 |
| 主图 | 实看全图和关键局部，核对成品观感、轮廓、比例、主要结构、色材分区以及被遮挡的制作重点。 |
| 视图 | 同尺度看单图与叠线总览，逐项查姿态、投影、关键轮廓或开口、前后左右、颜色和部件数量。第四张的观察目的要明确。斜视用于读空间关系，相应尺寸在能量取该轴的正交视图上核对。 |
| 尺寸与细节 | 图面每个关键尺寸能回到清单。核对值、单位、基准和来源。抽查编号能从局部回到母版或视图，局部与母版一致，待定的内部或拓扑一眼可辨。 |
| 交接与返修 | 另一会话只读技能和图包，就能找到当前母版、实际输入图、关键限制及一项可独立返修的步骤。运行图包检查器，保存问题与重试后证据。 |

发生重大设计漂移、关键缺图、尺寸把估算写成事实，或关联到旧母版时暂缓交付。记录具体图、部位和证据。静态样例、图像生成试跑、对齐来源及真实建模消费分别报告。首轮以跨类型图包及派生图一致性为验收目标，实际委托再验证建模可用性。
