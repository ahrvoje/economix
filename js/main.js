'use strict';
/* Start, then look for a new update each minute. */
(() => {
  async function look() {
    try {
      await economix.controller.checkIndex();
      await economix.wall.update();
      economix.bar.say('');
    } catch (e) {
      if (!economix.controller.names().length) await economix.wall.update();
      economix.bar.say(e.message);
    }
  }
  document.fonts.ready.then(look);
  setInterval(look, 60000);
})();
