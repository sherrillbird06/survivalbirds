--!strict
-- What a player may put on the ground for others, or trade to them (pure). Owner, 2026-12-22: only
-- crafting materials. It's an allowlist: a Material some recipe is made from (Config/Crafting), so
-- a new kind of item is refused until it's allowed here. What a dead player leaves doesn't ask this.

local Items = require(script.Parent.Parent.Config.Items)
local Crafting = require(script.Parent.Parent.Config.Crafting)
local Guard = require(script.Parent.Guard)

local MAX_ID = 64

local ingredients: { [string]: boolean } = {}
for _, recipe in Crafting.RECIPES do
	for itemId in recipe.inputs do
		ingredients[itemId] = true
	end
end

local DropRules = {}

function DropRules.isDroppable(template: Items.ItemTemplate?): boolean
	return template ~= nil and template.kind == "Material" and ingredients[template.id] == true
end

-- Why this item can't be dropped, for the player to read; nil when it can.
function DropRules.refusal(item: { itemId: string, issued: boolean? }, worn: boolean): string?
	if item.issued then
		return "ISSUED KIT CAN'T BE DROPPED"
	elseif worn then
		return "UNEQUIP IT FIRST"
	elseif not DropRules.isDroppable(Items.get(item.itemId)) then
		return "YOU CAN ONLY DROP CRAFTING MATERIALS"
	end
	return nil
end

-- Why this item can't go on the table in a trade between players; nil when it can.
function DropRules.tradeRefusal(item: { itemId: string, issued: boolean? }, worn: boolean): string?
	if item.issued then
		return "ISSUED KIT CAN'T BE TRADED"
	elseif worn then
		return "TAKE IT OFF FIRST"
	elseif not DropRules.isDroppable(Items.get(item.itemId)) then
		return "YOU CAN ONLY TRADE CRAFTING MATERIALS"
	end
	return nil
end

-- A drop request from a client: the id of one item in the pack, or nil to reject it.
function DropRules.request(payload: unknown): string?
	local id = Guard.string(payload, MAX_ID)
	return if id and #id > 0 then id else nil
end

return table.freeze(DropRules)
