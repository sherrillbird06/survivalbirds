--!strict
-- TerrainPalette: every ground has a wet twin in a free slot, the engine's grass grows on none, and a
-- missing variant is reported instead of painting the ground purple.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.TerrainPalette)
local TerrainPalette = require(ReplicatedStorage.Shared.Util.TerrainPalette)
local Spec = require(script.Parent.Spec)

return function(t: Spec.T)
	local plan = TerrainPalette.plan()
	local count = #Config.GROUNDS

	t.test("twelve grounds, each with a wet twin twelve slots on", function()
		t.equal(count, 12)
		t.equal(#plan, 24)
		for i = 1, count do
			local dry, wet = plan[i], plan[i + count]
			t.equal(wet.name, dry.name)
			t.equal(wet.slot, dry.slot + count)
			t.equal(wet.base, dry.base, "a twin keeps its base, so grass and footsteps match")
			t.equal(wet.variant, dry.variant .. "_Wet")
			t.truthy(wet.tint.R < dry.tint.R and wet.tint.G < dry.tint.G, "wet ground is darker")
		end
	end)

	t.test("no slot is used twice and none is the engine's", function()
		local seen: { [number]: boolean } = {}
		for _, entry in plan do
			t.truthy(entry.slot >= 23 and entry.slot <= 63, entry.variant)
			t.truthy(not seen[entry.slot], entry.variant)
			seen[entry.slot] = true
		end
	end)

	t.test("a zone's own three materials and their twins still fit", function()
		local last = Config.FIRST_SLOT + #plan - 1
		t.truthy(last + Config.ZONE_EXTRAS * 2 <= Config.LAST_SLOT)
	end)

	t.test("the engine's grass blades grow on no ground, and the meadows still sound like grass", function()
		for _, ground in Config.GROUNDS do
			local meadow = ground.name == "RuderalMeadow" or ground.name == "DryMeadow"
			t.truthy(ground.base ~= Enum.Material.Grass, ground.name)
			t.equal(ground.base == Enum.Material.LeafyGrass, meadow, ground.name)
			t.truthy(ground.base ~= Enum.Material.Brick, ground.name)
		end
	end)

	t.test("slotOf finds both halves and refuses a name it doesn't know", function()
		t.equal(TerrainPalette.slotOf("RuderalMeadow"), 23)
		t.equal(TerrainPalette.slotOf("ConcreteSlab", true), 46)
		t.truthy(not pcall(TerrainPalette.slotOf, "Lawn"))
	end)

	t.test("water is murky and still", function()
		t.truthy(Config.WATER.transparency >= 0.1 and Config.WATER.transparency <= 0.25)
		t.truthy(Config.WATER.waveSize <= 0.05)
	end)

	t.test("apply sets the slots it has a variant for and names the rest", function()
		local painted: { [number]: string } = {}
		local terrain = {}
		function terrain.SetMaterialSlot(_, slot: number, _: Enum.Material, variant: string, _: Color3)
			painted[slot] = variant
		end
		local library = Instance.new("Folder")
		for i, entry in plan do
			if i > 2 then
				local variant = Instance.new("MaterialVariant")
				variant.Name = entry.variant
				variant.BaseMaterial = entry.base
				variant.Parent = library
			end
		end
		local wrongBase = Instance.new("MaterialVariant")
		wrongBase.Name = plan[2].variant
		wrongBase.BaseMaterial = Enum.Material.Brick
		wrongBase.Parent = library

		local missing = TerrainPalette.apply((terrain :: any) :: Terrain, library)
		library:Destroy()
		t.equal(#missing, 2)
		t.equal(missing[1], plan[1].variant, "no variant at all")
		t.equal(missing[2], plan[2].variant, "a variant on the wrong base")
		t.truthy(painted[plan[1].slot] == nil and painted[plan[2].slot] == nil, "left alone")
		t.equal(painted[plan[3].slot], plan[3].variant)
		t.equal(painted[plan[#plan].slot], plan[#plan].variant)
	end)

	t.test("more grounds than slots is an error", function()
		local many: { Config.Ground } = {}
		for i = 1, 21 do
			many[i] =
				{ name = `G{i}`, base = Enum.Material.Ground, tint = Color3.new(1, 1, 1), puddles = false }
		end
		t.truthy(not pcall(TerrainPalette.plan, many))
	end)
end
