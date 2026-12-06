// The CyberBear on the About page: a low-poly Blender model drawn with three.js, on its concrete
// podium in a studio showroom (a seamless backdrop, lit by a photographed studio), so it never
// passes for the real site. Drag to orbit; pinch or Ctrl/⌘-scroll to zoom. The controls under
// the stage set the lights, the LEDs, the view, and the turntable. Expects an import map for
// "three" and "three/addons/" (vendored under static/robot/vendor/).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RGBELoader } from "three/addons/loaders/RGBELoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const D2R = Math.PI / 180;
const TARGET = new THREE.Vector3(2.1, 1.8, 0);   // aimed a little above the bear's middle: headroom in the frame
// Camera positions as offsets from TARGET, pulled back by VIEW_SCALE; front34 is the framing of
// still.webp. Blender (x, y, z) is (x, z, -y) here; the bear faces -X.
const VIEW_SCALE = 1.12;
const VIEWS = Object.fromEntries(Object.entries({
  front34: [-8.4, 1.75, 8.3], side: [0, 1.45, 11.9], front: [-11.9, 1.45, 0], back34: [8.3, 2.05, -8.3],
}).map(([name, o]) => [name, o.map((v, i) => TARGET.getComponent(i) + v * VIEW_SCALE)]));
// Bright: a lit gallery. Dim: house lights down, so the LEDs lead, but the room stays readable.
// wash is a soft pool on the wall behind the bear, kept opposite the camera as it orbits.
const LIGHTS = {
  bright: { env: 0.7, key: 520, rim: 140, hemi: 0.55, wall: 0x9a958e, wash: 2600, washColor: 0xfff3e2, exp: 1.0, led: 10, glow: 0.15 },
  dim:    { env: 0.28, key: 140, rim: 90, hemi: 0.2, wall: 0x6c7180, wash: 1500, washColor: 0xa9b8e8, exp: 1.1, led: 50, glow: 0.8 },
};
const LED_RED = 0xff2a3c;
const zTop = (x) => 1.4 * (1 - x / 12);   // podium top height (front apex at x = 0)

for (const root of document.querySelectorAll("[data-cyberbear3d]")) start(root);

