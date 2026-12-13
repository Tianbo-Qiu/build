// N-704. The rig, fittings and texture coordinates come from scripts/robot.py.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RGBELoader } from "three/addons/loaders/RGBELoader.js";

const rad = Math.PI / 180;
// Allow for timer jitter: a frame 4 ms early still counts as on time.
const IDLE_FRAME = 1000 / 30 - 4;
const { clamp, smoothstep } = THREE.MathUtils;

for (const root of document.querySelectorAll("[data-robot3d]")) observe(root);

function observe(root) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let active = false, started = false, robot;
  function update() {
    // The stills are renders of the neutral pose. No model download or
    // WebGL context is necessary for readers who prefer reduced motion.
    const visible = active && !document.hidden && !reduced.matches;
    if (reduced.matches) root.classList.remove("robot3d--ready");
    if (visible && !started) {
      started = true;
      boot(root).then(result => {
        robot = result;
        update();
      }).catch(error => console.warn("Using the still robot", error));
    }
    robot?.setVisible(visible);
  }
  new IntersectionObserver(([entry]) => {
    active = entry.isIntersecting;
    update();
  }).observe(root);
  document.addEventListener("visibilitychange", update);
  reduced.addEventListener("change", update);
}

async function boot(root) {
  const canvas = root.querySelector("canvas");
  const system = matchMedia("(prefers-color-scheme: dark)");
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-.665, .665, .665, -.665, 1, 4);
  camera.position.set(0, 1, 2.25);

  const key = new THREE.DirectionalLight(0xfff3de);
  key.position.set(-2.4, 3.55, 1.35);
  key.target.position.y = 1;
  key.castShadow = true;
  const shadow = key.shadow;
  shadow.mapSize.setScalar(1024);
  shadow.radius = 2.8;
  Object.assign(shadow.camera, { left: -.82, right: .82, top: .88, bottom: -.9, near: 2, far: 5 });
  shadow.camera.updateProjectionMatrix();
  shadow.normalBias = .0019;
  shadow.bias = -.00025;
  const rim = new THREE.DirectionalLight(0xadd5ff);
  rim.position.set(1.8, .92, -1.15);
  scene.add(key, key.target, rim);

  let visible = false, lost = false, frame = 0, previous = 0;
  // The renderer reinstates its own GL resources on restore. Keep the
  // original HDR pixels available so the environment can be rebuilt too.
  canvas.addEventListener("webglcontextlost", event => {
    event.preventDefault();
    lost = true;
    stop();
    root.classList.remove("robot3d--ready");
  });
  canvas.addEventListener("webglcontextrestored", () => {
    lost = false;
    schedule();
  });

  const draco = new DRACOLoader().setDecoderPath(root.dataset.draco);
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const [model, hdr] = await Promise.all([
    loader.loadAsync(root.dataset.model).finally(() => draco.dispose()),
    new RGBELoader().loadAsync(root.dataset.studio).catch(() => null),
  ]);
  if (hdr) {
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = hdr;
    scene.environmentRotation.y = -.68;
  } else {
    scene.add(new THREE.HemisphereLight(0xfffaff, 0x777889, 1.25));
  }
  scene.add(model.scene);
  const { pose, flex } = finishModel(model.scene);
  const motion = new Motion();
  function theme() {
    const choice = document.documentElement.dataset.theme;
    const dark = choice ? choice === "dark" : system.matches;
    renderer.toneMappingExposure = dark ? .89 : .98;
    scene.environmentIntensity = dark ? .44 : .56;
    key.intensity = dark ? 3.45 : 3.65;
    rim.intensity = dark ? 4.6 : 2.5;
    schedule();
  }
  new MutationObserver(theme).observe(document.documentElement, { attributeFilter: ["data-theme"] });
  system.addEventListener("change", theme);
  theme();

  // Phones at 3x have small canvases, so full density costs about what 2x
  // does on a desktop. The slow-frame check below steps down if needed.
  let ratio = Math.min(devicePixelRatio, 3);
  function resize() {
    const width = root.clientWidth;
    if (!width) return;
    renderer.setDrawingBufferSize(width, width, ratio);
    schedule();
  }
  new ResizeObserver(resize).observe(root);
  resize();

  function aim(event) {
    if (!visible) return;
    const rect = canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - .5;
    const y = (event.clientY - rect.top) / rect.height - .323;
    // Ease into the stops. Limit the tilt on diagonal turns to clear the collar.
    motion.track(30 * Math.tanh(2.15*x), 12 * Math.tanh(2.95*y));
    schedule();
  }
  addEventListener("pointermove", event => {
    if (event.pointerType !== "touch") aim(event);
  }, { passive: true });
  canvas.addEventListener("pointerdown", aim, { passive: true });

  function schedule() {
    if (!frame && visible && !lost) frame = requestAnimationFrame(tick);
  }
  function stop() {
    cancelAnimationFrame(frame);
    frame = previous = 0;
  }

  let slow = 0;
  function tick(now) {
    frame = 0;
    const elapsed = previous ? now - previous : 0;
    // Once the head is still, only the breathing moves. It needs no more
    // than 30 frames a second.
    const idle = motion.settled();
    if (idle && previous && elapsed < IDLE_FRAME) {
      schedule();
      return;
    }
    previous = now;
    // Ignore isolated stalls. Step down only after sustained slow frames
    // at the full frame rate.
    if (!idle && elapsed > 36 && elapsed < 250) slow++;
    else slow = Math.max(0, slow - 1);
    if (slow >= 24 && ratio > 1) {
      ratio = Math.max(1, ratio - .5);
      slow = 0;
      resize();
    }
    motion.step(now, Math.min(.066, elapsed / 1000));
    pose(motion);
    flex.value = motion.sway.value;
    renderer.render(scene, camera);
    if (lost) return;
    root.classList.add("robot3d--ready");
    schedule();
  }

  return {
    setVisible(value) {
      visible = value;
      if (visible) {
        motion.reset();
        schedule();
      } else stop();
    },
  };
}

