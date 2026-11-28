# 来源、部门与工具索引

本文件集中存放与本技能直接相关的部门卡、项目规范、校验脚本及上下游技能路径，需要查源头或接力下游时按路径直读。

## 部门与方法规范

- **所属部门卡**：`./.agents/skills\blender-work-methodology\references\departments\reference.md`
- **制片总流程与传图上限**：`./.agents/skills\blender-work-methodology\SKILL.md`
- **技能写作规范**：`./.agents/skills\blender-work-methodology\references\skill-writing-guide.md`

## 公共入口与本地脚本

- **查参考与研究产品路由**：`& './blenderctl.ps1' discover --product research`
- **按技能名查路由**：`& './blenderctl.ps1' discover --query blender-modeling-reference`
- **图包结构校验脚本**：`./.agents/skills\blender-modeling-reference\scripts\check_pack.py`

## 同部门研究与参考资产

- **中文教程定向搜集**：`./.agents/skills\blender-tutorial-scout\SKILL.md`
- **工业机械与硬表面结构参考**：`./.agents/skills\simready-hard-surface-research\SKILL.md`
- **本地教程库**：`<PROJECT_ROOT>\tutorial-library\`

## 下游建模与生成接力

- **扩散建模与候选筛选**：`./.agents/skills\blender-modeling-workflow\SKILL.md`
- **硬表面控制笼建模**：`./.agents/skills\blender-hard-surface-modeling\SKILL.md`
- **Tripo Studio 图生 3D 交接**：`./.agents/skills\tripo-studio-opencli\SKILL.md`
- **建模工作流参考文档**：`<PROJECT_ROOT>\docs\cli\阶段8建模工作流.md` · `<PROJECT_ROOT>\docs\cli\扩散建模工作流.md`