function start(root) {
  const stage = root.querySelector(".cyberbear-stage");
  const canvas = root.querySelector("canvas");
  const bar = root.querySelector(".cyberbear-controls");
  const still = root.hasAttribute("data-still");   // used once to render still.webp: no motion
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { light: "dim", led: "cycle", spin: !reduced && !still };
  let visible = false, booted = false;

  // Load only when the figure is near the viewport; draw only while it is on screen.
  const io = new IntersectionObserver((entries) => {
    visible = entries.some((e) => e.isIntersecting);
    if (visible && !booted) {
      booted = true;
      try { boot(); } catch (err) { root.classList.add("cyberbear3d--failed"); } // no WebGL: keep the still
    }
  }, { rootMargin: "200px" });
  io.observe(root);

  function boot() {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.NeutralToneMapping;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    const pmrem = new THREE.PMREMGenerator(renderer);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x3a3c40);
    const camera = new THREE.PerspectiveCamera(2 * Math.atan(18 / 40 * 2 / 3) / D2R, 3 / 2, 0.1, 200);
    camera.position.set(...VIEWS.front34);

    // Plain scrolling scrolls the page; pinch (ctrlKey on trackpads) or Ctrl/⌘-scroll zooms.
    // Registered before OrbitControls so it can stop the wheel from reaching it.
    canvas.addEventListener("wheel", (e) => { if (!e.ctrlKey && !e.metaKey) e.stopImmediatePropagation(); }, { capture: true });
    const controls = new OrbitControls(camera, canvas);
    controls.target.copy(TARGET);
    Object.assign(controls, {
      enableDamping: true, dampingFactor: 0.08, enablePan: false,
      minDistance: 5, maxDistance: 16, minPolarAngle: 45 * D2R, maxPolarAngle: 86 * D2R,
      autoRotate: state.spin, autoRotateSpeed: 1,   // with update(dt): one turn a minute
    });
    controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_ROTATE };
    canvas.style.touchAction = "pan-y";   // a vertical swipe still scrolls the page
    // Grabbing the bear takes over from the turntable and from a view in flight.
    controls.addEventListener("start", () => { fly = null; setSpin(false); });

    // ---- showroom: a round seamless backdrop (floor curving up into the wall), all one surface ----
    const R = 24, FILLET = 6, H = 16, profile = [new THREE.Vector2(0, 0), new THREE.Vector2(R - FILLET, 0)];
    for (let i = 1; i <= 12; i++) {
      const a = (i / 12) * Math.PI / 2;
      profile.push(new THREE.Vector2(R - FILLET + Math.sin(a) * FILLET, FILLET - Math.cos(a) * FILLET));
    }
    profile.push(new THREE.Vector2(R, H));
    const cyc = new THREE.Mesh(new THREE.LatheGeometry(profile, 96), new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.BackSide, envMapIntensity: 0.15 }));
    cyc.position.set(2.1, 0, 0); cyc.receiveShadow = true; scene.add(cyc);

    // Lights: a soft key from the front left, a rim from behind, and a little sky fill.
    const key = new THREE.SpotLight(0xffffff, 260, 0, 0.5, 0.7, 2);
    key.position.set(-7, 12, 8); key.target.position.copy(TARGET);
    key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0002; key.shadow.normalBias = 0.03;
    key.shadow.radius = 4;
    const rim = new THREE.SpotLight(0xdfe8ff, 120, 0, 0.55, 0.8, 2);
    rim.position.set(10, 9, -9); rim.target.position.copy(TARGET);
    const hemi = new THREE.HemisphereLight(0xfffaf2, 0x6e6a64, 0.55);
    const wash = new THREE.SpotLight(0xffffff, 2600, 0, 0.45, 1, 2);
    wash.position.set(2.1, 9, 0);
    scene.add(key, key.target, rim, rim.target, hemi, wash, wash.target);
    const behind = new THREE.Vector3();
    function aimWash() {   // a point on the wall straight behind the bear, as seen from the camera
      behind.subVectors(TARGET, camera.position).setY(0).normalize();
      wash.target.position.set(2.1 + behind.x * (R - 2), 3.5, behind.z * (R - 2));
    }

    // ---- LEDs: strips along the podium's top edges (with a soft glow), and uplights set into its top ----
    const ledMats = [];
    const core = new THREE.MeshBasicMaterial({ color: LED_RED, toneMapped: false }); ledMats.push(core);
    // Glow: an additive shell, brightest where it faces the camera and fading to nothing at its rim.
    const glowMat = (strength) => {
      const m = new THREE.ShaderMaterial({
        uniforms: { color: { value: new THREE.Color(LED_RED) }, strength: { value: strength } },
        vertexShader: `varying vec3 vN, vV;
          void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalMatrix * normal; vV = -mv.xyz; gl_Position = projectionMatrix * mv; }`,
        fragmentShader: `uniform vec3 color; uniform float strength; varying vec3 vN, vV;
          void main() { float f = pow(max(dot(normalize(vN), normalize(vV)), 0.0), 3.0);
            gl_FragColor = vec4(color * f * strength, 1.0);
            #include <colorspace_fragment>
          }`,
        transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false,
      });
      m.userData.base = strength; ledMats.push(m); return m;
    };
    const halo = glowMat(0.9), haze = glowMat(0.35);
    const leds = new THREE.Group();
    for (const z of [1.81, -1.81]) {
      const pts = [[-1.8, 0.02, z], [0, 1.415, z], [6, 0.715, z]].map((p) => new THREE.Vector3(...p));
      for (let i = 0; i < pts.length - 1; i++) {
        const line = new THREE.LineCurve3(pts[i], pts[i + 1]);
        for (const [r, m] of [[0.025, core], [0.07, halo], [0.16, haze]]) {
          leds.add(new THREE.Mesh(new THREE.TubeGeometry(line, 1, r, 8), m));
        }
      }
    }
    const spots = [];
    const housing = new THREE.MeshStandardMaterial({ color: 0x1a1c1f, metalness: 0.8, roughness: 0.4 });
    const can = new THREE.CylinderGeometry(0.1, 0.11, 0.06, 16).rotateX(Math.PI / 2);
    const lens = new THREE.CircleGeometry(0.075, 16).translate(0, 0, 0.031);
    for (const [x, z, aim] of [[0.4, 1.35, [1.4, 2.8, 0]], [0.4, -1.35, [1.4, 2.8, 0]], [4.4, 1.35, [3.0, 2.6, 0]], [4.4, -1.35, [3.0, 2.6, 0]]]) {
      const at = new THREE.Vector3(...aim), pos = new THREE.Vector3(x, zTop(x) + 0.035, z);
      const fixture = new THREE.Group(); fixture.position.copy(pos);
      fixture.add(new THREE.Mesh(can, housing), new THREE.Mesh(lens, core));
      fixture.lookAt(at); scene.add(fixture);
      const s = new THREE.SpotLight(LED_RED, 0, 9, 0.42, 0.85, 1.5);
      s.position.copy(pos).addScaledVector(at.clone().sub(pos).normalize(), 0.06);
      s.target.position.copy(at);
      leds.add(s, s.target); spots.push(s);
    }
    scene.add(leds);
    const setLed = (c) => {
      ledMats.forEach((m) => (m.isShaderMaterial ? m.uniforms.color.value : m.color).copy(c));
      spots.forEach((s) => s.color.copy(c));
    };

    function applyLight() {
      const L = LIGHTS[state.light];
      scene.environmentIntensity = L.env;
      key.intensity = L.key; rim.intensity = L.rim; hemi.intensity = L.hemi;
      wash.intensity = L.wash; wash.color.setHex(L.washColor);
      cyc.material.color.setHex(L.wall);
      renderer.toneMappingExposure = L.exp;
      applyLeds();
    }
    function applyLeds() {
      const L = LIGHTS[state.light], on = state.led !== "off";
      leds.visible = on;
      spots.forEach((s) => (s.intensity = on ? L.led : 0));
      ledMats.forEach((m) => { if (m.isShaderMaterial) m.uniforms.strength.value = m.userData.base * L.glow; });
      if (!on) { setLed(new THREE.Color(0x111111)); return; }   // dark lenses when off
      if (state.led !== "cycle") setLed(new THREE.Color(state.led));
    }

    // ---- surfaces: cast-concrete grain on the podium, brushed grain on the steel ----
    let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    function boxUV(geo, size) {
      const p = geo.attributes.position, n = geo.attributes.normal, uv = new Float32Array(p.count * 2);
      for (let i = 0; i < p.count; i++) {
        const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
        const [u, v] = ay >= ax && ay >= az ? [p.getX(i), p.getZ(i)] : ax >= az ? [p.getZ(i), p.getY(i)] : [p.getX(i), p.getY(i)];
        uv[2 * i] = u / size; uv[2 * i + 1] = v / size;
      }
      geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    }
    function canvasTexture(draw, srgb) {
      const c = document.createElement("canvas"); c.width = c.height = 512;
      draw(c.getContext("2d"));
      const t = new THREE.CanvasTexture(c);
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4;
      if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      return t;
    }
    const concrete = canvasTexture((g) => {
      g.fillStyle = "rgb(222,222,222)"; g.fillRect(0, 0, 512, 512);
      for (let i = 0; i < 70; i++) {                       // soft cloudy variation
        const x = rnd() * 512, y = rnd() * 512, r = 30 + rnd() * 90, v = rnd() < 0.5 ? 0 : 255;
        const gr = g.createRadialGradient(x, y, 0, x, y, r);
        gr.addColorStop(0, `rgba(${v},${v},${v},0.07)`); gr.addColorStop(1, `rgba(${v},${v},${v},0)`);
        g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r);
      }
      for (let i = 0; i < 9000; i++) {                     // fine aggregate and pores
        const v = 150 + rnd() * 105 | 0; g.fillStyle = `rgba(${v},${v},${v},0.5)`;
        g.fillRect(rnd() * 512, rnd() * 512, 1 + rnd() * 1.5, 1 + rnd() * 1.5);
      }
    }, true);
    const brushed = canvasTexture((g) => {
      g.fillStyle = "rgb(100,100,100)"; g.fillRect(0, 0, 512, 512);   // ~0.39 roughness
      for (let i = 0; i < 2600; i++) {
        const v = 76 + rnd() * 60 | 0; g.strokeStyle = `rgba(${v},${v},${v},0.55)`; g.lineWidth = 0.6 + rnd();
        const y = rnd() * 512, x = rnd() * 512, l = 40 + rnd() * 260;
        g.beginPath(); g.moveTo(x, y); g.lineTo(x + l, y + (rnd() - 0.5) * 2); g.stroke();
      }
    }, false);

    function resize() {
      const w = stage.clientWidth || 300;
      renderer.setSize(w, Math.round(w * 2 / 3), false);
    }
    new ResizeObserver(resize).observe(stage);
    resize();

    const studio = new RGBELoader().loadAsync(root.dataset.env).then((hdr) => {
      hdr.mapping = THREE.EquirectangularReflectionMapping;
      scene.environment = pmrem.fromEquirectangular(hdr).texture; hdr.dispose();
    });
    const model = new Promise((ok, fail) => new GLTFLoader().load(root.dataset.model, ok, undefined, fail));
    Promise.all([model, studio]).then(([gltf]) => {
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = true; o.receiveShadow = true;
        const m = o.material; m.flatShading = true;
        if (m.metalness > 0.5) {                       // brushed stainless steel
          boxUV(o.geometry, 1.2);
          Object.assign(m, { roughness: 1, roughnessMap: brushed });
          m.color.set(0xd9dde2);
        } else {                                       // cast concrete
          boxUV(o.geometry, 2.5);
          Object.assign(m, { map: concrete, roughness: 0.92, metalness: 0, envMapIntensity: 0.5 });
          m.color.set(0x505255);
        }
        m.needsUpdate = true;
      });
      scene.add(gltf.scene);
      applyLight();
      root.classList.add("cyberbear3d--ready");
      root.querySelector(".cyberbear-hint").textContent =
        `Drag to orbit · ${/Mac|iPhone|iPad/.test(navigator.platform) ? "⌘" : "Ctrl"}-scroll or pinch to zoom`;
      bar.hidden = false;
      syncButtons();
      t0 = performance.now();
      requestAnimationFrame(tick);
    }).catch(() => root.classList.add("cyberbear3d--failed"));

    // ---- controls under the stage ----
    // Lights and LEDs are settings (one pressed in each group); the view buttons are one-shot moves;
    // Turntable is a toggle that only dragging the bear turns off.
    function syncButtons() {
      for (const b of bar.querySelectorAll("[data-group=light] button, [data-group=led] button")) {
        b.setAttribute("aria-pressed", state[b.closest("[data-group]").dataset.group] === b.dataset.v);
      }
      bar.querySelector("[data-group=spin] button").setAttribute("aria-pressed", state.spin);
    }
    function setSpin(on) { state.spin = on; controls.autoRotate = on; syncButtons(); }
    let fly = null;
    bar.addEventListener("click", (ev) => {
      const b = ev.target.closest("button"); if (!b) return;
      const g = b.closest("[data-group]").dataset.group;
      if (g === "spin") {
        setSpin(!state.spin);
      } else if (g === "view") {   // the turntable, if on, carries on from the new view
        const to = new THREE.Vector3(...VIEWS[b.dataset.v]);
        if (reduced) camera.position.copy(to);
        else fly = { from: camera.position.clone(), to, t: performance.now() };
      } else if (g === "light") {
        state.light = b.dataset.v; applyLight(); syncButtons();
      } else {
        state.led = b.dataset.v; applyLeds(); syncButtons();
      }
    });

    // ---- loop ----
    const hsl = new THREE.Color();
    let prev = performance.now(), t0 = prev;
    function tick(now) {
      requestAnimationFrame(tick);
      const dt = Math.min((now - prev) / 1000, 0.05); prev = now;
      if (!visible) return;
      if (fly) {
        const k = Math.min(1, (now - fly.t) / 900), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
        // swing round the target rather than cutting through the bear
        const a = new THREE.Spherical().setFromVector3(fly.from.clone().sub(TARGET));
        const b = new THREE.Spherical().setFromVector3(fly.to.clone().sub(TARGET));
        let dth = b.theta - a.theta; dth -= 2 * Math.PI * Math.round(dth / (2 * Math.PI));
        const s = new THREE.Spherical(a.radius + (b.radius - a.radius) * e, a.phi + (b.phi - a.phi) * e, a.theta + dth * e);
        camera.position.setFromSpherical(s).add(TARGET);
        if (k === 1) fly = null;
      }
      controls.autoRotate = state.spin && !fly;   // hold the turntable while a view swings in
      if (state.led === "cycle" && !still) setLed(hsl.setHSL(((now - t0) / 6000) % 1, 1, 0.55));
      controls.update(dt);
      aimWash();
      renderer.render(scene, camera);
    }
  }
}