// Closed-form critically damped spring. Each axis keeps its own velocity
// through a reversal, independent of the display's refresh rate.
class Spring {
  constructor(rate) {
    this.rate = rate;
    this.value = this.speed = 0;
  }
  step(target, dt) {
    const error = this.value - target;
    const slope = this.speed + this.rate * error;
    const decay = Math.exp(-this.rate * dt);
    this.value = target + (error + slope * dt) * decay;
    this.speed = (this.speed - this.rate * slope * dt) * decay;
  }
}

// Minimum-jerk easing. Speed rises and falls in a bell, as in a head turn.
const ease = s => s * s * s * (10 - 15 * s + 6 * s * s);

class Motion {
  constructor() { this.reset(); }
  reset() {
    this.yaw = new Spring(12);
    this.pitch = new Spring(11);
    this.neck = new Spring(9);
    this.nod = new Spring(8);
    this.body = new Spring(6);
    this.sway = new Spring(13);
    this.tracking = false;
    this.targetYaw = this.targetPitch = 0;
    this.move = null;
    this.breath = 0;
    // Start at rest, matching the still image shown before the first frame.
    this.phase = 0;
    this.period = 4.6;
    this.next = performance.now() + 1500 + Math.random() * 1500;
  }
  // Glide the target along an eased path. Larger turns take longer.
  look(yaw, pitch, now) {
    pitch *= 1 - .34 * (yaw / 30) ** 2;
    const from = [this.targetYaw, this.targetPitch];
    const size = Math.hypot(yaw - from[0], pitch - from[1]);
    const time = (320 + 12 * size) * (.9 + .2 * Math.random());
    this.move = { from, to: [yaw, pitch], start: now, time };
    this.tracking = false;
    this.yaw.rate = 12;
    this.pitch.rate = 11;
  }
  // The pointer sets the target directly, so the head follows at once.
  track(yaw, pitch) {
    this.move = null;
    this.tracking = true;
    this.yaw.rate = 11;
    this.pitch.rate = 10;
    this.targetYaw = yaw;
    this.targetPitch = pitch * (1 - .34 * (yaw / 30) ** 2);
    this.next = performance.now() + 3500;
  }
  // Rest facing forward, glance away, then usually come back. Holds are
  // measured from the end of each move.
  glance(now) {
    const yaw = this.targetYaw;
    const side = Math.random() < .5 ? -1 : 1;
    const choice = Math.random();
    let hold;
    if (Math.abs(yaw) < 6) {
      // Look down over a shoulder, keeping the case clear of the hood.
      if (choice < .3) this.look(side * (21 + Math.random() * 7), 10 + Math.random() * 2, now);
      else this.look(side * (10 + Math.random() * 18), Math.random() * 14 - 9, now);
      hold = 1400 + Math.random() * 2200;
    } else if (choice < .2) {
      // Follow up on the same spot with a smaller adjustment.
      this.look(yaw * .76 + Math.random() * 10 - 5, Math.random() * 12 - 6, now);
      hold = 900 + Math.random() * 1500;
    } else if (choice < .32) {
      this.look(-Math.sign(yaw) * (10 + Math.random() * 16), Math.random() * 14 - 9, now);
      hold = 1400 + Math.random() * 2000;
    } else {
      this.look(Math.random() * 4 - 2, Math.random() * 3 - 1, now);
      hold = 2500 + Math.random() * 4500;
    }
    this.next = now + this.move.time + hold;
  }
  settled() {
    return !this.move &&
      Math.abs(this.yaw.value - this.targetYaw) < .04 &&
      Math.abs(this.pitch.value - this.targetPitch) < .04 &&
      Math.abs(this.neck.speed) + Math.abs(this.nod.speed) + Math.abs(this.body.speed) < .12 &&
      Math.abs(this.sway.value) < .0001;
  }
  step(now, dt) {
    if (now >= this.next) this.glance(now);
    if (this.move) {
      const { from, to, start, time } = this.move;
      const t = Math.min(1, (now - start) / time);
      const e = ease(t);
      this.targetYaw = from[0] + (to[0] - from[0]) * e;
      this.targetPitch = from[1] + (to[1] - from[1]) * e;
      if (t === 1) this.move = null;
    }
    this.yaw.step(this.targetYaw, dt);
    this.pitch.step(this.targetPitch, dt);
    const yaw = this.yaw.value;
    this.neck.step(yaw * .56, dt);
    this.nod.step(this.pitch.value * .48, dt);
    const follow = this.tracking ? .39 * smoothstep(Math.abs(yaw), 6, 26) : .15;
    this.body.step(yaw * follow, dt);
    this.sway.step(clamp(-this.yaw.speed * .000045, -.012, .012), dt);
    // Breathe in over 40% of each cycle and out over the rest, in
    // millimetres. Each cycle takes a slightly different time.
    this.phase += dt / this.period;
    if (this.phase >= 1) {
      this.phase -= 1;
      this.period = 4.2 + Math.random();
    }
    const p = this.phase;
    this.breath = 2.6 * (p < .4 ? smoothstep(p, 0, .4) : 1 - smoothstep(p, .4, 1));
  }
}

