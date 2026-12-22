--!strict
-- Util/Dressing: cells, draw radii and the record codec behind client-drawn map dressing (the
-- one-map plan, job W0.2). The bake writes records and every client reads them, so a piece must
-- come back where, as big and as coloured as it was.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Capture = require(ServerScriptService.Server.Services.MapService.Capture)
local Dressing = require(ReplicatedStorage.Shared.Util.Dressing)
local Config = require(ReplicatedStorage.Shared.Config.Dressing)

return function(t: Spec.T)
	t.test("cells are CELL studs a side, negative coordinates included", function()
		local cx, cz = Dressing.cellOf(0, 0)
		t.equal(cx, 0)
		t.equal(cz, 0)
		cx, cz = Dressing.cellOf(-1, Config.CELL * 2 + 1)
		t.equal(cx, -1)
		t.equal(cz, 2)
		t.equal(Dressing.cellName(-3, 7), "-3,7")
	end)

	t.test("small pieces are drawn near, big ones out to the streaming radius", function()
		t.equal(Dressing.radiusFor(Vector3.new(1, 2, 1)), Config.NEAR)
		t.equal(Dressing.radiusFor(Vector3.new(4, 3, 4)), Config.MID)
		t.equal(Dressing.radiusFor(Vector3.new(2, 1, 30)), Config.FAR)
	end)

	t.test("a drawn piece stays until HYSTERESIS past its radius", function()
		t.equal(Dressing.wanted(100, 150, false), true)
		t.equal(Dressing.wanted(151, 150, false), false)
		t.equal(Dressing.wanted(151, 150, true), true)
		t.equal(Dressing.wanted(150 + Config.HYSTERESIS + 1, 150, true), false)
	end)

	t.test("base64 round-trips every length, padding included", function()
		for n = 0, 7 do
			local data = buffer.create(n)
			for i = 0, n - 1 do
				buffer.writeu8(data, i, (i * 97 + 13) % 256)
			end
			local text = Dressing.toBase64(data)
			t.equal(#text % 4, 0, `length {n}`)
			t.equal(buffer.tostring(Dressing.fromBase64(text)), buffer.tostring(data), `length {n}`)
		end
		t.equal(Dressing.toBase64(buffer.fromstring("Man")), "TWFu")
		t.equal(Dressing.toBase64(buffer.fromstring("Ma")), "TWE=")
	end)

	t.test("a record comes back where, how big and how coloured it was", function()
		local frame = CFrame.new(-3512.25, 4.5, 812.75) * CFrame.Angles(0.3, -2.1, 0.05)
		local records: { Dressing.Record } = {
			{
				template = 7,
				cframe = frame,
				size = Vector3.new(2.5, 0.75, 3.125),
				color = Color3.fromRGB(90, 102, 60),
				tint = Color3.fromRGB(120, 130, 80),
				radius = Config.MID,
				tiles = {},
			},
			{
				template = 65535,
				cframe = CFrame.new(10, 0, -10),
				size = Vector3.new(1, 1, 1),
				color = Color3.fromRGB(0, 255, 17),
				tint = nil,
				radius = Config.FAR,
				tiles = {},
			},
		}
		local back = Dressing.decode(Dressing.encode(records))
		t.equal(#back, 2)
		local a = back[1]
		t.equal(a.template, 7)
		t.near((a.cframe.Position - frame.Position).Magnitude, 0, 0.001, "position")
		for _, axis in { "XVector", "YVector", "ZVector" } do
			local got = (a.cframe :: any)[axis] :: Vector3
			local want = (frame :: any)[axis] :: Vector3
			t.near((got - want).Magnitude, 0, 0.001, axis)
		end
		t.near((a.size - records[1].size).Magnitude, 0, 1e-6, "size")
		t.equal(a.color, Color3.fromRGB(90, 102, 60))
		t.equal(a.tint, Color3.fromRGB(120, 130, 80))
		t.equal(back[2].template, 65535)
		t.equal(back[2].tint, nil, "no tint stays none")
		t.equal(back[2].cframe.Position, Vector3.new(10, 0, -10))
		t.equal(a.radius, Config.MID, "radius rides in the flags")
		t.equal(back[2].radius, Config.FAR)
	end)

	t.test("textures carry their tiling, four numbers each", function()
		local records: { Dressing.Record } = {
			{
				template = 1,
				cframe = CFrame.identity,
				size = Vector3.new(36, 0.2, 288),
				color = Color3.new(1, 1, 1),
				radius = Config.NEAR,
				tiles = { 36, 12, 0.5, -144, 4, 4, 0, 1.25 },
			},
		}
		local back = Dressing.decode(Dressing.encode(records))
		t.equal(#back[1].tiles, 8)
		t.equal(back[1].radius, Config.NEAR)
		for i, v in records[1].tiles do
			t.near(back[1].tiles[i], v, 1e-5, `tile {i}`)
		end
	end)

	t.test("every radius class survives the round trip, INTERIOR included", function()
		for _, radius in Dressing.RADII do
			local back = Dressing.decode(Dressing.encode({
				{
					template = 2,
					cframe = CFrame.identity,
					size = Vector3.one,
					color = Color3.new(1, 1, 1),
					radius = radius,
					tiles = {},
				},
			}))
			t.equal(back[1].radius, radius, `radius {radius}`)
		end
		t.equal(#Dressing.RADII, 4)
	end)

	t.test("text that isn't whole records fails to read rather than misreading", function()
		local text = Dressing.encode({
			{
				template = 3,
				cframe = CFrame.identity,
				size = Vector3.one,
				color = Color3.new(1, 1, 1),
				radius = Config.MID,
				tiles = { 4, 4, 0, 0 },
			},
		})
		local cut = string.sub(text, 1, #text - 8)
		t.equal((pcall(Dressing.decode, cut)), false, "a record cut short")
	end)

	t.test("a kit model's size sets every part's radius", function()
		local kit = Instance.new("Model")
		kit.Name = "OakA"
		local trunk = Instance.new("Part")
		trunk.Size = Vector3.new(2, 24, 2)
		trunk.Parent = kit
		local leaves = Instance.new("Part")
		leaves.Size = Vector3.new(8, 8, 8)
		leaves.Position = Vector3.new(0, 14, 0)
		leaves.Parent = kit
		t.equal(Capture.radius(leaves, kit), Config.FAR, "leaves go with the trunk")
		t.equal(Capture.radius(leaves, nil), Config.MID, "alone, by its own size")
		kit:Destroy()
	end)

	t.test("a turned piece keeps its turn through the quaternion, upside down included", function()
		for _, frame in
			{
				CFrame.Angles(math.pi, 0, 0),
				CFrame.Angles(0, math.pi, 0),
				CFrame.Angles(0, 0, math.pi),
				CFrame.Angles(math.pi / 2, math.pi / 3, -math.pi / 5),
			}
		do
			local x, y, z, w = Dressing.quaternion(frame)
			local back = CFrame.new(0, 0, 0, x, y, z, w)
			t.near((back.LookVector - frame.LookVector).Magnitude, 0, 1e-4, "look")
			t.near((back.UpVector - frame.UpVector).Magnitude, 0, 1e-4, "up")
		end
	end)
end
