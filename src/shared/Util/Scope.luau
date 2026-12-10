--!strict
-- A scoped sight's view (HudController/Scope): how far it has faded in, and the black ring's size.

local Scope = {}

Scope.DIAMETER_SHARE = 0.92 -- the lens, as a share of the screen's short side

-- How far the scope view has faded in: none until the aim passes `threshold` (the point the view
-- goes first person), full when aimed all the way in.
function Scope.alpha(aimAlpha: number, threshold: number): number
	if threshold >= 1 then
		return if aimAlpha >= 1 then 1 else 0
	end
	return math.clamp((aimAlpha - threshold) / (1 - threshold), 0, 1)
end

-- The lens's diameter, and the thickness of the black stroke round it that reaches past the
-- screen's corners, so everything outside the lens is black.
function Scope.ring(viewport: Vector2): (number, number)
	local diameter = Scope.DIAMETER_SHARE * math.min(viewport.X, viewport.Y)
	local stroke = math.ceil(viewport.Magnitude / 2 - diameter / 2) + 2
	return diameter, stroke
end

return Scope
