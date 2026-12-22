--!strict
-- Switches the lamps MapService tagged (Config/NightLights): on one by one as it gets dark, off one
-- by one at dawn, the bulb and its glow with the light. Of those burning, only the nearest few cast
-- shadows.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local NightLights = require(ReplicatedStorage.Shared.Config.NightLights)
local DayCycle = require(ReplicatedStorage.Shared.Util.DayCycle)
local NightLight = require(ReplicatedStorage.Shared.Util.NightLight)

local TICK = 0.5

type Lamp = {
	light: Light,
	bulb: BasePart,
	turn: number,
	lit: Enum.Material, -- what the bulb is made of while it burns
	casts: boolean, -- it was built to cast shadows
	on: boolean?,
}

local lamps: { [Instance]: Lamp } = {}

local NightLightController = {}

local function switch(lamp: Lamp, on: boolean)
	lamp.on = on
	lamp.light.Enabled = on
	-- a dead bulb is grey glass, not a lit one
	lamp.bulb.Material = if on then lamp.lit else Enum.Material.Glass
	local glow = lamp.bulb:FindFirstChildOfClass("BillboardGui")
	if glow then
		glow.Enabled = on
	end
end

local function add(light: Instance)
	local bulb = light.Parent
	if not (light:IsA("Light") and bulb and bulb:IsA("BasePart")) then
		return
	end
	lamps[light] = {
		light = light,
		bulb = bulb,
		turn = NightLight.turn(bulb.Position.X, bulb.Position.Z),
		lit = bulb.Material,
		casts = light.Shadows,
		on = nil,
	}
	light.Shadows = false
	switch(lamps[light], NightLight.isOn(DayCycle.now(), lamps[light].turn, DayCycle.SECONDS))
end

-- Streamed out: it goes back as it was built, since the same lamp may come back.
local function remove(light: Instance)
	local lamp = lamps[light]
	if lamp then
		lamps[light] = nil
		switch(lamp, true)
		lamp.light.Shadows = lamp.casts
	end
end

local function update()
	local hour = DayCycle.now()
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local near: { { lamp: Lamp, distance: number } } = {}
	for _, lamp in lamps do
		local on = NightLight.isOn(hour, lamp.turn, DayCycle.SECONDS)
		if lamp.on ~= on then
			switch(lamp, on)
		end
		if on and lamp.casts then
			local distance = (lamp.bulb.Position - eye).Magnitude
			if distance <= NightLights.SHADOW_REACH then
				table.insert(near, { lamp = lamp, distance = distance })
			elseif lamp.light.Shadows then
				lamp.light.Shadows = false
			end
		end
	end
	table.sort(near, function(a, b)
		return a.distance < b.distance
	end)
	for index, entry in near do
		local shadows = index <= NightLights.SHADOWS
		if entry.lamp.light.Shadows ~= shadows then
			entry.lamp.light.Shadows = shadows
		end
	end
end

function NightLightController.start()
	CollectionService:GetInstanceAddedSignal(NightLights.TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(NightLights.TAG):Connect(remove)
	for _, light in CollectionService:GetTagged(NightLights.TAG) do
		add(light)
	end
	while true do
		debug.profilebegin("AG_NightLights")
		update()
		debug.profileend()
		task.wait(TICK)
	end
end

return NightLightController
