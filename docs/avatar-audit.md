# Local avatar audit

Inspected the JSON chunk and skin joint indices of the supplied GLB. The VRMC_vrm specification version is **1.0**. Gaze uses bone rotation. The model has 54 mapped humanoid bones and 121 distinct skin joints.

## Expressions

The export contains 14 presets, each with one morph target binding. The facial presets are happy, angry, sad, relaxed, surprised and neutral. The mouth shapes are aa, ih, ou, ee and oh. The eyelids expose blink, blinkLeft and blinkRight. There are no custom expressions.

Use the surprised preset directly. Curious combines a little surprise with relaxed cheeks, a tilted head, an off-center gaze and a forward lean. Tease mixes a half-smile and a left wink. The recipe file uses degrees for head and torso offsets. Idle rotations add to those offsets once per frame.

At runtime, enumerate the keys of vrm.expressionManager.expressionMap and apply weights by those names with setValue. The normalized humanoid nodes provide a consistent animation frame. [three-vrm expression manager](https://pixiv.github.io/three-vrm/docs/classes/three-vrm-core.VRMExpressionManager.html)

## Humanoid bone slots

hips, spine, chest, upperChest, neck, head, leftEye, rightEye, leftUpperLeg, leftLowerLeg, leftFoot, leftToes, rightUpperLeg, rightLowerLeg, rightFoot, rightToes, leftShoulder, leftUpperArm, leftLowerArm, leftHand, rightShoulder, rightUpperArm, rightLowerArm, rightHand, leftThumbMetacarpal, leftThumbProximal, leftThumbDistal, leftIndexProximal, leftIndexIntermediate, leftIndexDistal, leftMiddleProximal, leftMiddleIntermediate, leftMiddleDistal, leftRingProximal, leftRingIntermediate, leftRingDistal, leftLittleProximal, leftLittleIntermediate, leftLittleDistal, rightThumbMetacarpal, rightThumbProximal, rightThumbDistal, rightIndexProximal, rightIndexIntermediate, rightIndexDistal, rightMiddleProximal, rightMiddleIntermediate, rightMiddleDistal, rightRingProximal, rightRingIntermediate, rightRingDistal, rightLittleProximal, rightLittleIntermediate, rightLittleDistal.

## Additional skin joints

Root, J_Sec_L_SkirtSide0_01, J_Sec_L_SkirtSide1_01, J_Sec_L_SkirtSide2_01, J_Sec_L_SkirtSide2_end_01, J_Sec_R_SkirtSide0_01, J_Sec_R_SkirtSide1_01, J_Sec_R_SkirtSide2_01, J_Sec_R_SkirtSide2_end_01, J_Sec_L_Bust1, J_Sec_L_Bust2, J_Sec_R_Bust1, J_Sec_R_Bust2, J_Sec_Hair1_01, J_Sec_Hair2_01, J_Sec_Hair1_02, J_Sec_Hair2_02, J_Sec_Hair3_02, J_Sec_Hair1_03, J_Sec_Hair2_03, J_Sec_Hair3_03, J_Sec_Hair4_03, J_Sec_Hair1_04, J_Sec_Hair2_04, J_Sec_Hair3_04, J_Sec_Hair4_04, J_Sec_Hair1_05, J_Sec_Hair2_05, J_Sec_Hair3_05, J_Sec_Hair1_06, J_Sec_Hair2_06, J_Sec_Hair3_06, J_Sec_Hair4_06, J_Sec_Hair1_07, J_Sec_Hair2_07, J_Sec_Hair3_07, J_Sec_Hair4_07, J_Sec_L_SkirtBack0_01, J_Sec_L_SkirtBack1_01, J_Sec_L_SkirtBack2_01, J_Sec_L_SkirtBack2_end_01, J_Sec_L_SkirtFront0_01, J_Sec_L_SkirtFront1_01, J_Sec_L_SkirtFront2_01, J_Sec_L_SkirtFront2_end_01, J_Sec_L_CoatSkirtBack_01, J_Sec_L_CoatSkirtBack_end_01, J_Sec_L_CoatSkirtFront_01, J_Sec_L_CoatSkirtFront_end_01, J_Sec_L_CoatSkirtSide1_01, J_Sec_L_CoatSkirtSide2_01, J_Sec_L_CoatSkirtSide2_end_01, J_Sec_R_SkirtBack0_01, J_Sec_R_SkirtBack1_01, J_Sec_R_SkirtBack2_01, J_Sec_R_SkirtBack2_end_01, J_Sec_R_SkirtFront0_01, J_Sec_R_SkirtFront1_01, J_Sec_R_SkirtFront2_01, J_Sec_R_SkirtFront2_end_01, J_Sec_R_CoatSkirtBack_01, J_Sec_R_CoatSkirtBack_end_01, J_Sec_R_CoatSkirtFront_01, J_Sec_R_CoatSkirtFront_end_01, J_Sec_R_CoatSkirtSide1_01, J_Sec_R_CoatSkirtSide2_01, J_Sec_R_CoatSkirtSide2_end_01.

The model remains local under the terms recorded in [the asset register](../assets/ASSETS.md).
