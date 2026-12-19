# 校园模型生成示例

这个虚构校园由 Python 生成。教学楼、图书馆、球场、喷泉、凉亭和树木都来自程序化网格，颜色写入顶点。生成的 GLB 不依赖贴图目录、校方资料、字体或网络。

## 生成模型

使用 Python 3.10 或更新版本，在本目录执行以下命令。生成 GLB 只用到标准库。已有同名 GLB 会被替换。

```sh
python build.py demo-campus.glb
```

可将 GLB 直接导入 Blender 或兼容 glTF 2.0 的查看器。如果需要带镜头与阳光的工程文件，在能找到 Blender 的命令行中执行以下命令。经 Blender 5.2 LTS 验证。请选用尚不存在的工程和预览文件名。

```sh
blender --background --factory-startup --python-exit-code 1 --python blender_scene.py -- demo-campus.glb demo-campus.blend --render preview.png
```

去掉 `--render preview.png` 可以跳过预览渲染。

## 调整自己的模型

1. 在 `scene.py` 的 `build()` 中将 `teaching_hall()` 改为 `teaching_hall(floors=4)`，再运行生成命令。各层窗洞、立柱和屋顶会随楼高调整。
2. 在 `scene.py` 的 `plantings()` 中修改植被的位置、角度和大小。相同类型的植被共享网格。树冠和枝叶生成器位于 `plants.py`。
3. 在 `build.py` 的 `PALETTE` 中调整材质色号。请保留 `COLOR_0` 顶点色，在查看器中启用顶点色与光照。
4. 在 `details.py` 中复用幕墙、窗格、门厅、坡屋顶和球场组件。每个组件应在 `geometry.part()` 上下文里生成。`geometry.at()` 支持嵌套局部坐标变换，角度用度数表示。

## 坐标与尺度

模型单位为米，地块约 96 × 76 米。建模采用 Z 轴向上，写入 GLB 时由 `(x, y, z)` 转为 `(x, z, -y)`。下表是 GLB 在 Three.js 中的水平坐标，地面高度约为 0。

| 地点 | X | Z |
| --- | ---: | ---: |
| 校门 | 0 | 30 |
| 中央喷泉 | 0 | 0 |
| 教学楼正门 | 0 | -12 |
| 图书馆东入口 | -24 | -2 |
| 篮球场中心 | 26 | 3 |
| 休息亭 | -22 | 20 |

这是适合外部浏览的视觉模型，未设置室内空间、碰撞体或寻路网格。

## 许可

示例源代码与随附的原创演示模型使用 GPL-3.0-only 许可。
