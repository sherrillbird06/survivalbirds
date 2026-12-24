--!strict
-- What each station's train is doing (pure). `elapsed` is seconds since the server's trains started
-- running (Workspace's TrainsFrom), `index` the station's place among its area's `count` stations: they
-- take turns, so one horn means one train. Server and clients work it out alike (Config/Trains).

local Map = require(script.Parent.Parent.Config.Map)
local Trains = require(script.Parent.Parent.Config.Trains)

export type Phase = "Away" | "Arriving" | "Stopped" | "Leaving"

local TrainSchedule = {}

local function sinceFirst(elapsed: number, index: number, count: number): number
	return elapsed - Trains.FIRST - Trains.EVERY * (index - 1) / count
end

-- The phase, and how long it has been going on.
function TrainSchedule.at(elapsed: number, index: number, count: number): (Phase, number)
	local since = sinceFirst(elapsed, index, count)
	if since < 0 then
		return "Away", 0
	end
	local into = since % Trains.EVERY
	if into < Trains.APPROACH then
		return "Arriving", into
	end
	into -= Trains.APPROACH
	if into < Trains.STOP then
		return "Stopped", into
	end
	into -= Trains.STOP
	if into < Trains.LEAVE then
		return "Leaving", into
	end
	return "Away", into - Trains.LEAVE
end

-- Seconds until the station's next train is heard (0 as it is).
function TrainSchedule.untilNext(elapsed: number, index: number, count: number): number
	local since = sinceFirst(elapsed, index, count)
	return if since < 0 then -since else -since % Trains.EVERY
end

-- How far down the tunnel the train is: 0 at the platform. It brakes in and pulls away gently.
function TrainSchedule.offset(phase: Phase, into: number): number
	if phase == "Arriving" then
		return Trains.RUN * (1 - math.clamp(into / Trains.APPROACH, 0, 1)) ^ 2
	elseif phase == "Leaving" then
		return Trains.RUN * math.clamp(into / Trains.LEAVE, 0, 1) ^ 2
	end
	return if phase == "Stopped" then 0 else Trains.RUN
end

export type Track = {
	platform: Vector3, -- where you board: at the car's side, chest high
	stop: CFrame, -- the car's floor-level middle at the platform, its length along x
	out: Vector3, -- unit, toward the tunnel it comes from
}

-- Where a metro station's train stops and which tunnel it uses: the first line through the station
-- (Config/Map METRO). nil when the station is on no line.
function TrainSchedule.track(id: string): Track?
	local metro = Map.METRO
	local here = metro.stations[id]
	for _, line in metro.lines do
		local other = if line[1] == id then line[2] elseif line[2] == id then line[1] else nil
		if here and other then
			local out = (metro.stations[other] - here).Unit
			local turn = if math.abs(out.X) > math.abs(out.Z)
				then CFrame.identity
				else CFrame.Angles(0, math.pi / 2, 0) -- as MapService/Landmarks turns its tunnels
			local floor = CFrame.new(here.X, metro.floorY, here.Z) * turn
			return {
				platform = (floor * CFrame.new(0, 3, Trains.LANE + Trains.CAR.Z / 2 + 1.5)).Position,
				stop = floor * CFrame.new(0, 0, Trains.LANE),
				out = out,
			}
		end
	end
	return nil
end

return table.freeze(TrainSchedule)
