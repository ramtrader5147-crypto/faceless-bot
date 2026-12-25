import { actor, ready } from './people.js';
// Reusable 3D sets. Each builder fills a group and returns { update(lt, dur, t), labels: [[position, text]], dist, height, look }.
const clamp = (v) => Math.max(0, Math.min(1, v));
const back = (t) => { t = clamp(t); return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2; };

export const BUILDERS = {};
let T, G;
const mat = (color, o = {}) => new T.MeshStandardMaterial({ color, roughness: 0.6, ...o });
function add(geo, color, [x, y, z] = [0, 0, 0], parent = G, o) { const m = new T.Mesh(geo, mat(color, o)); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; }
const box = (w, h, d, c, p, parent) => add(new T.BoxGeometry(w, h, d), c, p, parent);
const cyl = (r, h, c, p, parent, o, seg = 32, r2 = r) => add(new T.CylinderGeometry(r, r2, h, seg), c, p, parent, o);
const ball = (r, c, p, parent) => add(new T.SphereGeometry(r, 32, 20), c, p, parent);
const group = (x = 0, y = 0, z = 0, parent = G) => { const o = new T.Group(); o.position.set(x, y, z); parent.add(o); return o; };
const coin = (p, parent) => cyl(0.55, 0.16, 0xF4B829, p, parent, { metalness: 0.55, roughness: 0.3 });
function stack(x, z, n, color) { const s = group(x, 0, z), list = []; for (let i = 0; i < n; i++) { const c = coin([0, 0.1 + i * 0.19, 0], s); if (color) c.material.color.set(color); list.push(c); }
  return (k) => list.forEach((c, i) => { const q = clamp(k * n - i); c.visible = q > 0; c.position.y = 0.1 + i * 0.19 + (1 - q) * 3; }); }
