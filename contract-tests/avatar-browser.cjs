async page => {
  await page.waitForFunction(() => window.__vanya?.getState().avatar === "ready", undefined, {timeout: 60000});
  const canvas = page.getByTestId("avatar");
  if (!await canvas.isVisible()) throw Error("Avatar canvas is hidden");
  for (const tag of ["happy", "sad", "surprised"]) {
    await page.evaluate(tag => window.__vanya.setEmotion(tag), tag);
    await page.waitForTimeout(650);
    await canvas.screenshot({path: "docs/evidence/phase1/" + tag + ".png"});
  }
  await page.evaluate(() => window.__vanya.setEmotion("neutral"));
  for (let i = 0; i < 20; i++) {
    await canvas.screenshot({path: "docs/evidence/phase1/idle-" + String(i).padStart(2,"0") + ".png"});
    await page.waitForTimeout(120);
  }
}
