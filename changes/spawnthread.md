- On Ashita, `/xh build` froze the game for good: the build's window was started on the game's own thread, and Windows never
  came back from it. The DLL now starts it from a thread of its own, so the game never waits for it; if Windows hasn't
  opened the window after 15 seconds, xihdui says so once and tells you to run build.cmd in the addon folder.
