- On Ashita, xihdui hooks the game's graphics, makes and lets go of its pictures, and switches on and off only on the
  thread that draws: Ashita runs an addon's load, unload and commands on another thread while the game draws, which
  could crash the game while xihdui loaded, unloaded or took a command such as `/xh off`. Now the load is made at the
  first frame after it, each `/xh` command at the next frame (its reply a frame later), and the unload by the DLL once
  that frame is shown. The same fault crashed the game on Windower, fixed there in 0.17.7.
