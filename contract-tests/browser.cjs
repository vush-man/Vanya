async page => {
  await page.waitForFunction(() => window.__vanya?.getState().connection === "connected");
  await page.evaluate(() => window.__vanya.sendText("/demo"));
  const log = page.getByTestId("events");
  await log.locator('[data-event="turn_end"]').last().waitFor();
  for (const type of ["text_delta","emotion","gesture","message_break","audio_chunk","error","turn_end"]) {
    if (!await log.locator(`[data-event="${type}"]`).first().isVisible())
      throw Error("Missing visible " + type);
  }
  const state = await page.evaluate(() => window.__vanya.getState());
  const metrics = await page.evaluate(() => window.__vanya.getMetrics());
  if (state.activity !== "idle" || !(metrics.session_cost > 0) || metrics.daily_cost < metrics.session_cost)
    throw Error("Incorrect debug state or accounting");
  if (!(await log.innerText()).includes("Note kr leti hu.")) throw Error("Missing display text");
}
