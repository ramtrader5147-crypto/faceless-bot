// Realistic animated people: Microsoft Rocketbox avatars (MIT licence, see models/), converted to GLB.
import { GLTFLoader } from './vendor/jsm/loaders/GLTFLoader.js';
import { clone } from './vendor/jsm/utils/SkeletonUtils.js';

export const PEOPLE = {
  real_man: 5.6, real_woman: 5.4, real_business: 5.6, real_businesswoman: 5.4, real_boy: 4.1, real_girl: 4.0,
  real_teacher: 5.4, real_uncle: 5.6, real_doctor: 5.4, real_police: 5.6,
};
let T, model, height, actors = [];
export async function load(THREE, key) {
  if (!PEOPLE[key]) return;
  T = THREE; height = PEOPLE[key]; model = await new GLTFLoader().loadAsync(`models/${key.slice(5)}.glb`);
}
export const ready = () => !!model;

// Stand a person at (x, z). Returns the same shape as the toy characters, so every scene can use it.
export function actor(parent, x, z) {
  const p = new T.Group(); p.position.set(x, 0, z); parent.add(p);
  const body = clone(model.scene); p.add(body);
  body.updateMatrixWorld(true);
  const box = new T.Box3().setFromObject(body, true); body.scale.multiplyScalar(height / (box.max.y - box.min.y)); body.position.y = -box.min.y * body.scale.y;
  body.traverse((o) => {
    if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false;
    for (const m of [o.material].flat()) if (m.transparent || m.alphaTest) { m.transparent = false; m.alphaTest = 0.45; m.depthWrite = true; }
  });
  const mixer = new T.AnimationMixer(body), acts = {};
  for (const clip of model.animations) { acts[clip.name] = mixer.clipAction(clip); acts[clip.name].play(); acts[clip.name].weight = 0; }
  const a = { p, mixer, acts, waves: false, arms: [new T.Group(), new T.Group()] };
  a.wave = () => { a.waves = true; };
  actors.push(a); return a;
}
// Pose everyone for this moment: wave as the scene opens (if asked), then talk with the hands.
export function tick(lt, t) {
  for (const a of actors) {
    const w = a.waves ? Math.max(0, Math.min(1, (2.6 - lt) / 0.5)) : 0;
    if (a.acts.wave) a.acts.wave.weight = w;
    if (a.acts.talk) a.acts.talk.weight = 1 - w;
    a.mixer.setTime(t);
  }
}
