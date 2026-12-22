--!strict
-- What a raised block does to a hand-to-hand hit (Config/Block).

local Block = require(script.Parent.Parent.Config.Block)

local Blocking = {}

-- Whether a block faces the attacker: `look` the way the blocker faces, `toAttacker` the way to them.
function Blocking.faces(look: Vector3, toAttacker: Vector3): boolean
	local flat = toAttacker * Vector3.new(1, 0, 1)
	if flat.Magnitude < 0.1 then
		return true -- on top of you
	end
	return look:Dot(flat.Unit) >= Block.FRONT_DOT
end

-- The damage that gets through.
function Blocking.through(amount: number, blocked: boolean): number
	return if blocked then amount * Block.TAKES else amount
end

return Blocking