function finishModel(model) {
  const flex = { value: 0 };
  const bones = {};
  model.traverse(o => {
    if (o.isBone) bones[o.name] = o;
    if (!o.isMesh) return;
    o.frustumCulled = false;
    o.castShadow = o.receiveShadow = true;
    const m = o.material;
    if (m.map) {
      m.map.anisotropy = 4;
      m.toneMapped = false;
      o.receiveShadow = m.name !== "Phosphor";
      surfaceDetail(m);
    }
    if (m.name in cloths) o.material = fabric(m);
    if (m.name in sleeves) sleeve(m);
    if (m.name === "Graphite") m.envMapIntensity = .52;
    if (m.name === "Locator LEDs") m.emissive.setRGB(.95, 3.4, 8);
    if (o.name.startsWith("Bundle")) {
      // Shared finishes also occur on the rigid housing. Keep the sleeve
      // and add the flex.
      o.material = m.clone();
      const sleeved = m.onBeforeCompile, key = m.customProgramCacheKey();
      o.material.customProgramCacheKey = () => "bundle " + key;
      o.material.onBeforeCompile = (shader, renderer) => {
        sleeved.call(m, shader, renderer);
        shader.uniforms.uFlex = flex;
        shader.vertexShader = "uniform float uFlex;\n" + shader.vertexShader
          .replace("#include <skinning_vertex>", `#include <skinning_vertex>
            transformed.x += uFlex * (1. - dot(skinWeight, skinWeight)) * 1.6;`);
      };
    }
  });
  model.updateMatrixWorld(true);
  const { Body, Neck, Head } = bones;
  indicators(Head);
  const shoulderHeight = Body.position.y, headHeight = Head.position.y;
  const rest = [Body, Neck, Head].map(b => b.quaternion.clone());
  const angles = new THREE.Euler(0, 0, 0, "YXZ");
  const parent = new THREE.Quaternion();
  function turn(bone, index, yaw, pitch, roll) {
    angles.set(pitch * rad, yaw * rad, roll * rad);
    bone.quaternion.setFromEuler(angles);
    if (bone !== Body) bone.quaternion.premultiply(parent);
    bone.quaternion.multiply(rest[index]);
  }
  // Head and Neck are siblings under Body in robot_web.blend. Subtract
  // the torso turn once so the gaze stays on target as the shoulders settle.
  function pose(s) {
    // Raise the jacket with each breath. Let the neck absorb most of it.
    Body.position.y = shoulderHeight + s.breath * .001;
    Head.position.y = headHeight - s.breath * .00075;
    turn(Body, 0, s.body.value, 0, 0);
    parent.copy(Body.quaternion).invert();
    turn(Neck, 1, s.neck.value, s.nod.value, -s.neck.value * .035);
    turn(Head, 2, s.yaw.value, s.pitch.value, -s.yaw.value * .105);
  }
  return { pose, flex };
}

