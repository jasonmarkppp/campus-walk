# SPDX-License-Identifier: GPL-3.0-only
"""Write a self-contained glTF 2.0 binary with shared vegetation meshes."""
import argparse
import json
import math
from pathlib import Path
from struct import pack

import geometry
import plants
import scene

PALETTE = {
    "Lawn": "94bb5a", "Hedge": "548934", "Paving": "e0cdb5", "Sand": "d6ac79",
    "Stone": "bc9c7f", "StoneEdge": "fff0ce", "Ivory": "f5dfb9", "Brick": "e1aa76",
    "Steel": "a9492f", "TileRoof": "c95633", "Clay": "e97849", "Roof": "a84a35",
    "RoofLight": "f6d8af", "Slate": "2e4248", "LightMetal": "9cacac", "DarkMetal": "374143",
    "Bronze": "a96529", "Timber": "ae6c39", "Quartz": "efe2c8", "Seam": "58656a",
    "Alu": "b6bdb3", "Silver": "d8d9d3", "Shade": "394752", "Mullion": "27414c",
    "Window": "437477", "Window1": "44616a", "Window2": "5d8992", "Window3": "315158",
    "Window4": "709697", "Glass": "47727a", "GlassSky": "78acad", "GlazeLow": "285863",
    "Cyan": "ed8653", "CourtWhite": "fffcea", "CourtDark": "6f9a83", "StadiumRed": "d9683c",
    "CourtMint": "89ccc9", "CourtGreen": "428f79", "CourtBlue": "518ea9",
    "CourtSea": "3d8988", "CourtYellow": "f4c86b", "CourtPink": "e0928c",
    "RedBanner": "b34a32", "Wire": "275553", "Net": "f3edde", "Safety": "b84828",
    "Water": "34bdc1", "Spray": "acf4e7", "Lamp": "fff7ca",
}


def rgba(paint):
    """glTF COLOR_0 is linear, even when stored as unsigned bytes."""
    value = paint[1:] if paint.startswith("#") else PALETTE[paint]
    def linear(b):
        c = b/255
        c = c/12.92 if c < .04045 else ((c+.055)/1.055)**2.4
        return round(255*c)
    return bytes([*(linear(x) for x in bytes.fromhex(value)), 255])


def mesh_faces(builder):
    slots = list(builder.slots)
    points = list(zip(*[iter(builder.v)]*3))
    stops = [*builder.starts[1:], len(builder.idx)]
    for start, end, material in zip(builder.starts, stops, builder.mats):
        yield [points[k] for k in builder.idx[start:end]], slots[material]


def plant_faces(kind):
    for vertices, triangles, color in plants.make(kind, 12):
        for tri in triangles:
            yield [vertices[i] for i in tri], color


class GLB:
    def __init__(self):
        self.blob = bytearray()
        self.views = []
        self.accessors = []
        self.meshes = []
        self.nodes = []

    def accessor(self, data, target, component, shape, count, **extras):
        while len(self.blob) % 4:
            self.blob.append(0)
        self.views.append(dict(buffer=0, byteOffset=len(self.blob), byteLength=len(data), target=target))
        self.blob.extend(data)
        self.accessors.append(dict(bufferView=len(self.views)-1, componentType=component,
                                   count=count, type=shape, **extras))
        return len(self.accessors)-1

    def add_mesh(self, name, faces):
        positions, normals, colors = bytearray(), bytearray(), bytearray()
        indices, points, lookup = [], [], {}
        for polygon, color in faces:
            # Convert authored Z-up space to right-handed Y-up.
            polygon = [(x, z, -y) for x, y, z in polygon]
            a, b, c = polygon[:3]
            u = [b[i]-a[i] for i in range(3)]
            v = [c[i]-a[i] for i in range(3)]
            cross = [u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3)]
            norm = math.hypot(*cross)
            if norm < 1e-10:
                continue
            normal = pack("<3f", *(c/norm for c in cross))
            tint = rgba(color)
            face = []
            for point in polygon:
                key = (point, normal, tint)
                if key not in lookup:
                    lookup[key] = len(points)
                    points.append(point)
                    positions.extend(pack("<3f", *point))
                    normals.extend(normal)
                    colors.extend(tint)
                face.append(lookup[key])
            for j in range(2, len(face)):
                indices.extend((face[0], face[j-1], face[j]))
        count = len(points)
        attributes = dict(
            POSITION=self.accessor(positions, 34962, 5126, "VEC3", count,
                                   min=list(map(min, zip(*points))), max=list(map(max, zip(*points)))),
            NORMAL=self.accessor(normals, 34962, 5126, "VEC3", count),
            COLOR_0=self.accessor(colors, 34962, 5121, "VEC4", count, normalized=True),
        )
        fmt, component = ("H", 5123) if count < 65535 else ("I", 5125)
        triangles = self.accessor(pack(f"<{len(indices)}{fmt}", *indices), 34963,
                                  component, "SCALAR", len(indices))
        self.meshes.append(dict(name=name, primitives=[dict(attributes=attributes, indices=triangles, material=0)]))
        return len(self.meshes)-1

    def write(self, path):
        model = dict(
            asset={"version": "2.0", "generator": "Campus modeling example"},
            scene=0, scenes=[dict(nodes=list(range(len(self.nodes))))],
            materials=[dict(name="Matte", doubleSided=True,
                            pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8))],
            meshes=self.meshes, nodes=self.nodes, accessors=self.accessors,
            bufferViews=self.views, buffers=[dict(byteLength=len(self.blob))],
        )
        data = json.dumps(model, separators=(",", ":"), allow_nan=False).encode()
        data += b' ' * (-len(data) % 4)
        self.blob.extend(b'\x00' * (-len(self.blob) % 4))
        with path.open("wb") as output:
            output.write(pack("<4sII", b"glTF", 2, 28+len(data)+len(self.blob)))
            output.write(pack("<I4s", len(data), b"JSON"))
            output.write(data)
            output.write(pack("<I4s", len(self.blob), b"BIN\x00"))
            output.write(self.blob)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path, default=Path("demo-campus.glb"))
    path = parser.parse_args().destination
    if path.suffix.lower() != ".glb":
        parser.error("Choose a .glb destination.")
    scene.build()
    model = GLB()
    for builder in geometry.MESH:
        idx = model.add_mesh(builder.name, mesh_faces(builder))
        model.nodes.append(dict(mesh=idx, name=builder.name))
    trees = {}
    for i, (kind, x, y, angle, scale) in enumerate(scene.plantings()):
        if kind not in trees:
            trees[kind] = model.add_mesh(kind, plant_faces(kind))
        half = math.radians(angle)/2
        model.nodes.append(dict(name=f"{kind}-{i:03}", mesh=trees[kind],
                                translation=[x, 0, -y], scale=[scale]*3,
                                rotation=[0, math.sin(half), 0, math.cos(half)]))
    model.write(path)
    print(f"{len(model.nodes)} objects, {len(model.meshes)} meshes, {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
