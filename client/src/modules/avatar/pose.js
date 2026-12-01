import * as THREE from "three";

export function animateAvatar(vrm, recipes) {
  const bones = vrm.humanoid;
  const bone = name => bones.getNormalizedBoneNode(name);
  const manager = vrm.expressionManager;
  const weights = {};
  const pose = { tilt: 0, pitch: 0, gaze: 0, lean: 0 };
  const channels = new Set(Object.values(recipes).flatMap(r => Object.keys(r.weights)));
  const target = new THREE.Object3D();
  if (vrm.lookAt) vrm.lookAt.target = target;
  for (const [name, angle] of [["leftUpperArm", -1.12], ["rightUpperArm", 1.12]]) {
    const arm = bone(name);
    if (arm) arm.rotation.z = angle;
  }
  let tag = "neutral", strength = 0, age = 0, t = 0;
  const radians = THREE.MathUtils.degToRad;
  return {
    emotion(event) {
      if (!Object.hasOwn(recipes, event.tag)) return;
      tag = event.tag;
      age = 0;
      strength = THREE.MathUtils.clamp(event.intensity, 0, 1);
    },
    frame(dt) {
      t += dt;
      age += dt;
      const recipe = recipes[tag];
      const amount = strength * Math.exp(-Math.max(0, age - 1.8) * 1.2);
      const mix = 1 - Math.exp(-dt * 9);
      for (const name of channels) {
        const weight = (recipe.weights[name] || 0) * amount;
        weights[name] = THREE.MathUtils.lerp(weights[name] || 0, weight, mix);
        if (manager.getExpression(name)) manager.setValue(name, weights[name]);
      }
      for (const key of Object.keys(pose)) pose[key] = THREE.MathUtils.lerp(pose[key], recipe[key] * amount, mix);
      const blink = Math.max(0, 1 - Math.abs((t % 3.7) - 2.1) / 0.13);
      manager.setValue("blink", blink);
      const head = bone("head"), chest = bone("chest"), spine = bone("spine");
      head.rotation.set(radians(pose.pitch) + 0.018 * Math.sin(1.3*t), 0.05 * Math.sin(0.72*t),
                        radians(pose.tilt) + 0.018 * Math.sin(0.81*t));
      chest.rotation.x = radians(pose.lean) + 0.028 * Math.sin(t*1.8);
      spine.rotation.z = 0.023 * Math.sin(t*0.95);
      target.position.set(pose.gaze + 0.11*Math.sin(t*1.1), 1.5 + 0.07*Math.cos(t*0.85), 1.8);
      target.updateMatrixWorld();
      vrm.update(dt);
    }
  };
}
