import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, VRMUtils } from "@pixiv/three-vrm";
import { subscribe } from "../../core/bus.js";
import { animateAvatar } from "../avatar/pose.js";

export async function mountAvatar(canvas) {
  const loader = new GLTFLoader().register(parser => new VRMLoaderPlugin(parser));
  const [gltf, response] = await Promise.all([loader.loadAsync("/avatar.vrm"), fetch("/emotion-recipes")]);
  if (!response.ok) throw Error("Emotion recipes are unavailable.");
  const vrm = gltf.userData.vrm;
  if (!vrm) throw Error("The configured avatar is not a VRM model.");
  const rig = animateAvatar(vrm, await response.json());
  VRMUtils.rotateVRM0(vrm);
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 0);
  const scene = new THREE.Scene();
  scene.add(vrm.scene, new THREE.HemisphereLight(0xfff5e9, 0xd9bac5, 1.15));
  const light = new THREE.DirectionalLight(0xffe4cf, 1.55);
  light.position.set(2, 4, 3);
  scene.add(light);
  const head = new THREE.Vector3();
  vrm.humanoid.getNormalizedBoneNode("head").getWorldPosition(head);
  const camera = new THREE.PerspectiveCamera(28, 1, 0.02, 25);
  camera.position.set(0, head.y - 0.04, 1.42);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, head.y - 0.075, 0);
  controls.enableDamping = true;
  controls.enablePan = false;
  controls.minDistance = 0.8;
  controls.maxDistance = 4.5;
  controls.update();
  const resize = () => {
    const { width, height } = canvas.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(canvas);
  resize();
  subscribe(event => { if (event.type === "emotion") rig.emotion(event); });
  let previous = performance.now();
  renderer.setAnimationLoop(now => {
    const dt = Math.max(0, Math.min((now - previous) / 1000, 0.1));
    previous = now;
    rig.frame(dt);
    controls.update();
    renderer.render(scene, camera);
  });
}