export const LOOKS = {
  man: { legs: 0x27304A, hair: 'short' }, woman: { shirt: 0xD6336C, legs: 0x8E2457, hair: 'long', skirt: true }, kid: { shirt: 0xFF8A3D, legs: 0x2F6FE0, hair: 'short', scale: 0.74 },
  business: { shirt: 0x2B3350, legs: 0x1C2238, hair: 'short', tie: true }, farmer: { shirt: 0xF4F1E8, legs: 0xE8E2D0, hair: 'turban', skirt: true }, teacher: { shirt: 0x2E7D6B, legs: 0x39435A, hair: 'bun', glasses: true },
  // 3D cartoon: big head, big shiny eyes, glossy skin
  toonboy: { shirt: 0x1FA2FF, legs: 0x23395D, hair: 'quiff', toon: true, head: 1.42, eye: 0x2E86DE, skin: 0xF2B48C },
  toongirl: { shirt: 0xFF5FA2, legs: 0x7B3FA0, hair: 'pigtails', skirt: true, toon: true, head: 1.42, eye: 0x7A4A24, skin: 0xF2B48C },
  chibi: { shirt: 0xFFC12E, legs: 0x3A6FD8, hair: 'short', toon: true, head: 1.75, eye: 0x1F9D6B, skin: 0xF6C29A, scale: 0.82 },
  superhero: { shirt: 0x1E49C9, legs: 0x16327F, hair: 'quiff', toon: true, head: 1.2, eye: 0x2E86DE, cape: 0xD7263D, mask: true },
  astronaut: { shirt: 0xEDEFF3, legs: 0xD5D9E0, helmet: true, pack: true, toon: true, head: 1.2, eye: 0x3B2A1A },
  doctor: { shirt: 0xF7F9FC, legs: 0x39435A, hair: 'bun', glasses: true, steth: true },
  grandpa: { shirt: 0x8D6E4A, legs: 0x4A4036, hair: 'bald', glasses: true, beard: 0xE8E8E8, toon: true, head: 1.2, eye: 0x4A3A2A },
  grandma: { shirt: 0x7E57C2, legs: 0x5E3B9A, hair: 'bun', hairColour: 0xD9D9DE, glasses: true, skirt: true, toon: true, head: 1.22, eye: 0x4A3A2A },
  alien: { shirt: 0x5E35B1, legs: 0x3B2180, hair: 'none', toon: true, head: 1.45, eye: 0x101018, skin: 0x8BE05A, antennae: true },
  panda: { shirt: 0x22242C, legs: 0x22242C, hair: 'none', toon: true, head: 1.55, eye: 0x101018, skin: 0xF6F6F2, ears: 0x1A1B20, patches: 0x1A1B20 },
  cat: { shirt: 0xF29A38, legs: 0xD9801F, hair: 'none', toon: true, head: 1.45, eye: 0x2F9E44, skin: 0xF7A94B, catEars: true, whiskers: true },
  robot: { robot: true, main: 0xDDE3EC, trim: 0x3A7BFF, glow: 0x35F0FF },
  goldrobot: { robot: true, main: 0xF4B829, trim: 0x3A2E22, glow: 0xFF5A36 },
};
let LOOK = LOOKS.man;
const glowing = (m, c, k = 0.9) => { m.material.emissive.set(c); m.material.emissiveIntensity = k; return m; };
const waving = (p, arms) => ({ p, arms, wave: (t) => { arms[1].rotation.z = 2.3 + Math.sin(t * 7) * 0.25; } });
function robot(x, z, L) {
  const p = group(x, 0, z), metal = { metalness: 0.55, roughness: 0.28 };
  for (const s of [-0.34, 0.34]) { cyl(0.16, 1.1, 0x555C6B, [s, 0.75, 0], p, metal); add(new T.CapsuleGeometry(0.2, 0.28, 6, 12), L.trim, [s, 0.2, 0.08], p, metal).rotation.x = Math.PI / 2; }
  add(new T.BoxGeometry(1.35, 1.45, 0.95), L.main, [0, 2.0, 0], p, metal); box(0.9, 0.62, 0.06, 0x1C2238, [0, 2.15, 0.5], p);
  [0, 1, 2].forEach((i) => glowing(ball(0.085, L.glow, [-0.24 + i * 0.24, 2.15, 0.55], p), L.glow));
  cyl(0.2, 0.25, 0x555C6B, [0, 2.85, 0], p, metal);
  const head = group(0, 3.55, 0, p); add(new T.BoxGeometry(1.45, 1.05, 1.05), L.main, [0, 0, 0], head, metal); box(1.15, 0.68, 0.08, 0x10142A, [0, 0.02, 0.53], head);
  for (const s of [-0.27, 0.27]) { glowing(ball(0.15, L.glow, [s, 0.08, 0.56], head), L.glow).scale.set(1, 1.15, 0.5); cyl(0.2, 0.18, L.trim, [s * 2.85, 0, 0], head, metal).rotation.z = Math.PI / 2; }
  glowing(box(0.4, 0.07, 0.05, L.glow, [0, -0.2, 0.58], head), L.glow); cyl(0.04, 0.45, 0x555C6B, [0, 0.72, 0], head); glowing(ball(0.13, 0xFF4D5E, [0, 1.0, 0], head), 0xFF4D5E);
  const arms = [-1, 1].map((s) => { const a = group(s * 0.86, 2.55, 0, p); ball(0.22, L.trim, [0, 0, 0], a); cyl(0.13, 0.9, 0x555C6B, [0, -0.55, 0], a, metal); add(new T.TorusGeometry(0.19, 0.08, 10, 24, Math.PI * 1.5), L.main, [0, -1.15, 0], a, metal); a.rotation.z = s * 0.3; return a; });
  return waving(p, arms);
}
function person(x, z, shirtColour = 0x2F6FE0) {
  const L = LOOK; if (L.robot) return robot(x, z, L);
  if (ready()) return actor(G, x, z);
  const shirt = L.shirt ?? shirtColour, skin = L.skin ?? 0xD69A70, hc = L.hairColour ?? 0x2B1D16, p = group(x, 0, z); p.scale.setScalar(L.scale || 1);
  const soft = L.toon ? { roughness: 0.38 } : {};
  for (const s of [-0.28, 0.28]) { cyl(0.2, 1.3, L.legs, [s, 0.65, 0], p); if (L.toon) add(new T.SphereGeometry(0.27, 20, 14), 0x2A2A33, [s, 0.14, 0.12], p, soft).scale.set(1, 0.65, 1.4); }
  if (L.skirt) cyl(0.42, 1.15, L.legs, [0, 1.15, 0], p, {}, 32, 0.72);
  add(new T.CapsuleGeometry(0.6, 0.85, 8, 24), shirt, [0, 2.15, 0], p, soft);
  if (L.tie) { box(0.34, 0.62, 0.05, 0xffffff, [0, 2.4, 0.6], p); box(0.14, 0.7, 0.06, 0xC0303F, [0, 2.3, 0.63], p); }
  if (L.steth) { add(new T.TorusGeometry(0.34, 0.035, 8, 32, Math.PI), 0x1C2238, [0, 2.55, 0.6], p).rotation.z = Math.PI; ball(0.11, 0xB9C0CC, [0.34, 2.2, 0.62], p); box(0.22, 0.22, 0.05, 0xC0303F, [-0.3, 2.2, 0.6], p); }
  if (L.cape) { const c = box(1.5, 2.3, 0.08, L.cape, [0, 1.85, -0.68], p); c.rotation.x = 0.16; box(0.42, 0.42, 0.06, 0xFFD43B, [0, 2.35, 0.6], p).rotation.z = Math.PI / 4; }
  if (L.pack) box(1.0, 1.2, 0.45, 0xB9C0CC, [0, 2.25, -0.75], p);
  const k = L.head || 1, head = group(0, 3.55 + (k - 1) * 0.45, 0, p); head.scale.setScalar(k); ball(0.62, skin, [0, 0, 0], head).material.roughness = soft.roughness ?? 0.6;
  const cap = () => add(new T.SphereGeometry(0.66, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.42), hc, [0, 0.03, -0.02], head);
  if (L.hair === 'turban') { const t = ball(0.66, 0xE4572E, [0, 0.36, -0.04], head); t.scale.set(1.08, 0.62, 1.08); ball(0.2, 0xC73E1D, [0.34, 0.66, 0.1], head); }
  else if (L.hair === 'bald') { for (const s of [-0.55, 0.55]) ball(0.19, 0xE8E8E8, [s, 0.02, -0.12], head); }
  else if (L.hair && L.hair !== 'none') cap();
  if (L.hair === 'long') { const h = add(new T.CapsuleGeometry(0.5, 0.75, 8, 20), hc, [0, -0.3, -0.34], head); h.scale.set(1.25, 1, 0.6); ball(0.06, 0xC0303F, [0, 0.27, 0.6], head); }
  if (L.hair === 'bun') ball(0.32, hc, [0, 0.35, -0.6], head);
  if (L.hair === 'quiff') for (const [a, b, c, r] of [[-0.12, 0.6, 0.22, 0.24], [0.14, 0.66, 0.16, 0.22], [0.36, 0.52, 0.12, 0.17]]) ball(r, hc, [a, b, c], head);
  if (L.hair === 'pigtails') for (const s of [-1, 1]) { ball(0.27, hc, [s * 0.72, 0.1, -0.12], head); ball(0.2, hc, [s * 0.88, -0.2, -0.12], head); ball(0.09, 0xFFD43B, [s * 0.6, 0.27, 0], head); }
  if (L.ears) for (const s of [-0.46, 0.46]) ball(0.22, L.ears, [s, 0.5, -0.05], head);
  if (L.catEars) for (const s of [-1, 1]) { const e = add(new T.ConeGeometry(0.24, 0.46, 4), skin, [s * 0.38, 0.68, 0], head); e.rotation.z = -s * 0.35; }
  if (L.antennae) for (const s of [-1, 1]) { cyl(0.03, 0.5, skin, [s * 0.25, 0.75, 0], head).rotation.z = -s * 0.35; glowing(ball(0.11, 0xFFE14D, [s * 0.34, 1.0, 0], head), 0xFFC21A, 0.6); }
  for (const s of [-1, 1]) {
    const ex = s * (L.toon ? 0.235 : 0.21);
    if (L.patches) add(new T.SphereGeometry(0.21, 24, 16), L.patches, [ex, 0.03, 0.47], head).scale.set(1, 1.25, 0.6);
    if (L.mask) add(new T.SphereGeometry(0.22, 24, 16), 0x10142A, [ex, 0.05, 0.47], head).scale.set(1.2, 0.95, 0.55);
    if (L.toon) {
      ball(0.165, 0xffffff, [ex, 0.05, 0.52], head).scale.set(1, 1.15, 0.7); ball(0.1, L.eye, [ex, 0.04, 0.61], head).scale.z = 0.5; ball(0.055, 0x0a0a0a, [ex, 0.04, 0.655], head).scale.z = 0.5; glowing(ball(0.028, 0xffffff, [ex + 0.04, 0.09, 0.69], head), 0xffffff);
      if (!L.patches && !L.mask) add(new T.TorusGeometry(0.13, 0.028, 8, 20, Math.PI * 0.6), L.catEars ? 0xB86A1A : hc, [ex, 0.17, 0.57], head).rotation.z = Math.PI * 0.2;
      if (!L.antennae) add(new T.SphereGeometry(0.09, 16, 10), 0xF08080, [s * 0.4, -0.15, 0.45], head, { transparent: true, opacity: 0.55 }).scale.z = 0.3;
    } else { ball(0.1, 0xffffff, [ex, 0.04, 0.55], head); ball(0.055, 0x1a1a1a, [ex, 0.04, 0.64], head); }
    if (L.glasses) add(new T.TorusGeometry(0.19, 0.025, 8, 24), 0x1a1a1a, [ex, 0.05, 0.69], head);
    if (L.whiskers) for (const dy of [-0.12, -0.2]) box(0.34, 0.015, 0.015, 0x4A3A2A, [s * 0.42, dy, 0.56], head).rotation.z = s * (dy + 0.16) * 2;
  }
  if (L.toon) ball(0.07, L.patches || (L.catEars ? 0xE2708A : skin), [0, -0.09, 0.64], head);
  add(new T.TorusGeometry(0.15, 0.032, 8, 20, Math.PI), 0x6B2A2A, [0, -0.23, 0.57], head).rotation.z = Math.PI;
  if (L.beard) { const b = ball(0.33, L.beard, [0, -0.45, 0.36], head); b.scale.set(1.2, 0.85, 0.7); for (const s of [-0.13, 0.13]) ball(0.11, L.beard, [s, -0.17, 0.6], head).scale.set(1.3, 0.6, 0.6); }
  if (L.helmet) { add(new T.SphereGeometry(0.86, 32, 20), 0xCFEFFF, [0, 0.02, 0.04], head, { transparent: true, opacity: 0.22, roughness: 0.05, depthWrite: false }).castShadow = false; add(new T.TorusGeometry(0.62, 0.09, 10, 40), 0xEDEFF3, [0, -0.58, 0], head).rotation.x = Math.PI / 2; }
  const arms = [-1, 1].map((s) => { const a = group(s * 0.72, 2.65, 0, p); add(new T.CapsuleGeometry(0.17, 0.9, 6, 12), shirt, [0, -0.5, 0], a, soft); ball(L.toon ? 0.24 : 0.2, skin, [0, -1.15, 0], a); a.rotation.z = s * 0.28; return a; });
  return waving(p, arms);
}
function tree(x, z, s = 1) { const g = group(x, 0, z); g.scale.setScalar(s); cyl(0.22, 1.6, 0x8A5A34, [0, 0.8, 0], g); for (const [a, b, c, r] of [[0, 2.2, 0, 0.95], [-0.6, 1.8, 0.2, 0.65], [0.65, 1.85, -0.1, 0.7]]) ball(r, 0x3E9B4F, [a, b, c], g); return g; }
const towers = (cols, lit) => { for (let i = 0; i < 7; i++) { const h = 2 + (i * 7 % 5), m = box(1.4, h, 1.4, cols[i % cols.length], [-9 + i * 3, h / 2, -16]); if (lit) { m.material.emissive.set(cols[i % cols.length]); m.material.emissiveIntensity = 0.55; } } };
const DECOR = {
  village() { tree(-6.5, -6, 1.3); tree(6.8, -7, 1.5); towers([0xF2E3C9, 0xE9C9A8, 0xD9E4EE]); },
  neon() { towers([0x00E5FF, 0xFF2BD6, 0x7B61FF], true); for (const x of [-7, 7]) { const r = add(new T.TorusGeometry(2.2, 0.09, 8, 48), 0x00E5FF, [x, 4, -9]); r.material.emissive.set(x < 0 ? 0x00E5FF : 0xFF2BD6); } },
  studio() { for (const [x, y, c] of [[-7, 6, 0xFFD43B], [7.5, 3, 0x6FD3C1], [-8, 1.5, 0xFF9F7A], [6, 8, 0xB9A2FF]]) ball(1.1, c, [x, y, -12]); },
  desert() { for (const [x, s] of [[-7, 1], [7.5, 1.4]]) { cyl(0.45 * s, 4 * s, 0x3F8F55, [x, 2 * s, -7]); for (const k of [-1, 1]) { cyl(0.25 * s, 1.6 * s, 0x3F8F55, [x + k * s, 2.6 * s, -7]); box(1.0 * s, 0.4 * s, 0.4 * s, 0x3F8F55, [x + k * 0.55 * s, 1.9 * s, -7]); } } for (let i = 0; i < 5; i++) add(new T.ConeGeometry(4, 3 + i % 3, 4), 0xD99A5B, [-12 + i * 6, 1.5, -20]); },
  classroom() { box(19, 9, 0.3, 0x8A5A34, [0, 5, -9]); box(18, 8, 0.32, 0x24503C, [0, 5, -8.95]); for (let i = 0; i < 9; i++) box(1 + (i % 3), 0.09, 0.02, 0xEDF2E8, [-6 + (i % 3) * 5.5, 7.6 - Math.floor(i / 3) * 0.7, -8.75]); },
  space() { for (let i = 0; i < 90; i++) { const s = ball(0.05 + (i % 4) * 0.025, 0xFFFFFF, [((i * 37) % 41) - 20, 2 + ((i * 53) % 23), -18 - (i % 5)]); s.material.emissive.set(0xFFFFFF); } ball(2.2, 0xC9855A, [-9, 10, -22]); add(new T.TorusGeometry(3.4, 0.2, 8, 64), 0xE9D8A6, [-9, 10, -22]).rotation.x = 1.3; ball(1.1, 0x6FA8FF, [8, 15, -20]); },
  ocean() { for (let i = 0; i < 10; i++) { const x = -11 + i * 2.4; for (let k = 0; k < 4; k++) ball(0.34 - k * 0.04, i % 2 ? 0x2FAF7A : 0x1F8F8A, [x + Math.sin(k * 1.7 + i) * 0.35, 0.4 + k * 0.65, -8 - (i % 3)]); } for (let i = 0; i < 24; i++) add(new T.SphereGeometry(0.12 + (i % 3) * 0.08, 12, 8), 0xD8F6FF, [((i * 29) % 19) - 9, 3 + ((i * 17) % 13), -7 - (i % 4)], G, { transparent: true, opacity: 0.5 }); for (const [x, y, c] of [[-6, 8, 0xFF9F43], [6.5, 11, 0xFFD43B]]) { const b = ball(0.55, c, [x, y, -11]); b.scale.set(1.5, 1, 0.6); add(new T.ConeGeometry(0.45, 0.8, 4), c, [x - 1.1, y, -11]).rotation.z = -Math.PI / 2; } },
  snow() { for (const [x, z] of [[-7, -7], [7, -8], [-4, -13], [4.5, -14]]) { cyl(0.25, 1, 0x8A5A34, [x, 0.5, z]); for (let k = 0; k < 3; k++) add(new T.ConeGeometry(1.6 - k * 0.4, 1.6, 12), 0x2E7D5B, [x, 1.6 + k * 0.9, z]); add(new T.ConeGeometry(0.45, 0.6, 12), 0xFFFFFF, [x, 4.3, z]); } for (let i = 0; i < 70; i++) ball(0.06, 0xFFFFFF, [((i * 31) % 23) - 11, 1 + ((i * 47) % 19), -5 - (i % 7)]); },
  blueprint() { for (let i = -6; i <= 6; i++) { box(0.04, 16, 0.04, 0x9FD0FF, [i * 1.8, 8, -12]); box(22, 0.04, 0.04, 0x9FD0FF, [0, i + 7, -12]); } for (const [x, y, r] of [[-7, 9, 1.6], [7.5, 5, 1.1]]) add(new T.TorusGeometry(r, 0.07, 8, 48), 0xFFFFFF, [x, y, -11.8]); },
  festival() { const cols = [0xFFD43B, 0xE2405A, 0x2FA56A, 0x7B61FF, 0xFF8A3D]; for (const y of [11, 8.8]) for (let i = 0; i < 17; i++) add(new T.ConeGeometry(0.42, 0.8, 3), cols[i % 5], [-10 + i * 1.25, y - Math.sin(i / 16 * Math.PI) * 1.2, -9]).rotation.z = Math.PI; for (const x of [-6.5, 6.5]) { cyl(0.18, 5, 0x8A5A34, [x, 2.5, -8]); const l = ball(0.65, 0xFFB000, [x, 5.4, -8]); l.material.emissive.set(0xFF8A00); l.material.emissiveIntensity = 0.6; } towers([0xF6C1CC, 0xFFE0A3, 0xBFE3D0]); },
};
// ───── props: any topic is shown with these ─────
const P = {
  money(g) { for (let i = 0; i < 6; i++) coin([0, 0.1 + i * 0.19, 0], g); const c = coin([0, 2.2, 0], g); c.rotation.x = Math.PI / 2; c.scale.setScalar(1.3); },
  house(g) { box(2.2, 1.6, 1.8, 0xF2C46B, [0, 0.8, 0], g); add(new T.ConeGeometry(1.9, 1.2, 4), 0xC0303F, [0, 2.2, 0], g).rotation.y = Math.PI / 4; box(0.5, 0.9, 0.1, 0x8A5A34, [0, 0.45, 0.92], g); },
  factory(g) { box(2.4, 1.3, 1.6, 0x9AA5B8, [0, 0.65, 0], g); for (const x of [-0.6, 0.3]) cyl(0.22, 1.6, 0xC0563F, [x, 2.0, 0], g); ball(0.35, 0xEDEFF3, [0.5, 3.1, 0], g); },
  earth(g) { ball(1.2, 0x2F8FE0, [0, 1.6, 0], g); for (const [x, y, z, r] of [[-0.5, 2.0, 0.85, 0.45], [0.6, 1.3, 0.85, 0.5], [0.2, 2.5, 0.5, 0.35]]) ball(r, 0x3E9B4F, [x, y, z], g); },
  sun(g) { const s = ball(1.0, 0xFFC21A, [0, 1.8, 0], g); s.material.emissive.set(0xFF9A00); s.material.emissiveIntensity = 0.6; for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5; box(0.16, 0.55, 0.16, 0xFFC21A, [Math.cos(a) * 1.55, 1.8 + Math.sin(a) * 1.55, 0], g).rotation.z = a - Math.PI / 2; } },
  planet(g) { ball(0.95, 0xC9855A, [0, 1.6, 0], g); add(new T.TorusGeometry(1.3, 0.11, 8, 64), 0xE9D8A6, [0, 1.6, 0], g).rotation.x = 1.25; },
  blackhole(g) { ball(0.75, 0x05050A, [0, 1.7, 0], g); [[0.95, 0xFF9A3D], [1.18, 0xFF5E2B], [1.4, 0xB83280]].forEach(([r, c]) => { const t = add(new T.TorusGeometry(r, 0.14, 8, 64), c, [0, 1.7, 0], g); t.rotation.x = 1.3; t.material.emissive.set(c); }); },
  rocket(g) { cyl(0.55, 2, 0xF2F4F8, [0, 1.7, 0], g); add(new T.ConeGeometry(0.55, 0.9, 24), 0xC0303F, [0, 3.15, 0], g); for (const x of [-0.6, 0.6]) box(0.45, 0.8, 0.15, 0xC0303F, [x, 0.9, 0], g); add(new T.ConeGeometry(0.4, 0.8, 16), 0xFF9A3D, [0, 0.35, 0], g).rotation.z = Math.PI; },
  water(g) { ball(0.85, 0x3BA7F0, [0, 1.0, 0], g); add(new T.ConeGeometry(0.76, 1.2, 32), 0x3BA7F0, [0, 2.0, 0], g); },
  heart(g) { for (const x of [-0.48, 0.48]) ball(0.68, 0xE2405A, [x, 2.0, 0], g); add(new T.ConeGeometry(1.07, 1.5, 32), 0xE2405A, [0, 0.95, 0], g).rotation.z = Math.PI; },
  brain(g) { for (const [x, y, z, r] of [[-0.45, 1.8, 0, 0.7], [0.45, 1.8, 0, 0.7], [-0.6, 1.3, 0.2, 0.55], [0.6, 1.3, 0.2, 0.55], [0, 1.2, 0.3, 0.55]]) ball(r, 0xEF8FA6, [x, y, z], g); },
  bulb(g) { const b = ball(0.85, 0xFFE27A, [0, 2.1, 0], g); b.material.emissive.set(0xFFC21A); b.material.emissiveIntensity = 0.55; cyl(0.38, 0.7, 0x9AA0AB, [0, 1.0, 0], g); },
  phone(g) { box(1.3, 2.5, 0.2, 0x1C2238, [0, 1.35, 0], g); box(1.1, 2.1, 0.05, 0x4AA8F0, [0, 1.4, 0.12], g); ball(0.2, 0xFFD43B, [-0.2, 1.8, 0.16], g); },
  laptop(g) { box(2.2, 0.14, 1.4, 0xB9C0CC, [0, 0.1, 0.4], g); const l = box(2.2, 1.4, 0.12, 0x39435A, [0, 0.85, -0.3], g); l.rotation.x = -0.15; box(1.9, 1.1, 0.05, 0x4AA8F0, [0, 0.86, -0.2], g).rotation.x = -0.15; },
  book(g) { [0x2F6FE0, 0xC0303F, 0x2FA56A].forEach((c, i) => { box(1.9, 0.34, 1.3, c, [(i % 2) * 0.12, 0.2 + i * 0.38, 0], g); box(1.75, 0.22, 0.05, 0xFFFFFF, [(i % 2) * 0.12, 0.2 + i * 0.38, 0.66], g); }); },
  car(g) { box(2.6, 0.7, 1.3, 0x2F6FE0, [0, 0.75, 0], g); box(1.4, 0.6, 1.2, 0x2F6FE0, [-0.1, 1.38, 0], g); box(1.2, 0.4, 1.24, 0xBFE3F2, [-0.1, 1.42, 0], g); for (const x of [-0.85, 0.85]) for (const z of [-0.65, 0.65]) cyl(0.36, 0.2, 0x1a1a1a, [x, 0.38, z], g).rotation.x = Math.PI / 2; },
  food(g) { cyl(1.2, 0.14, 0xF4F1E8, [0, 0.2, 0], g); for (const [x, y, z, r, c] of [[-0.45, 0.65, 0, 0.45, 0xE2403A], [0.4, 0.6, 0.2, 0.4, 0xFFB000], [0.05, 0.55, -0.4, 0.35, 0x3E9B4F], [0.1, 1.0, 0, 0.32, 0x8FCB3E]]) ball(r, c, [x, y, z], g); },
  farm(g) { for (let i = 0; i < 4; i++) { box(2.6, 0.16, 0.35, 0x8A5A34, [0, 0.12, -0.9 + i * 0.6], g); for (let k = 0; k < 6; k++) add(new T.ConeGeometry(0.14, 0.75, 8), 0x8FB93E, [-1.1 + k * 0.44, 0.55, -0.9 + i * 0.6], g); } },
  shop(g) { box(2.4, 1.6, 1.4, 0xF2E3C9, [0, 0.8, 0], g); for (let i = 0; i < 6; i++) box(0.42, 0.14, 0.9, i % 2 ? 0xFFFFFF : 0x2FA56A, [-1.05 + i * 0.42, 1.8, 0.75], g).rotation.x = 0.35; box(1.6, 0.7, 0.1, 0x6B4A2F, [0, 0.8, 0.72], g); },
  trophy(g) { cyl(0.75, 1.1, 0xF4B829, [0, 2.0, 0], g, { metalness: 0.6, roughness: 0.25 }, 32, 0.35); cyl(0.16, 0.7, 0xF4B829, [0, 1.1, 0], g); box(1.1, 0.5, 0.9, 0x6B4A2F, [0, 0.5, 0], g); },
  lock(g) { add(new T.TorusGeometry(0.65, 0.17, 12, 32, Math.PI), 0x9AA0AB, [0, 1.9, 0], g); box(1.9, 1.5, 0.6, 0xF4B829, [0, 1.15, 0], g); ball(0.18, 0x1a1a1a, [0, 1.2, 0.33], g); },
  clock(g) { const f = cyl(1.2, 0.25, 0xF4F1E8, [0, 1.7, 0], g); f.rotation.x = Math.PI / 2; add(new T.TorusGeometry(1.2, 0.12, 10, 48), 0x2B3350, [0, 1.7, 0.13], g); box(0.1, 0.8, 0.06, 0x1a1a1a, [0, 2.05, 0.18], g); box(0.6, 0.1, 0.06, 0xC0303F, [0.28, 1.7, 0.19], g); },
};
P.tree = (g) => { cyl(0.22, 1.6, 0x8A5A34, [0, 0.8, 0], g); for (const [a, b, c, r] of [[0, 2.2, 0, 0.95], [-0.6, 1.8, 0.2, 0.65], [0.65, 1.85, -0.1, 0.7]]) ball(r, 0x3E9B4F, [a, b, c], g); };
export const PROPS = Object.keys(P);
function prop(name, x, z = 0, s = 1) { const g = group(x, 0.12, z); g.scale.setScalar(s); (P[name] || P.bulb)(g); return g; }
const labelsOf = (sc, n) => (sc.labels || []).slice(0, n).map((l) => String(l).slice(0, 18));
const plate = (w = 9, c = 0xEFE2C8) => box(w, 0.12, 6, c, [0, 0.06, 0]);
const make = (name, fn) => { BUILDERS[name] = (THREE, grp, sc, env = {}) => { T = THREE; G = grp; LOOK = LOOKS[env.character] || LOOKS.man; (DECOR[env.style] || DECOR.village)(); return fn(sc); }; };

