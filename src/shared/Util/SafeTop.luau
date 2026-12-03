--!strict
-- Keeping scaled-down menus clear of Roblox's top bar (its buttons sit over the top-left corner).
-- A menu drawn for a big screen and fitted with a UIScale puts its content `contentTop` units from
-- the top; on a small screen (a phone) that lands under the buttons. `shift` is how many units to
-- move it down so its top sits GAP pixels under the bar, or 0 when it's already clear.

local SafeTop = {}

SafeTop.GAP = 6 -- pixels between the top bar and the content

function SafeTop.shift(contentTop: number, scale: number, inset: number): number
	if inset <= 0 or scale <= 0 then
		return 0
	end
	return math.max(0, (inset + SafeTop.GAP) / scale - contentTop)
end

return SafeTop
