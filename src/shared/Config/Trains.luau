--!strict
-- The trains home (owner, 2026-12-22: "trains only"): every station out in the world has one come in on
-- a timetable, wait at the platform and go back down to the Undercroft. Util/TrainSchedule works out
-- where each one is; TravelService boards them, TrainController draws them. Seconds and studs.

return table.freeze({
	FIRST = 90, -- after the server starts, the first train is heard
	EVERY = 480, -- from one train to the next at the same station
	APPROACH = 9, -- the horn, and the train rolling in
	STOP = 60, -- it stands at the platform, and can be boarded
	LEAVE = 9, -- rolling back out

	RUN = 280, -- how far down the tunnel it comes from
	LANE = -6, -- across the tunnel from its middle: the side the dead trains stand on (MapService/Landmarks)
	CAR = Vector3.new(44, 12, 10), -- Assets.Hub.TrainCar, until the sculpted train (job U4)
	NEAR = 40, -- from the middle of the platform: board from here, and still be here when it goes
	SEEN = 700, -- a station's train is only drawn for players this close

	-- The horn, over a crossing bell: heard by everyone in the area, louder at the station itself.
	HORN = table.freeze({
		id = "rbxassetid://9120248921", -- "Train Horn 1", Pro Sound Effects, in Roblox's own library
		near = 0.7, -- volume within `close` studs
		far = 0.3, -- and from `away` on
		close = 150,
		away = 1500,
	}),
})