// Tiny light wells in the panel, with optical bloom attached to the head.
function indicators(head) {
  const c = document.createElement("canvas");
  c.width = c.height = 96;
  const ctx = c.getContext("2d");
  const g = ctx.createRadialGradient(48, 48, 0, 48, 48, 48);
  g.addColorStop(0, "#a7eaffae");
  g.addColorStop(.21, "#55baff62");
  g.addColorStop(.56, "#318aff16");
  g.addColorStop(1, "#318aff00");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 96, 96);
  const material = new THREE.MeshBasicMaterial({
    map: new THREE.CanvasTexture(c), blending: THREE.AdditiveBlending,
    transparent: true, depthWrite: false, toneMapped: false,
  });
  const quad = new THREE.PlaneGeometry();
  // Construction coordinates from monitor() in the Blender export script.
  for (const [x, y, z, w, h] of [
    [338, 44, 22, 58, 113], [371, 353, 188, 51, 98],
    [779, 141, 109, 101, 62], [679, 614, 177, 127, 32],
  ]) {
    const light = new THREE.Mesh(quad, material);
    const row = 161 + (y < 213 ? .72 : .9) * (y - 213);
    light.position.set((x - 642) * .0009, (454 - row) / 1000, z * .0009);
    light.scale.set(w / 1000, h / 1000, 1);
    head.add(light);
  }
}

