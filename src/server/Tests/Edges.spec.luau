--!strict
-- Edges.crop: what the area crop keeps (docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 10).
-- A long road whose middle lies outside the area but whose end runs into it stays, or the road beds
-- laid on that end would float over nothing.

local ServerScriptService = game:GetService("ServerScriptService")
local Spec = require(script.Parent.Spec)
local Edges = require(ServerScriptService.Server.Services.MapService.Edges) :: any

local function part(parent: Instance, name: string, x: number, length: number): BasePart
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = Vector3.new(length, 0.6, 30)
	p.CFrame = CFrame.new(x, 0.3, 0)
	p.Parent = parent
	return p
end

return function(t: Spec.T)
	t.test("a long part that reaches into the area stays, wherever its middle is", function()
		local box = Instance.new("Folder")
		local reaching = part(box, "Road", 1000, 1200) -- 400 to 1600
		local turned = part(box, "Road", 0, 1200)
		turned.CFrame = CFrame.new(0, 0.3, 1000) * CFrame.Angles(0, math.pi / 2, 0) -- Z 400 to 1600
		local outside = part(box, "Road", 1300, 1200) -- 700 to 1900
		local small = part(box, "RoadBed", 1000, 60)
		Edges.crop(box, function(p: Vector3): boolean
			return p.X < 500 and p.Z < 500
		end)
		t.truthy(reaching.Parent == box, "the road reaching in along X")
		t.truthy(turned.Parent == box, "the road reaching in along Z")
		t.truthy(outside.Parent == nil, "the road wholly outside")
		t.truthy(small.Parent == nil, "the small part outside")
		box:Destroy()
	end)

	t.test(
		"the ridge covers the ground just inside a shared border, not past it or beyond its reach",
		function()
			-- North's south side (Z -1024) meets the Suburbs and the South East; the ridge heaps inward
			local under = Edges.underRidge("North")
			t.truthy(under(Vector3.new(-2914, 0, -1051)), "30 studs in")
			t.truthy(under(Vector3.new(-2914, 0, -1110)), "86 studs in")
			t.truthy(not under(Vector3.new(-2914, 0, -1200)), "176 studs in")
			t.truthy(not under(Vector3.new(-2914, 0, -1000)), "on the far side")
			t.truthy(not under(Vector3.new(0, 0, -4000)), "deep inside")
		end
	)
end
