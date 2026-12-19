# 校园漫游 · Campus Walk

一个能在浏览器里逛的三维校园。可以从空中选择地标，沿规划好的路线穿过广场，也可以切到第一人称，自己走到教学楼、图书馆、凉亭、校门和篮球场。

![校园漫游的浏览器实机画面，中央是喷泉，周围分布着教学楼、图书馆和球场](docs/campus.png)

从五个校园漫游项目中整理出可复用的程序化建模、寻路和镜头代码。示例使用虚构校园，附带完整生成脚本和一个约 2.2 MiB 的 GLB。运行示例无需学校素材、地图服务、账号或 API 密钥。

## 在本机运行

准备 Node.js 22.12 以上版本、npm 和支持 WebGL 2 的浏览器。推荐 Node.js 24。

```sh
git clone https://github.com/jasonmarkppp/campus-walk.git
cd campus-walk
npm ci
npm run dev
```

用浏览器打开终端显示的本地地址。首次运行时无需安装 Blender 或 Python。

| 操作 | 方法 |
| --- | --- |
| 浏览地图 | 在鸟瞰模式拖动旋转，使用滚轮、双指或右侧按钮缩放 |
| 规划路线 | 点选地标，或点击底栏的位置图标，在列表中选择目的地 |
| 自动漫游 | 点击「自动漫游」沿推荐路线前进，再次点击暂停。可以在走动时切换视角 |
| 自由步行 | 切到「步行」，用方向键、WASD 或屏幕摇杆移动，拖动画面环顾四周 |
| 重新开始 | 点击右下角的定位按钮，回到中心喷泉的鸟瞰视角 |

## 换成自己的校园

1. 在 [campus_modeling](campus_modeling/README.md) 中调整教学楼、绿化和道路。也可以直接用自己有权使用的场景替换 `public/demo-campus.glb`。模型采用米制，导入 Three.js 后 Y 轴向上。
2. 在 [src/campus.js](src/campus.js) 设置地图范围、障碍和步道。地标的 `pin` 是标签的三维锚点，`stand` 是可行走的地面坐标 `[x, z]`。把坐标放在门前，避开建筑内部。
3. 运行 `npm test` 检查地标的双向可达性和寻路逻辑。替换模型后也要实际步行复核。寻路使用二维网格，室内楼层、立交和可穿行的架空层需要单独建图。

### 重新生成示例模型

以下命令会替换示例 GLB，使用 Python 3.10 或更新版本，只需标准库。可选的 Blender 脚本见[模型说明](campus_modeling/README.md)。

```sh
python campus_modeling/build.py public/demo-campus.glb
```

### 只使用算法

[navigation](navigation/README.md) 中的 ES 模块可独立使用。示例包含带有步道偏好的 A* 寻路、地标跟随、运动控制器和镜头避障。网页演示使用了寻路模块，其余组件可按项目需要接入。

```js
import { createNavigator } from './navigation/index.mjs';
import { layout, places } from './src/campus.js';

const nav = createNavigator(layout);
const [fountain, hall] = places;
const route = nav.route(fountain.stand, hall.stand);
console.log(route);
```

## 测试与构建

```sh
npm test
npm run build
npm run preview
```

测试覆盖六个地标间的 30 条有向路线、南侧围墙、边界、障碍和相机行为。构建产物位于 `dist/`，请通过 HTTP 服务预览。完整项目无需后端。

## 许可

Copyright © 2026 jasonmarkppp

项目代码和原创演示模型采用 [GNU GPL 第 3 版](LICENSE)（SPDX `GPL-3.0-only`）。允许使用、修改和商业使用。分发本程序或受 GPL 约束的修改版时，请保留版权与许可声明，按 GPLv3 提供对应源代码。分发网页构建产物时，可在同一下载页面提供该版本完整源码和许可文本。项目按现状提供，不附带担保。

[Three.js](public/THREE-LICENSE.txt) 采用 MIT 许可。其他第三方依赖沿用各自的许可。学校名称仅在模块说明中用于说明代码来源。真实校区工程、校徽、照片、录音、交付视频及部署配置均未收录。
