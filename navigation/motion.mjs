// SPDX-License-Identifier: GPL-3.0-only
// Joint rotations are local XYZ (radians). The input phase is integrated
// from actual ground travel, shared by the sound, the feet and the camera.
const { PI, sin, cos, abs, acos, sqrt, min, max, atan2 } = Math;
const clamp = (v, a, b) => max(a, min(v, b)),
  mix = (a, b, t) => a + (b - a) * t;
const sm = (x) => ((x = clamp(x, 0, 1)), x * x * (3 - 2 * x));
function legCurve(c, gait, fast, duck) {
  const phase = (((c / PI) % 2) + 2) % 2;
  const stance = 0.92 - fast * 0.26 + duck * 0.06;
  const t = phase < stance ? phase / stance : 1 - (phase - stance) / (2 - stance);
  const back = phase >= stance;
  const swing = back ? sin(PI * t) : 0;
  const amp = (0.389 + 0.064 * fast - 0.147 * duck) * gait;
  // Roll the shoe onto the toe before it leaves the ground. The heel and
  // ball have different lever arms from the ankle.
  const tilt =
    gait *
    (!back
      ? 0.118 * (1 - sm(t * 6)) - (0.256 + fast * 0.46) * sm((t - 0.71) / 0.29)
      : 0.118 - (0.375 + fast * 0.46) * sm((t - 0.262) / 0.54));
  let lift = sin(abs(tilt)) * (tilt >= 0 ? 0.083 : 0.162) + 0.091 * (cos(tilt) - 1);
  lift += gait * swing * (0.097 + 0.181 * fast - 0.038 * duck) * (0.941 + 0.321 * (t - 0.55));
  const z = amp * (2 * (back ? sm(t) : t) - 1) + (0.049 + fast * 0.116) * swing * gait;
  return { z, tilt, lift };
}
export function motion({
  step = 0,
  walk = 0,
  run = 0,
  duck = 0,
  air = 0,
  rise = 0,
  settle = 0,
  breath = 0,
  turn = 0,
  under = null,
} = {}) {
  const p = {},
    set = (name, x, y = 0, z = 0) => {
      p[name] = [x, y, z];
    };
  const cyc = cos(step),
    sw = sin(step),
    swing = walk * (1 - air),
    jolt = cos(step * 2) * swing;
  const hipBack = duck * 0.137 + settle * 0.047 + 0.007;
  const bob = 0.0105 * swing * (1 - jolt) - 0.019 * settle;
  let h = 0.892 - 0.305 * duck - 0.105 * settle + 0.002 * breath + bob;
  const feet = [];
  for (const s of [-1, 1]) {
    let { z, tilt, lift } = legCurve(step + (s < 0 ? PI : 0), walk, run, duck);
    z += s * 0.032 * (1 - walk);
    z = mix(z, s > 0 ? -0.212 - 0.074 * rise : 0.282 - 0.081 * rise, air);
    tilt = mix(tilt, s > 0 ? -0.209 + 0.06 * rise : -0.682 + 0.25 * rise, air);
    lift = mix(lift, s > 0 ? 0.156 + 0.064 * rise : 0.231 - 0.032 * rise, air);
    const ground = under ? under(s * 0.112, z) : 0;
    const ankle = 0.096 + lift + ground;
    z -= hipBack;
    feet.push({ z, tilt, ankle, s });
    // Limit the pelvis by whichever foot is currently supporting the weight.
    h = min(h, ankle + sqrt(max(0.185, 0.8115 * 0.8115 - z * z)));
  }
  const lean = 0.046 + 0.062 * swing + 0.166 * run + 0.515 * duck + 0.115 * air + 0.222 * settle;
  const twist = swing * (cyc * 0.093 + sw * 0.051) * (1 + 0.52 * run) + 0.131 * air;
  const roll = 0.029 * sw * swing - 0.081 * turn;
  p.shift = [-0.017 * sin(step - 0.34) * swing + 0.003, 0.0 + h - 0.91, hipBack];
  set('Hips', 0, 0, 0);
  set('Chest', -lean, twist, roll);
  set('Neck', lean * 0.48, -twist * 0.49, -roll * 0.36);
  set(
    'Head',
    lean * 0.48 - 0.025 + 0.014 * breath + 0.069 * duck,
    -twist * 0.39 - 0.22 * turn,
    -roll * 0.51 - 0.023,
  );
  set(
    'Rucksack',
    -0.043 - 0.065 * run - 0.049 * air - 0.052 * jolt + 0.029 * sw * swing,
    -0.18 * twist,
    roll * 0.3,
  );
  for (const { z, tilt, ankle, s } of feet) {
    const side = s < 0 ? 'R' : 'L',
      a = 0.406,
      b = 0.408,
      d = h - ankle;
    const knee = -acos(clamp((d * d + z * z - a * a - b * b) / (2 * a * b), -1, 1));
    const thigh = atan2(-z, d) - atan2(b * sin(knee), a + b * cos(knee));
    set('Thigh' + side, thigh, 0, 0.016 * s + 0.037 * sin(step) * swing);
    set('Calf' + side, knee);
    set('Foot' + side, tilt - thigh - knee, -s * 0.072, -0.016 * s - 0.033 * sin(step) * swing);
    // The arm on the same side as the advancing foot swings backwards.
    const phase = s * cos(step + 0.27);
    let elbow =
      0.255 + 0.147 * swing + 0.744 * run + 0.643 * duck + 0.029 * breath - 0.095 * phase * swing;
    let arm = lean - 0.167 - 0.42 * run - 0.051 * duck - phase * (0.439 + 0.286 * run) * swing;
    arm = mix(arm, lean - 0.171 + s * 0.566 + rise * 0.293, air);
    elbow = mix(elbow, 0.81 - 0.172 * s, air);
    set(
      'UpperArm' + side,
      arm,
      s * (0.029 + 0.055 * run),
      s * (0.028 + 0.083 * run + 0.099 * duck + 0.663 * air),
    );
    set(
      'LowerArm' + side,
      elbow,
      s * (0.019 + 0.151 * run + 0.276 * duck),
      -s * (0.053 + 0.055 * run),
    );
    set('Hand' + side, -0.073 - 0.075 * run, 0, 0.034 * s);
  }
  return p;
}
