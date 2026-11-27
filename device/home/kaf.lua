-- The sleep button in lean mode. On every press the Kindle's power service
-- asks Amazon's framework (com.lab126.kaf) for frameworkStarted, and with the
-- framework stopped it gets no answer and ignores the button ("Splash screen
-- is on"). This holds that name and answers 1, nothing else. lean.sh starts
-- it once the framework is stopped; amazon.sh ends it before starting the
-- framework again, which needs the name back.
require("liblipclua")
-- A framework that has only just stopped may not have let go of the name:
-- asked again once a second for ten seconds before giving up (lean.sh looks).
local held
for _ = 1, 10 do
  local ok, h = pcall(lipc.init, "com.lab126.kaf")
  if ok and h then held = h; break end
  os.execute("sleep 1")
end
if not held then os.exit(1) end
held:register_int_property("frameworkStarted", "r").value = 1
-- The binding answers on its own thread; this only has to stay alive.
while true do os.execute("sleep 86400") end