make('hook', () => { plate(); const who = person(-2, 0); const pig = group(1.7, 1.2, 0.4);
  const body = ball(1.15, 0xF59BB0, [0, 0, 0], pig); body.scale.set(1.25, 1, 1); ball(0.45, 0xEE7F99, [1.45, 0, 0], pig).scale.x = 0.6;
  for (const x of [-0.7, 0.7]) for (const z of [-0.5, 0.5]) cyl(0.22, 0.7, 0xEE7F99, [x, -0.95, z], pig);
  for (const z of [-0.45, 0.45]) add(new T.ConeGeometry(0.28, 0.5, 16), 0xEE7F99, [0.8, 1.05, z], pig); box(0.7, 0.08, 0.16, 0x5A2B38, [0, 1.15, 0], pig);
  for (const z of [-0.3, 0.3]) ball(0.09, 0x222222, [1.25, 0.4, z * 1.6], pig);
  const coins = [0, 1, 2].map(() => coin([1.7, 6, 0.4])); coins.forEach((c) => (c.rotation.x = Math.PI / 2));
  return { labels: [[[1.7, 2.6, 0.4], 'Savings']], update(lt, d, t) { who.wave(t); coins.forEach((c, i) => { const k = (t * 0.9 + i / 3) % 1; c.position.y = 6.2 - k * 3.8; c.rotation.z = t * 4 + i; }); pig.scale.setScalar(1 + Math.sin(t * 5.6) * 0.015); } };
});
make('income', () => { plate(); const a = stack(-2.4, 0, 16), b = stack(0, 0, 11, 0xE2574C), c = stack(2.4, 0, 5, 0x2FA56A);
  return { labels: [[[-2.4, 3.3, 0], 'Income'], [[0, 2.4, 0], 'Kharchu'], [[2.4, 1.2, 0], 'Savings']], update(lt) { a(clamp(lt / 1.6)); b(clamp((lt - 1.4) / 1.6)); c(clamp((lt - 2.8) / 1.2)); } };
});
make('jars', () => { plate(); const fills = [[-2.6, 0.5, 0x2F6FE0], [0, 0.3, 0xFF9F43], [2.6, 0.2, 0x2FA56A]].map(([x, f, col]) => {
    add(new T.CylinderGeometry(1, 1, 3.6, 40, 1, true), 0xD8F1FF, [x, 1.95, 0], G, { transparent: true, opacity: 0.28, roughness: 0.05, side: T.DoubleSide, depthWrite: false });
    cyl(1.08, 0.22, 0x8A8F99, [x, 3.9, 0]); const l = cyl(0.92, 1, col, [x, 0.6, 0]); return { l, f }; });
  return { labels: [[[-2.6, 4.1, 0], '50% Needs'], [[0, 4.1, 0], '30% Wants'], [[2.6, 4.1, 0], '20% Save']], height: 8, dist: 24,
    update(lt) { fills.forEach(({ l, f }, i) => { const h = Math.max(0.02, f * 5.6 * clamp((lt - 0.8 - i * 0.6) / 1.2)); l.scale.y = h; l.position.y = 0.15 + h / 2; }); } };
});
make('safe', () => { plate(); box(3.4, 3.6, 2.6, 0x4A5872, [0.8, 1.95, 0]); box(2.9, 3.1, 0.12, 0x66769A, [0.8, 1.95, 1.36]);
  const wheel = add(new T.TorusGeometry(0.55, 0.11, 12, 32), 0xE9EDF3, [0.8, 1.95, 1.56]); const spokes = [0, 1, 2].map((i) => { const s = box(1.1, 0.09, 0.09, 0xE9EDF3, [0.8, 1.95, 1.56]); s.rotation.z = i * Math.PI / 3; return s; });
  const who = person(-2.7, 0.6, 0xE2574C), c = stack(3.6, 1.2, 9);
  return { labels: [[[0.8, 3.9, 1.3], 'Emergency fund']], update(lt, d, t) { c(clamp((lt - 0.6) / 2)); wheel.rotation.z = lt * 1.5; spokes.forEach((s, i) => (s.rotation.z = lt * 1.5 + i * Math.PI / 3)); who.arms[1].rotation.z = 1.3; } };
});
make('debt', () => { plate(9, 0xE9CFCB); const card = group(0.6, 2.6, 0); box(4.4, 2.7, 0.18, 0xC0303F, [0, 0, 0], card); box(4.4, 0.45, 0.2, 0x202028, [0, 0.7, 0.01], card); box(0.8, 0.6, 0.22, 0xF4C542, [-1.4, -0.05, 0.02], card);
  for (let i = 0; i < 4; i++) box(0.7, 0.16, 0.22, 0xFFFFFF, [-1.4 + i * 0.95, -0.85, 0.02], card);
  for (let i = 0; i < 6; i++) { const l = add(new T.TorusGeometry(0.34, 0.09, 10, 24), 0x5A5F6B, [-1.7 - i * 0.36, 1.9 - i * 0.3, 0.3]); l.rotation.y = i % 2 ? 1.2 : 0; l.rotation.z = 0.7; }
  ball(0.75, 0x33363F, [-3.1, 0.75, 0.9]); const who = person(2.9, 1.4, 0x8A63D2);
  return { labels: [[[0.6, 4.0, 0], 'Credit card debt'], [[-3.1, 1.5, 0.9], 'Interest']], update(lt, d, t) { card.rotation.z = Math.sin(t * 2.2) * 0.07; card.position.y = 2.6 + Math.sin(t * 1.6) * 0.1; who.arms.forEach((a, i) => (a.rotation.z = (i ? 1 : -1) * 2.5)); } };
});
make('grow', () => { plate(11, 0xE4EBD2); const plants = [[-3, 0.5], [0, 0.85], [3, 1.3]].map(([x, s]) => { cyl(0.8, 0.8, 0xB96A45, [x, 0.5, 0], G, {}, 24, 0.6); const tr = tree(x, 0, s); tr.position.y = 0.8; return { tr, s }; });
  const c = stack(4.6, 2, 8);
  return { labels: [[[-3, 2.6, 0], 'SIP start'], [[3, 4.6, 0], 'Perugudala']], height: 8, dist: 24, update(lt) { plants.forEach(({ tr, s }, i) => tr.scale.setScalar(Math.max(0.001, s * back((lt - 0.5 - i * 0.9) / 0.8)))); c(clamp((lt - 2.5) / 2)); } };
});
make('bars', (sc) => { plate(11); const max = Math.max(...sc.bars.map((b) => b[1])); const bars = sc.bars.map(([label, v, inv], i) => { const x = -3.6 + i * 2.4;
    return { x, h: 4.4 * v / max, hi: 4.4 * inv / max, a: box(0.8, 1, 0.8, 0x8A93A8, [x - 0.45, 0, 0]), b: box(0.8, 1, 0.8, 0x2FA56A, [x + 0.45, 0, 0]), label }; });
  return { labels: bars.map((b) => [[b.x, b.h + 0.3, 0], b.label]), height: 7, dist: 26, look: 3.4,
    update(lt) { bars.forEach((b, i) => { const k = clamp((lt - 0.6 - i * 0.7) / 0.9); for (const [m, h] of [[b.a, b.hi], [b.b, b.h]]) { const v = Math.max(0.02, h * k); m.scale.y = v; m.position.y = 0.12 + v / 2; } }); } };
});
make('skill', () => { plate(); const who = person(-1.6, -0.4, 0x2FA56A); box(3, 0.18, 1.5, 0x9B6B43, [-0.6, 1.5, 0.9]); for (const x of [-1.9, 0.7]) box(0.16, 1.4, 1.2, 0x9B6B43, [x, 0.75, 0.9]);
  box(1.3, 0.09, 0.85, 0xB9C0CC, [-0.6, 1.65, 0.95]); const lid = box(1.3, 0.85, 0.07, 0x39435A, [-0.6, 2.1, 0.45]); lid.rotation.x = -0.15;
  const arrow = group(2.7, 0, 0); box(0.55, 2.4, 0.4, 0xFFB000, [0, 1.3, 0], arrow); add(new T.ConeGeometry(0.85, 1.2, 4), 0xFFB000, [0, 3.1, 0], arrow);
  return { labels: [[[-1.6, 4.4, -0.4], 'New skill'], [[2.7, 3.9, 0], 'Income']], update(lt, d, t) { arrow.scale.y = Math.max(0.001, back((lt - 0.6) / 1.2)); arrow.position.y = Math.sin(t * 3) * 0.08; who.arms[0].rotation.x = -1 + Math.sin(t * 14) * 0.1; who.arms[1].rotation.x = -1 - Math.sin(t * 14) * 0.1; } };
});
make('end', () => { plate(11); const who = person(0, 0); const stacks = [[-3.4, 6], [-2.2, 10], [2.2, 14], [3.4, 18]].map(([x, n]) => stack(x, 0, n));
  return { labels: [], dist: 23, update(lt, d, t) { who.wave(t); stacks.forEach((s, i) => s(clamp((lt - i * 0.25) / 1.5))); } };
});

