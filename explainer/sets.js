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
function person(x, z, shirt = 0x2F6FE0) {
  const p = group(x, 0, z);
  for (const s of [-0.28, 0.28]) cyl(0.2, 1.3, 0x27304A, [s, 0.65, 0], p);
  add(new T.CapsuleGeometry(0.6, 0.85, 8, 24), shirt, [0, 2.15, 0], p);
  const head = group(0, 3.55, 0, p); ball(0.62, 0xD69A70, [0, 0, 0], head);
  add(new T.SphereGeometry(0.66, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.42), 0x2B1D16, [0, 0.03, -0.02], head);
  for (const s of [-0.21, 0.21]) { ball(0.1, 0xffffff, [s, 0.04, 0.55], head); ball(0.055, 0x1a1a1a, [s, 0.04, 0.64], head); }
  add(new T.TorusGeometry(0.17, 0.035, 8, 20, Math.PI), 0x6B2A2A, [0, -0.2, 0.57], head).rotation.z = Math.PI;
  const arms = [-1, 1].map((s) => { const a = group(s * 0.72, 2.65, 0, p); add(new T.CapsuleGeometry(0.17, 0.9, 6, 12), shirt, [0, -0.5, 0], a); ball(0.2, 0xD69A70, [0, -1.15, 0], a); a.rotation.z = s * 0.28; return a; });
  return { p, arms, wave: (t) => { arms[1].rotation.z = 2.3 + Math.sin(t * 7) * 0.25; } };
}
function tree(x, z, s = 1) { const g = group(x, 0, z); g.scale.setScalar(s); cyl(0.22, 1.6, 0x8A5A34, [0, 0.8, 0], g); for (const [a, b, c, r] of [[0, 2.2, 0, 0.95], [-0.6, 1.8, 0.2, 0.65], [0.65, 1.85, -0.1, 0.7]]) ball(r, 0x3E9B4F, [a, b, c], g); return g; }
const decor = () => { tree(-6.5, -6, 1.3); tree(6.8, -7, 1.5); for (let i = 0; i < 7; i++) box(1.4, 2 + (i * 7 % 5), 1.4, [0xF2E3C9, 0xE9C9A8, 0xD9E4EE][i % 3], [-9 + i * 3, 1 + (i * 7 % 5) / 2, -16]); };
const plate = (w = 9, c = 0xEFE2C8) => box(w, 0.12, 6, c, [0, 0.06, 0]);
const make = (name, fn) => { BUILDERS[name] = (THREE, grp, sc) => { T = THREE; G = grp; decor(); return fn(sc); }; };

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
