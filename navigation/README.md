# 校园漫游算法

这些 ES 模块将五个校园漫游工程中的寻路、角色运动和镜头算法移植到同一坐标接口。模块不依赖渲染器、地图库、学校模型或外部服务。浏览器和 Node.js 18 以上版本均可导入。

## 给 Three.js 场景规划路线

以米为单位，地图点写作 `[x, z]`，矩形写作 `[minX, minZ, maxX, maxZ]`。如果使用 Blender 中以 Z 轴朝上的原始平面坐标，先把 `[x, y]` 转为 `[x, -y]`。从已导入 Three.js 的模型读取世界坐标时可直接取 X 和 Z。

```js
import { createNavigator, createTour } from './index.mjs';

const nav = createNavigator({
  bounds: [-60, -40, 60, 40],
  cellSize: 0.5,
  obstacles: [[-4, -3, 4, 3]],
  padding: 0.3,
});

const path = nav.route([-10, 0], [10, 0]);
const stops = nav.routeVia([[-10, 0], [0, 8], [10, 0]]);
const tour = createTour(nav, { gate: [10, 0] });
tour.set('gate');
tour.refresh(-10, 0, true);
console.log(path, stops, tour.road, tour.length, tour.bearing(-10, 0));
```

- `nav.route(a, b)` 保留精确端点。越界、端点被阻挡或不可达时返回空数组。用 `nav.walkable(p)` 检查落脚点，`nav.visible(a, b)` 判断两点能否直线通行。`routeVia` 中任意一段不可达都会返回空数组。
- 障碍按 `padding` 向外扩大后栅格化。目标点宜选在门前的路面。可选参数 `paths` 为优先步道矩形数组。寻路采用八方向 A*，转角处检查两侧格子，再用可见性测试减少折点。渲染时沿折线移动，直接平滑成样条可能穿墙。
- 网格上限为含边界的 450 万格。大场地可调大 `cellSize`。网格建好后可反复查询，障碍变化时须重建。导航使用水平投影，桥下和桥面的重叠通道应分别建图。
- `tour.refresh(x, z)` 随移动更新路线，`tour.length` 给出剩余米数，不可达时为 `Infinity`。`tour.bearing(x, z)` 返回弧度，零角指向负 Z，顺时针为正。没有路线或已到达时返回 `null`。

## 步行和相机

```js
import { terrain, Body, Chase, stickMotion } from './index.mjs';

const grid = { width: 128, height: 128, left: -16, top: 16, cellsPerMetre: 4 };
const cells = grid.width * grid.height;
const land = terrain({ grid }, new Uint16Array(cells).fill(1600), new Uint8Array(cells).fill(249));
const player = new Body(land);
player.place({ xy: [0, 0], aim: [0, 5, 1.65] });
const camera = new Chase();
camera.start(player);
const dt = 1 / 60;
player.update(dt, stickMotion(0, -50, 100));
camera.step(player, dt);
const view = camera.view(player, 16 / 9, performance.now());
console.log(view, camera.pose(player));
```

角色模块沿用原工程的平面 XY 坐标。对应 Three.js 的位置为 `[player.x, player.ground + player.jumpHeight, -player.y]`。地面按行优先排列，从左上角向右、向下采样。高度为厘米数加 1600，零表示禁行。表面字节低 3 位为材质，高 5 位表示净空，单位 5 厘米，基准高度 1.75 米。

`player.update(dt, input)` 使用秒，接收 `forward`、`side`、`spin`、`run` 和 `crouch`。另有 `queueJump()` 与 `setBike(true)`。跟随镜头使用 `new Chase((x, y, height) => 是否碰撞)`，缺省场景为无碰撞。调用 `view` 的时间戳使用毫秒，返回世界坐标、俯仰弧度、垂直视角度数和画面偏移。返回 `null` 表示过于贴墙，应切到第一人称。`motion()` 和 `camera.pose(player)` 输出骨骼局部 XYZ 弧度以及根节点位移，绑定骨架由使用者提供。

## 地标与搜索

`framing(aspect, metres, heading, first, width)` 返回垂直视角度数及相对镜头距离。朝向偏角为弧度，正对目标时为 0。原工程两种构图的宽度参数为 0.668 和 0.535。

`matchesPlace(name, id, query, aliases)` 区分地图编号和楼栋号，支持中文数字、全角字符和可选的别名数组。例如 `matchesPlace('宿舍11栋', 2, '十一号楼')` 为真，搜索“1栋”不会误中“11栋”。

## 来源和测试

| 项目 | 提取的原始模块 | 公开版本的处理 |
| --- | --- | --- |
| 华南商贸职业学院 | nav.js | 沿用障碍距离场，支持不同长宽的网格 |
| 广东水利电力职业技术学院 | nav.js、entrance.js | 保留步道偏好、滚动队列和竖屏取景 |
| 广州华夏职业学院 | entrance.js | 提取楼号匹配，校区别名改由调用者传入 |
| 广东第二师范学院 | motion.mjs、chase.mjs | 保留步态、跟随镜头和近墙避让 |
| 广州应用科技学院 | body.mjs、routes.mjs | 提取地形、移动、跳跃骑行和目的地跟随逻辑 |

在本目录运行 `node --test`。测试使用合成地图和角色数据，包含不同障碍物布局、对角夹角、改道、跳跃落地和镜头遮挡。

此目录源码采用 **GPL-3.0-only**，完整条款见仓库根目录的 LICENSE。学校名称仅用于说明项目来源。学校标识、原始地图、照片、角色模型、录音及第三方库均未包含在这些模块中。
