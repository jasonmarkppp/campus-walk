// SPDX-License-Identifier: GPL-3.0-only
import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createNavigator } from '../navigation/index.mjs';
import { layout, places } from './campus.js';

const $ = (id) => document.getElementById(id);
const canvas = $('view');
const navigatorGrid = createNavigator(layout);
const clamp = T.MathUtils.clamp;
const scene = new T.Scene();
const aerial = new T.OrthographicCamera(-55, 55, 35, -35, 0.5, 450);
const eyes = new T.PerspectiveCamera(64, 1, 0.055, 200);
const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;
const orbit = new OrbitControls(aerial, canvas);
orbit.minZoom = 0.56;
orbit.maxZoom = 4;
orbit.minPolarAngle = 0.12;
orbit.maxPolarAngle = 1.37;
orbit.enableDamping = true;
orbit.dampingFactor = 0.14;
orbit.screenSpacePanning = false;
scene.add(new T.HemisphereLight(0xfffefd, 0xe4f4eb, 1.85));
const sun = new T.DirectionalLight(0xfff2db, 2.15);
sun.position.set(-42, 78, 52);
sun.castShadow = true;
sun.shadow.mapSize.setScalar(innerWidth < 650 ? 1024 : 2048);
Object.assign(sun.shadow.camera, { near: 5, far: 210, top: 64, bottom: -64, left: -66, right: 66 });
sun.shadow.normalBias = 0.055;
sun.shadow.bias = -0.00025;
sun.shadow.camera.updateProjectionMatrix();
scene.add(sun);
const ground = new T.Mesh(new T.PlaneGeometry(310, 310), new T.ShadowMaterial({ opacity: 0.13 }));
ground.rotation.x = -Math.PI / 2;
ground.position.y = -1.21;
ground.receiveShadow = true;
scene.add(ground);
const sky = new T.Color(0xccedfa);

let walk = false,
  running = false,
  selected = 0,
  next = 1,
  yaw = 0,
  pitch = 0.09;
let position = [...places[0].stand],
  route = [],
  step = 1,
  hold = 0,
  trail;
let stateText = '',
  simulationTime = 0;
const keys = new Set();
const stick = new T.Vector2();
const pinPos = new T.Vector3();
const markers = [];
const pinGroup = $('pins');
const cursor = new T.Mesh(
  new T.SphereGeometry(0.64, 16, 10),
  new T.MeshBasicMaterial({ color: 0x007a70 }),
);
scene.add(cursor);
let narrow = innerWidth / innerHeight < 0.75;
let dirty = true;
const invalidate = () => {
  dirty = true;
};
orbit.addEventListener('change', invalidate);
document.addEventListener('click', invalidate);
canvas.addEventListener('pointermove', invalidate);

