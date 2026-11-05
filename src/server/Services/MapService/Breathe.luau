--!strict
-- Called from inside long build loops: hands the server back now and then, because a build
-- that runs too long without yielding gets stopped by the script timeout on a slow machine.

local YIELD_SECONDS = 0.25

local lastYield = os.clock()

local function breathe()
	if os.clock() - lastYield > YIELD_SECONDS then
		task.wait()
		lastYield = os.clock()
	end
end

return breathe
