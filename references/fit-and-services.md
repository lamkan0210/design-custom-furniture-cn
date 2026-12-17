# 尺寸适配、运动范围与机电服务

## Work from one set of dimensions

1. Set a datum and annotate it on every plan. A useful convention is the front left corner projected onto the floor, from the primary user's position. X runs right, Y away, Z up. Label each view by the person or room facing it. Mirror geometry for reverse elevations, retaining physical part IDs. Mark floor connections provisional until measured.
2. Keep a dimension table with ID, value or range, unit, source, confidence and dependent parts. Distinguish the outside size, usable opening and installed component envelope. Subtract skins, supports, runners, clips, seams, plugs and travel. Close dimension chains in each axis. Report residual space and the narrowest clearance with numbers.
3. Draw separate states for stowed, normal use, fully open, maintenance, disassembly and delivery where relevant. Include hands, handles, loaded drawer height, chair arms, moving devices, cable slack, lid swing and where a loose cover can actually rest. Test plausible simultaneous states. Check the entire sweep, including partly open positions.
4. For seating, measure working surface, underside at actual obstructions, thighs and armrests at the preferred position, chair width and tuck distance. Preserve comfortable posture. Show what a height change costs in clearance. Treat adjustability as a variable. For cabinetry, check hinges, skirting, walls out of square, scribing, access to sockets and adjacent doors. For a table include end seats, knees at corners, leg setback, chair pullback and traffic behind them. Use the structural review in the main workflow to check deflection, joints, floor support, stability and anchoring. Recheck remaining clearances after movement.
5. Check the route into the room against packed modules, doorway turns, lift and stairs. Identify removable parts, allowable tools and responsibility for assembly.

## Run repeatable size checks

Use the bundled Python script for known rectangular envelopes. Run `python3 scripts/check_fit.py project.json` relative to the skill directory or pass JSON on standard input. Store the project's working input with its own technical work. Model the entire clear opening or moving envelope, including hardware. Check only pairs that must interact. Distinct states and intentional contact need separate treatment.

Each box is [xmin, ymin, zmin, xmax, ymax, zmax] in mm. In this illustrative example the lid lies flat in its parking position. The dimensions and targets are examples for practice.

```json
{
  "units": "mm",
  "boxes": {
    "parked_lid": [90, 60, 750, 490, 260, 766],
    "pad": [505, 40, 750, 1195, 410, 753],
    "arm_sweep": [555, -330, 565, 1145, 240, 675],
    "clear_bay": [510, -400, 0, 1190, 510, 690],
    "drawer_sweep": [70, -320, 590, 510, 380, 725]
  },
  "checks": [
    ["gap", "parked_lid", "pad", "x", 10],
    ["inside", "arm_sweep", "clear_bay", 10],
    ["apart", "drawer_sweep", "arm_sweep", 10]
  ]
}
```

- Use `gap` for the directional distance from the first high face to the second low face on one axis. Use `inside` for the smallest clearance to all six enclosing faces. Use `apart` for separation on at least one axis. The last number is the required minimum. A zero minimum permits touching.
- Read clearance as the available distance and margin as the surplus over the target. Negative margins need review. The example yields 15, 15 and 45 mm clearance. Exit status 0 means the listed checks pass, 1 means review, 2 means invalid input. Rerun after edits.
- Draw or simulate curved paths and angled parts in section or CAD. A rectangular sweep can overstate collisions. A pairwise pass says nothing about untested parts, comfort, manufacturing tolerances, strength or electrical suitability. State what was checked, by what method and what the maker must confirm.

## Trace utilities only where relevant

- Make a device inventory. Record model and source, task, actual size with connectors, open/closed use, power source, port direction, video/data needs, heat, airflow and service access. Verify current manufacturer documents for specific capabilities. Flag unverified claims. Distinguish examples from purchased equipment.
- Trace each supply from the site to the correct physical entry, accessible distribution and numbered outlets. List each adapter, rated output, simultaneous port allocation, connector, route and endpoint. Map data separately. Indicate where the same lead also charges a device and which way power flows. Preserve spare outlets and space around plugs. Check if accessories still work with the laptop away.
- For a powered desk, confirm the selected display and computer support the intended charging, host port, video mode, closed-lid operation, wake, cooling and call setup. Keep shared charging stands and spare leads distinct. Verify the cable counts against the power diagram.
- Compare three views using the same IDs. Show a logical connection diagram, a routed plan with a vertical section or elevation, and a schedule. Distinguish mains, low-voltage charging and data by text plus color or line pattern. Mark junctions, penetrations, removable covers, and crossings at different heights. Account for vertical travel, bends, strain relief, service loops, removal order and connector heads. Give estimates with assumptions until physically trialled.
- Keep mains work with qualified local professionals. Prefer accessible, replaceable, approved equipment. Document functions and interfaces. Require professional review of electrical ratings, heat, ventilation, protection, earthing and local requirements. Never claim certification from a rendering or geometric check.


## 中国住宅现场复尺与交付补充

- 记录地面完成面、踢脚线、墙角垂直度、窗台/暖气/管线、插座面板和门套等实际障碍；注明测量日期、工具、测量人及复尺责任。老房和装修未完工现场的尺寸需标记为暂定。
- 预留尺寸应写明是“设计净空”还是“工坊加工公差”，由工坊在深化图中确认；不能用笼统的“现场微调”替代关键尺寸链。
- 对异地运输家具，核查楼道转角、电梯轿厢/门洞、楼梯平台、入户门净宽与包装尺寸；注明可拆分构件、现场拼装工具与责任。
- 电源与固定布线由合格专业人员按现场要求处理。图纸标记需求点位不等于已确认线路容量或施工方案。
