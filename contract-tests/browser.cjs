async page => {
  await page.waitForFunction(() => window.__vanya?.getState().connection === "connected");
  await page.evaluate(() => {
    window.bubbleTimes = [];
    const chat = document.querySelector('[data-testid="bubbles"]');
    const observer = new MutationObserver(records => {
      for (const record of records)
        for (const node of record.addedNodes)
          if (node.dataset?.testid === "vanya-bubble") window.bubbleTimes.push(performance.now());
    });
    observer.observe(chat, {childList:true});
    window.__vanya.sendText("/demo");
  });
  await page.getByTestId("debug-toggle").click();
  const log = page.getByTestId("events");
  await log.locator('[data-event="turn_end"]').last().waitFor();
  for (const type of ["text_delta","emotion","gesture","message_break","audio_chunk","error","turn_end"]) {
    if (!await log.locator(`[data-event="${type}"]`).first().isVisible())
      throw Error("Missing visible " + type);
  }
  const times = await page.evaluate(() => window.bubbleTimes);
  if (times.length !== 2 || times[1] - times[0] < 290) throw Error("Missing typing pause");
  if ((await page.locator("body").innerText()).includes("Note kar leti hoon.")) throw Error("Exposed speech text");
  const state = await page.evaluate(() => window.__vanya.getState());
  const metrics = await page.evaluate(() => window.__vanya.getMetrics());
  if (state.activity !== "idle" || !(metrics.session_cost > 0) || metrics.daily_cost < metrics.session_cost)
    throw Error("Incorrect debug state or accounting");
  if (!(await log.innerText()).includes("Note kr leti hu.")) throw Error("Missing display text");
}
