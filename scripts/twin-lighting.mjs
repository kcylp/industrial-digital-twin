// twin-lighting.mjs — 实时端对齐离线渲染：环境光 / 太阳 / 色调 + lightmap（three r187，WebGL2）
// 零侵入：默认不改宿主的 renderer 和 scene.environment；只有 own:true（我们自己的独立页面）才接管。
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

// three 的标准材质里，lightMap 走 irradiance、环境漫反射走 iblIrradiance，两者相加 = 天光算两遍。
// 打补丁：有 lightMap 的材质，用 lightMap 取代环境漫反射（环境的镜面反射保留）。补丁失配时不打，并告警。
const LM_FROM = 'irradiance += lightMapIrradiance;';
const IBL_FROM = 'iblIrradiance += getIBLIrradiance( geometryNormal );';
function patchLightmapChunk() {
  const src = THREE.ShaderChunk.lights_fragment_maps;
  if (!src.includes(LM_FROM) || !src.includes(IBL_FROM)) return null;
  return src.replace(LM_FROM, 'iblIrradiance += lightMapIrradiance;').replace(IBL_FROM, '');
}

export async function applyLightmaps(root, { basePath = '', mode = 'replace-ibl' } = {}) {
  const loader = new HDRLoader(); const patched = mode === 'replace-ibl' ? patchLightmapChunk() : null;
  if (mode === 'replace-ibl' && !patched) console.warn('[twin] three 版本的 lights_fragment_maps 已变，lightmap 补丁未生效，天光会偏亮');
  const users = new Map(); root.traverse(o => { if (o.isMesh) users.set(o.material, (users.get(o.material) || 0) + 1); });
  const undo = [], textures = new Map();
  const jobs = [];
  root.traverse(o => {
    const file = o.userData?.twin_lightmap; if (!o.isMesh || !file) return;
    if (!o.geometry.attributes.uv1) { console.warn('[twin] ' + o.name + ' 缺 TEXCOORD_1，跳过 lightmap'); return; }
    jobs.push((async () => {
      let tex = textures.get(file);
      if (!tex) {
        tex = await loader.loadAsync(basePath + file);
        tex.channel = 1; tex.flipY = false; tex.colorSpace = THREE.LinearSRGBColorSpace;
        tex.generateMipmaps = false; tex.minFilter = THREE.LinearFilter; tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true;
        textures.set(file, tex);
      }
      const orig = o.material; const m = users.get(orig) > 1 ? orig.clone() : orig;
      undo.push([o, orig, m, m.lightMap, m.lightMapIntensity, m.onBeforeCompile, m.customProgramCacheKey]);
      m.lightMap = tex; m.lightMapIntensity = o.userData.twin_lightmap_intensity ?? Math.PI;
      if (patched) {
        m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_maps>', patched); };
        m.customProgramCacheKey = () => 'twin-lightmap-v1';
      }
      m.needsUpdate = true; o.material = m;
    })());
  });
  await Promise.all(jobs);
  return {
    count: undo.length,
    dispose() {
      for (const [o, orig, m, lm, li, obc, key] of undo) {
        if (m !== orig) m.dispose(); else { m.lightMap = lm; m.lightMapIntensity = li; m.onBeforeCompile = obc; m.customProgramCacheKey = key; m.needsUpdate = true; }
        o.material = orig;
      }
      textures.forEach(t => t.dispose());
    },
  };
}

// profile = render-profile.json（twin_render.py 产出）；parent = 我们的模型根节点（灯挂在它下面，dispose 一并移除）
export async function applyRenderProfile({ profile, scene, renderer, parent, basePath = '', own = false, shadows = true }) {
  const saved = { toneMapping: renderer.toneMapping, exposure: renderer.toneMappingExposure, env: scene.environment,
                  envI: scene.environmentIntensity, envR: scene.environmentRotation.clone(), bg: scene.background,
                  bgR: scene.backgroundRotation.clone(), bgI: scene.backgroundIntensity };
  const created = [];
  if (own) {
    renderer.toneMapping = THREE[profile.toneMapping] ?? THREE.NeutralToneMapping;
    renderer.toneMappingExposure = profile.toneMappingExposure ?? 1;
    if (profile.environment) {
      const hdr = await new HDRLoader().loadAsync(basePath + profile.environment.file);
      hdr.mapping = THREE.EquirectangularReflectionMapping;
      const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromEquirectangular(hdr).texture; pm.dispose();
      scene.environment = env; scene.environmentIntensity = profile.environment.intensity;
      scene.environmentRotation.set(0, profile.environment.rotationY, 0);
      created.push(env, hdr);
      saved.hdr = hdr;
    }
  }
  const lights = (profile.suns || []).map(s => {
    const L = new THREE.DirectionalLight(new THREE.Color().setRGB(...s.color, THREE.LinearSRGBColorSpace), s.intensity);
    L.name = 'TWIN_' + s.name;
    const d = new THREE.Vector3(...s.direction).normalize();
    L.position.copy(d.clone().multiplyScalar(-60)); L.target.position.set(0, 0, 0);
    if (shadows && s.castShadow) {
      L.castShadow = true; L.shadow.mapSize.set(4096, 4096); L.shadow.bias = -0.0002; L.shadow.normalBias = 0.02;
      L.shadow.radius = Math.max(1, s.angleDeg * 2);
      const c = L.shadow.camera; c.left = c.bottom = -20; c.right = c.top = 20; c.near = 1; c.far = 140;
    }
    parent.add(L, L.target); return L;
  });
  return {
    lights, hdr: saved.hdr ?? null,
    dispose() {
      lights.forEach(L => { L.shadow?.map?.dispose(); L.removeFromParent(); L.target.removeFromParent(); L.dispose(); });
      if (own) {
        renderer.toneMapping = saved.toneMapping; renderer.toneMappingExposure = saved.exposure;
        scene.environment = saved.env; scene.environmentIntensity = saved.envI; scene.environmentRotation.copy(saved.envR);
        scene.background = saved.bg; scene.backgroundRotation.copy(saved.bgR); scene.backgroundIntensity = saved.bgI;
        created.forEach(t => t.dispose());
      }
    },
  };
}

// 机位：把 render-profile 里的 SHOT_* 套到相机上（与 Cycles 出图同一视角，可直接做 FLIP 对比）
export function applyShot(camera, shot) {
  camera.position.set(...shot.position); camera.quaternion.set(...shot.quaternion);
  camera.fov = shot.fov; camera.aspect = shot.aspect; camera.near = shot.near; camera.far = shot.far; camera.updateProjectionMatrix();
}

// 阴影：不透明网格投射+接收；玻璃（transmission）与半透明不投影——Cycles 里光会穿过玻璃，shadow map 不会
export function prepareShadows(root) {
  root.traverse(o => {
    if (!o.isMesh) return;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    const clear = ms.some(m => (m.transmission ?? 0) > 0 || (m.transparent && m.opacity < 0.9));
    o.castShadow = !clear; o.receiveShadow = true;
  });
}