// ───── generic sets used by AI storyboards ─────
make('presenter', (sc) => { plate(); const who = person(-2, 0.3); const o = prop((sc.props || [])[0] || 'bulb', 1.6, 0.2, 1.15), L = labelsOf(sc, 1);
  return { labels: L.map((l) => [[1.6, 3.9, 0.2], l]), update(lt, d, t) { who.wave(t); o.scale.setScalar(1.15 * Math.max(0.001, back((lt - 0.5) / 0.7))); o.rotation.y = Math.sin(t * 1.2) * 0.35; } }; });
make('objects', (sc) => { plate(10.5); const names = (sc.props || []).slice(0, 3); if (!names.length) names.push('bulb'); const xs = [[0], [-2.1, 2.1], [-3.1, 0, 3.1]][names.length - 1], s = [1.45, 1.15, 0.92][names.length - 1];
  const os = names.map((n, i) => prop(n, xs[i], 0, s)), L = labelsOf(sc, names.length);
  return { labels: L.map((l, i) => [[xs[i], 3.5 * s + 0.3, 0], l]), update(lt, d, t) { os.forEach((o, i) => { o.scale.setScalar(s * Math.max(0.001, back((lt - 0.4 - i * 0.55) / 0.7))); o.rotation.y = Math.sin(t * 1.1 + i) * 0.3; o.position.y = 0.12 + Math.abs(Math.sin(t * 1.8 + i)) * 0.12; }); } }; });