// Each cloth has its own weave, drawn in the rest frame, and a sheen: the
// soft brightening where fibres catch light that skims the surface. Larger
// folds, seams, shadowing, and all pocket and strap hardware come from the
// geometry. Sheen colours are what a fibre reflects at a grazing angle.
const cloths = {
  Ripstop: { weave: "grid", sheen: .55, sheenRoughness: .5, sheenColor: 0xfffbf2 },
  Yoke: { weave: "grid", sheen: .55, sheenRoughness: .5, sheenColor: 0x7d9fe6 },
  Ochre: { weave: "grid", sheen: .35, sheenRoughness: .5, sheenColor: 0xffb547 },
  "Harness cloth": { weave: "twill", sheen: .7, sheenRoughness: .35, sheenColor: 0x6b6b78 },
  Fleece: { weave: "pile", sheen: 1, sheenRoughness: .85, sheenColor: 0x57535f },
};

const weaves = {
  // Ripstop: a square grid of heavier threads over fine dye variation.
  grid: `
    vec2 uv = st * vec2(218., 201.);
    vec2 wave = cos(6.283185 * uv) * (1. - smoothstep(vec2(.25), vec2(.51), fwidth(uv)));
    diffuseColor.rgb *= 1. + grain*.11 + .024*(wave.x + wave.y);
    normal = normalize(normal + vec3(.025*wave + grain*vec2(.07,-.05), 0.));`,
  // Webbing: diagonal twill ribs, which read the same on vertical straps
  // and horizontal bands.
  twill: `
    float d = (st.x + st.y) * 130.;
    float rib = cos(6.283185 * d) * (1. - smoothstep(.25, .51, fwidth(d)));
    diffuseColor.rgb *= 1. + grain*.08 + .06*rib;
    normal = normalize(normal + vec3(vec2(.03*rib) + grain*vec2(.04,-.03), 0.));`,
  // Fleece: no weave, only a little unevenness in the pile.
  pile: `
    diffuseColor.rgb *= 1. + grain*.12;
    normal = normalize(normal + vec3(grain*vec2(.05,-.04), 0.));`,
};

function fabric(source) {
  const { weave, ...sheen } = cloths[source.name];
  const material = new THREE.MeshPhysicalMaterial({
    name: source.name, color: source.color, roughness: source.roughness,
    metalness: source.metalness, side: source.side, vertexColors: source.vertexColors,
    ...sheen,
  });
  material.customProgramCacheKey = () => weave;
  material.onBeforeCompile = shader => {
    shader.vertexShader = "varying vec3 vCloth;\n" + shader.vertexShader.replace(
      "#include <begin_vertex>", "#include <begin_vertex>\n vCloth = position;"
    );
    shader.fragmentShader = "varying vec3 vCloth;\n" + shader.fragmentShader.replace(
      "#include <normal_fragment_maps>", `
        #include <normal_fragment_maps>
        vec2 st = vCloth.xy + vCloth.z * vec2(.42, .3);
        vec3 q = fract(floor(st.xyx * 615.) * .1031);
        q += dot(q, q.yzx + 33.33);
        float grain = fract((q.x + q.y) * q.z) - .5;
        ${weaves[weave]}
      `
    ).replace(
      // Baked contact shading also dims the sheen inside folds and seams.
      "#include <lights_physical_fragment>", `
        #include <lights_physical_fragment>
        #if defined(USE_SHEEN) && defined(USE_COLOR)
          material.sheenColor *= vColor.rgb;
        #endif
      `
    );
  };
  source.dispose();
  return material;
}

// Cables carry their own coordinates: turns around in x and millimetres
// along in y. Other surfaces in the same finish carry -1 and stay plain.
// Each pattern fades out before it gets finer than about two pixels.
const sleeves = {
  Rubber: "braid", "Red insulation": "gloss", "Yellow insulation": "gloss", Graphite: "ribs",
};

