--!strict
-- EnemyAttack: every NPC attack clip, played to land on Config/Melee's tell, meets the quality
-- bar's minimums (tell 0.34 s or more, live 2-4 frames, recovery 0.17 s or more), and a blow only
-- lands in reach and in front.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local MeleeConfig = require(ReplicatedStorage.Shared.Config.Melee)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local EnemyAttack = require(ReplicatedStorage.Shared.Util.EnemyAttack)

return function(t: Spec.T)
	t.test("blades cut, bare hands claw, and the heavy blow has its own clip", function()
		t.equal(EnemyAttack.clipFor(true, false), "Cut")
		t.equal(EnemyAttack.clipFor(true, true), "Heavy")
		t.equal(EnemyAttack.clipFor(false, false), "Claw")
		t.equal(EnemyAttack.clipFor(false, true), "ClawHeavy")
	end)

	t.test("each clip's HitStart lands on the tell's wind-up and meets the minimums", function()
		local tells = MeleeConfig.TELLS
		for _, heavy in { false, true } do
			for _, blade in { true, false } do
				local clip = EnemyAttack.clipFor(blade, heavy)
				local windup = if heavy then tells.heavyWindup else tells.windup
				local speed = EnemyAttack.speedFor(clip, windup)
				local tell, live, recovery = EnemyAttack.measure(clip, speed)
				t.truthy(math.abs(tell - windup) < 1e-6, `{clip} lands on {windup}`)
				t.truthy(EnemyAttack.meetsMinimums(clip, speed), `{clip}: {tell} / {live} / {recovery}`)
				t.truthy(Clips.NPC[clip] ~= nil, `{clip} has an id slot in Clips.NPC`)
				t.truthy(Clips.OWNS[clip] ~= nil, `{clip} owns its regions`)
			end
		end
	end)

	t.test("a blow lands in reach and in front, not behind or out of reach", function()
		local at = CFrame.lookAt(Vector3.zero, Vector3.new(0, 0, -1))
		t.truthy(EnemyAttack.canHit(at, Vector3.new(0, 1, -4), 5), "ahead, in reach")
		t.truthy(EnemyAttack.canHit(at, Vector3.new(0, 0, -6.2), 5), "a step back during the tell")
		t.truthy(not EnemyAttack.canHit(at, Vector3.new(0, 0, -7), 5), "out of reach")
		t.truthy(not EnemyAttack.canHit(at, Vector3.new(0, 0, 4), 5), "behind")
		t.truthy(not EnemyAttack.canHit(at, Vector3.new(4, 0, 0.5), 5), "beside and behind the shoulder")
		t.truthy(EnemyAttack.canHit(at, Vector3.new(0.2, 0, 0.1), 5), "on top of it")
	end)
end