make('compare', (sc) => { plate(10.5); const [a, b] = [(sc.props || [])[0] || 'money', (sc.props || [])[1] || 'house'], who = person(0, -0.6);
  const sides = [[-2.7, a, 0xE2574C], [2.7, b, 0x2FA56A]].map(([x, n, c]) => { box(2.6, 0.9, 2, c, [x, 0.55, 0.4]); const o = prop(n, x, 0.4, 0.85); o.position.y = 1.0; return o; });
  return { labels: labelsOf(sc, 2).map((l, i) => [[i ? 2.7 : -2.7, 4.6, 0.4], l]), update(lt, d, t) { const k = lt > d / 2 ? 1 : 0; who.arms[0].rotation.z = k ? -0.3 : -2.0; who.arms[1].rotation.z = k ? 2.0 : 0.3; sides.forEach((o, i) => { o.scale.setScalar(0.85 * Math.max(0.001, back((lt - 0.4 - i * 0.8) / 0.7)) * (i === k ? 1.12 : 1)); o.rotation.y = Math.sin(t + i) * 0.3; }); } }; });
make('process', (sc) => { plate(10.5); const L = labelsOf(sc, 4); while (L.length < 3) L.push(''); const n = L.length, step = 8.4 / n, xs = L.map((_, i) => -4.2 + step * (i + 0.5));
  box(9, 0.3, 1.3, 0x3A4156, [0, 0.45, 0.4]); const blocks = xs.map((x, i) => box(step * 0.62, 1.2 + i * 0.4, 1, [0xFFB000, 0x2FA58F, 0xE2574C, 0x8A63D2][i], [x, 1.2, -0.3])); const item = box(0.6, 0.6, 0.6, 0xFFD43B, [-4.2, 0.95, 0.5]);
  return { labels: L.map((l, i) => [[xs[i], 2.0 + i * 0.4, -0.3], l]).filter((x) => x[1]), update(lt, d, t) { blocks.forEach((b, i) => { const k = Math.max(0.001, back((lt - 0.4 - i * 0.45) / 0.6)); b.scale.y = k; b.position.y = 0.6 + (1.2 + i * 0.4) * k / 2; }); item.position.x = -4.2 + ((lt * 0.9) % 1) * 0 + Math.min(8.4, Math.max(0, lt - 0.8) * 8.4 / Math.max(2, d - 1.5)); item.rotation.y = t * 2; } }; });
make('columns', (sc) => { plate(10); const L = labelsOf(sc, 3), v = (sc.values || []).slice(0, 3).map(Number).map((x) => (x > 0 ? x : 1)); while (v.length < 3) v.push(v.length + 1); const max = Math.max(...v), cols = [undefined, 0xE2574C, 0x2FA56A];
  const st = [-2.4, 0, 2.4].map((x, i) => stack(x, 0, Math.max(2, Math.round(16 * v[i] / max)), cols[i]));
  return { labels: L.map((l, i) => [[[-2.4, 0, 2.4][i], 0.7 + Math.max(2, Math.round(16 * v[i] / max)) * 0.19, 0], l]), update(lt) { st.forEach((s, i) => s(clamp((lt - 0.4 - i * 0.9) / 1.4))); } }; });