const patterns = {
  // Braided sleeve: two sets of six strands wind in opposite directions,
  // and the crossings break up the highlight.
  braid: `
    vec2 b = vec2(vCable.x * 6. + vCable.y / 5., vCable.x * 6. - vCable.y / 5.);
    vec2 w = cos(6.283185 * b) * (1. - smoothstep(vec2(.3), vec2(.6), fwidth(b)));
    cableHeight = .5 * (w.x + w.y);
    diffuseColor.rgb *= 1. + .35 * cableHeight;
    roughnessFactor = clamp(roughnessFactor - .06 + .2 * cableHeight, 0., 1.);`,
  // Insulation: smooth and glossier, with faint extrusion lines.
  gloss: `
    float lines = vCable.x * 10.;
    cableHeight = .3 * cos(6.283185 * lines) * (1. - smoothstep(.3, .6, fwidth(lines)));
    roughnessFactor = clamp(roughnessFactor - .12 + .15 * cableHeight, 0., 1.);`,
  // Conduit: corrugated every 5.5 mm, coarse enough to show at page size.
  ribs: `
    float rings = vCable.y / 5.5;
    cableHeight = cos(6.283185 * rings) * (1. - smoothstep(.3, .6, fwidth(rings)));
    diffuseColor.rgb *= 1. + .12 * cableHeight;`,
};

function sleeve(material) {
  const kind = sleeves[material.name];
  material.customProgramCacheKey = () => kind;
  material.onBeforeCompile = shader => {
    shader.vertexShader = "varying vec2 vCable;\n" + shader.vertexShader.replace(
      "#include <begin_vertex>", "#include <begin_vertex>\n vCable = uv;"
    );
    shader.fragmentShader = "varying vec2 vCable;\n" + shader.fragmentShader.replace(
      "#include <roughnessmap_fragment>", `
        #include <roughnessmap_fragment>
        float cableHeight = 0.;
        if (vCable.x > -.5) { ${patterns[kind]} }
      `
    ).replace(
      // Bump from screen-space derivatives, as three.js does for bump maps.
      "#include <normal_fragment_maps>", `
        #include <normal_fragment_maps>
        if (vCable.x > -.5) {
          vec3 sx = normalize(dFdx(-vViewPosition)), sy = normalize(dFdy(-vViewPosition));
          vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
          float det = dot(sx, r1) * faceDirection;
          vec2 dh = .25 * vec2(dFdx(cableHeight), dFdy(cableHeight));
          normal = normalize(abs(det) * normal - sign(det) * (dh.x * r1 + dh.y * r2));
        }
      `
    );
  };
}

// Only the case and the CRT carry front artwork. Limit the energy of bright
// softbox reflections to retain detail on the narrow metal bevels.
function surfaceDetail(material) {
  const screen = material.name === "Phosphor";
  material.customProgramCacheKey = () => material.name;
  material.onBeforeCompile = shader => {
    const shade = screen ? `
      vec2 p = (vMapUv * 1254. - vec2(642., 840.5)) / vec2(217.,147.5);
      vec3 view = vec3(0., 0., 1.);
      vec3 reflection = reflect(-view, normal);
      float angle = clamp(dot(normal, view), 0., 1.);
      // Keep the raster below the display's Nyquist limit at phone sizes.
      float line = p.y * 33.;
      float lines = (1. - smoothstep(.3, .55, fwidth(line))) * cos(6.283185 * line);
      float rim = smoothstep(.81, 1.04, max(abs(p.x), abs(p.y)));
      float glint = 1. - smoothstep(.01, .15, abs(reflection.y + reflection.x * .22 - .3));
      outgoingLight = diffuseColor.rgb * (.985 + .027 * lines) * (.74 + .26 * angle)
                    + vec3(.012,.024,.045) * glint + vec3(.02,.048,.093) * rim
                    + vec3(.16,.24,.32) * smoothstep(.035,.26,1. - angle)
                    + .09 * reflectedLight.indirectSpecular / (1. + reflectedLight.indirectSpecular);
    ` : `
      vec3 spec = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
      vec3 diffuse = reflectedLight.indirectDiffuse + reflectedLight.directDiffuse;
      outgoingLight = diffuseColor.rgb * .82 + diffuse * .46 + .27 * spec / (1. + spec);
    `;
    shader.fragmentShader = shader.fragmentShader.replace("#include <opaque_fragment>",
      shade + "\n#include <opaque_fragment>");
  };
}