function size() {
  const w = innerWidth,
    h = innerHeight,
    aspect = w / h;
  const wasNarrow = narrow;
  narrow = aspect < 0.75;
  const extent = Math.max(67, (narrow ? 86 : 109) / aspect);
  Object.assign(aerial, {
    left: (-extent * aspect) / 2,
    right: (extent * aspect) / 2,
    top: extent / 2,
    bottom: -extent / 2,
  });
  aerial.updateProjectionMatrix();
  eyes.aspect = aspect;
  eyes.updateProjectionMatrix();
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.8));
  renderer.setSize(w, h, false);
  if (wasNarrow !== narrow) frameCampus();
  invalidate();
}
function frameCampus() {
  orbit.reset();
  orbit.target.set(0, 3, 0);
  if (narrow) aerial.position.set(87, 210, 6);
  else aerial.position.set(15, 115, 161);
  aerial.zoom = 1;
  aerial.updateProjectionMatrix();
  orbit.update();
}
function startFacing(i) {
  const dest = places[i];
  const [x, y, z] = dest.look || dest.pin;
  const angle = Math.atan2(x - position[0], position[1] - z);
  yaw = angle;
  pitch = clamp(Math.atan2(y - 1.7, Math.hypot(x - position[0], z - position[1])) * 0.62, -0.45, 0.53);
}
function mode(isWalk) {
  walk = isWalk;
  document.body.classList.toggle('walk', walk);
  orbit.enabled = !walk;
  $('overview').setAttribute('aria-pressed', String(!walk));
  $('walking').setAttribute('aria-pressed', String(walk));
  $('help').lastElementChild.textContent = walk ? '方向键行走 · 拖动环顾' : '拖动旋转 · 滚轮缩放';
  $('in').hidden = $('out').hidden = walk;
  $('stick').hidden = !walk;
  pinGroup.hidden = walk;
  cursor.visible = !walk && Boolean(route.length);
  scene.background = walk ? sky : null;
  if (walk) startFacing(selected);
  keys.clear();
  stick.set(0, 0);
  $('stick').firstElementChild.style.transform = '';
  menu(false);
}
function menu(show) {
  $('places').hidden = !show;
  $('choose').setAttribute('aria-expanded', String(show));
}
function setPlay(value) {
  running = value;
  $('auto')
    .querySelector('use')
    .setAttribute('href', running ? '#stop' : '#play');
  $('auto').lastElementChild.textContent = running ? '暂停漫游' : '自动漫游';
  $('auto').setAttribute('aria-pressed', String(running));
}
function clearLine() {
  if (trail) {
    scene.remove(trail);
    trail.geometry.dispose();
    trail.material.dispose();
    trail = null;
  }
}
function pathLength() {
  let remaining = 0,
    a = position;
  for (let i = step; i < route.length; i++) {
    const b = route[i];
    remaining += Math.hypot(b[0] - a[0], b[1] - a[1]);
    a = b;
  }
  return remaining;
}
function info(message) {
  if (stateText !== message) {
    $('detail').textContent = stateText = message;
  }
}
function describe() {
  const len = pathLength();
  if (len > 0.1) info((running ? '步行中 · ' : '路线 · ') + Math.ceil(len) + ' 米');
  else if (hold > 0) info('已到达 · 欣赏沿途风景');
  else info(walk ? '拖动环顾 · 选择下一站' : '选择地标查看路线');
}
function select(i, automatic = false) {
  invalidate();
  if (!automatic) setPlay(false);
  selected = i;
  next = (i + 1) % places.length;
  const point = places[i];
  menu(false);
  $('title').textContent = point.name;
  markers.forEach(({ pin, choice }, j) => {
    pin.hidden = i === j;
    choice.setAttribute('aria-pressed', String(i === j));
  });
  route = navigatorGrid.route(position, point.stand);
  step = 1;
  hold = 0;
  clearLine();
  cursor.visible = false;
  if (!route.length) {
    setPlay(false);
    info('此处无法通行，请重置视角');
    return;
  }
  if (pathLength() > 0.1) {
    const points = route.map(([x, z]) => new T.Vector3(x, 0.19, z));
    const line = new T.CurvePath();
    for (let j = 1; j < points.length; j++) {
      if (points[j].distanceTo(points[j - 1]) > 0.001)
        line.add(new T.LineCurve3(points[j - 1], points[j]));
    }
    trail = new T.Mesh(
      new T.TubeGeometry(line, Math.ceil(pathLength() * 4), 0.14, 6, false),
      new T.MeshBasicMaterial({ color: 0x00877c }),
    );
    scene.add(trail);
    cursor.visible = !walk;
  } else {
    route = [];
    if (walk) startFacing(i);
  }
  describe();
}
function travel(dt) {
  if (hold > 0) {
    hold -= dt;
    if (hold <= 0) select(next, true);
    return;
  }
  let distance = dt * 4.2;
  while (distance > 0 && step < route.length) {
    const [a, b] = route[step],
      x = a - position[0],
      z = b - position[1],
      len = Math.hypot(x, z);
    if (len <= distance) {
      position = [a, b];
      distance -= len;
      step++;
    } else {
      position[0] += (x * distance) / len;
      position[1] += (z * distance) / len;
      const diff = Math.atan2(x, -z) - yaw;
      yaw += Math.atan2(Math.sin(diff), Math.cos(diff)) * (1 - Math.exp(-dt * 6));
      pitch *= Math.exp(-dt * 5);
      distance = 0;
    }
  }
  if (step >= route.length) {
    clearLine();
    route = [];
    hold = 2.2;
    startFacing(selected);
  }
  describe();
}
function walkByHand(dt) {
  const down = (k) => Number(keys.has(k));
  const forward = down('w') + down('arrowup') - down('s') - down('arrowdown') - stick.y;
  const right = down('d') + down('arrowright') - down('a') - down('arrowleft') + stick.x;
  if (!forward && !right) return;
  if (running) setPlay(false);
  if (route.length) {
    route = [];
    clearLine();
  }
  hold = 0;
  const amount = (3.7 * dt) / Math.max(1, Math.hypot(forward, right));
  const dx = amount * (Math.sin(yaw) * forward + Math.cos(yaw) * right);
  const dz = amount * (-Math.cos(yaw) * forward + Math.sin(yaw) * right);
  if (navigatorGrid.walkable([position[0] + dx, position[1]])) position[0] += dx;
  if (navigatorGrid.walkable([position[0], position[1] + dz])) position[1] += dz;
  const nearest = places.map((p) => Math.hypot(p.stand[0] - position[0], p.stand[1] - position[1]));
  const i = nearest.indexOf(Math.min(...nearest));
  if (selected !== i) {
    selected = i;
    next = (i + 1) % places.length;
    $('title').textContent = places[i].name;
    markers.forEach(({ pin, choice }, j) => {
      pin.hidden = j === i;
      choice.setAttribute('aria-pressed', String(j === i));
    });
  }
  info('自由步行 · 附近地标');
}
function updatePins() {
  aerial.updateMatrixWorld();
  for (const { pin, point } of markers) {
    if (pin.hidden) continue;
    pinPos.fromArray(point.pin).project(aerial);
    const x = ((1 + pinPos.x) * innerWidth) / 2,
      y = ((1 - pinPos.y) * innerHeight) / 2 - 7;
    pin.style.left = Math.round(x) + 'px';
    pin.style.top = Math.round(y) + 'px';
    pin.style.visibility =
      x < 38 || x > innerWidth - 38 || y < 40 || y > innerHeight - 40 ? 'hidden' : 'visible';
  }
}
function reset() {
  setPlay(false);
  position = [...places[0].stand];
  mode(false);
  frameCampus();
  select(0);
}
places.forEach((point, i) => {
  const pin = document.createElement('button');
  const choice = document.createElement('button');
  pin.className = 'pin';
  pin.textContent = choice.textContent = point.name;
  pin.onclick = choice.onclick = () => select(i);
  pinGroup.append(pin);
  $('places').append(choice);
  markers.push({ pin, choice, point });
});
$('choose').onclick = () => menu($('places').hidden);
$('overview').onclick = () => mode(false);
$('walking').onclick = () => mode(true);
$('reset').onclick = reset;
$('auto').onclick = () => {
  menu(false);
  if (running) {
    setPlay(false);
    return;
  }
  if (!route.length || pathLength() < 0.1) select(next, true);
  if (route.length) setPlay(true);
};
for (const [id, scale] of [
  ['in', 1.25],
  ['out', 0.8],
])
  $(id).onclick = () => {
    aerial.zoom = clamp(aerial.zoom * scale, orbit.minZoom, orbit.maxZoom);
    aerial.updateProjectionMatrix();
  };
if (!document.fullscreenEnabled) $('fullscreen').hidden = true;
$('fullscreen').onclick = async () => {
  try {
    await (document.fullscreenElement
      ? document.exitFullscreen()
      : document.documentElement.requestFullscreen());
  } catch {
    info('浏览器未允许全屏');
  }
};
document.addEventListener('fullscreenchange', () => {
  const full = !!document.fullscreenElement;
  $('fullscreen')
    .querySelector('use')
    .setAttribute('href', full ? '#exit' : '#full');
  $('fullscreen').title = full ? '退出全屏' : '进入全屏';
  $('fullscreen').setAttribute('aria-label', $('fullscreen').title);
});
window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    menu(false);
    setPlay(false);
  }
  if (!walk || e.metaKey || e.ctrlKey || e.altKey) return;
  const key = e.key.toLowerCase();
  if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(key)) {
    e.preventDefault();
    keys.add(key);
  }
});
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
window.addEventListener('blur', () => {
  keys.clear();
  stick.set(0, 0);
});
let pointer;
canvas.addEventListener('pointerdown', (e) => {
  menu(false);
  if (!walk) return;
  canvas.setPointerCapture(e.pointerId);
  pointer = [e.pointerId, e.clientX, e.clientY];
});
canvas.addEventListener('pointermove', (e) => {
  if (!walk || !pointer || pointer[0] !== e.pointerId) return;
  yaw += (e.clientX - pointer[1]) * 0.005;
  pitch = clamp(pitch - (e.clientY - pointer[2]) * 0.005, -1.22, 1.28);
  pointer = [e.pointerId, e.clientX, e.clientY];
});
canvas.addEventListener('lostpointercapture', () => {
  pointer = null;
});
const joystick = $('stick');
function shift(e) {
  const r = joystick.getBoundingClientRect();
  stick
    .set((e.clientX - r.left - r.width / 2) / 32, (e.clientY - r.top - r.height / 2) / 32)
    .clampLength(0, 1);
  joystick.firstElementChild.style.transform =
    'translate(' + stick.x * 32 + 'px,' + stick.y * 32 + 'px)';
}
joystick.onpointerdown = (e) => {
  joystick.setPointerCapture(e.pointerId);
  shift(e);
};
joystick.onpointermove = (e) => {
  if (joystick.hasPointerCapture(e.pointerId)) shift(e);
};
joystick.onlostpointercapture = () => {
  stick.set(0, 0);
  joystick.firstElementChild.style.transform = '';
};

let previous = 0;
function draw(ms) {
  const dt = clamp((ms - previous) / 1000, 0, 0.08);
  previous = ms;
  if (!walk) orbit.update();
  if (!dirty && !running && !keys.size && stick.lengthSq() === 0) return;
  dirty = false;
  if (walk) walkByHand(dt);
  if (running) travel(dt);
  if (walk) {
    simulationTime += dt;
    eyes.position.set(
      position[0],
      1.75 + (running && !hold ? 0.035 * Math.sin(simulationTime * 9) : 0),
      position[1],
    );
    eyes.rotation.set(pitch, -yaw, 0, 'YXZ');
    renderer.render(scene, eyes);
  } else {
    cursor.position.set(position[0], 0.7, position[1]);
    updatePins();
    renderer.render(scene, aerial);
  }
}
size();
reset();
window.addEventListener('resize', size);
new GLTFLoader().load(
  import.meta.env.BASE_URL + 'demo-campus.glb',
  (gltf) => {
    gltf.scene.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
      }
    });
    scene.add(gltf.scene);
    renderer.shadowMap.needsUpdate = true;
    invalidate();
    $('loading').hidden = true;
    renderer.setAnimationLoop(draw);
  },
  undefined,
  () => {
    $('loading').textContent = '模型加载失败，请检查 demo-campus.glb 后刷新页面';
  },
);
