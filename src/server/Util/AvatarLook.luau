--!strict
-- The player's own face, skin and hair, from their Roblox avatar (docs/superpowers/specs/
-- 2026-11-26-wearables-design.md): everything else a character shows is what it wears. Read once
-- per user through the avatar system and kept for the session. The face is the flat image of the
-- avatar's catalog face (classic faces are Roblox's own, so the place can load them); a dynamic
-- head has none, so Look falls back to the classic Roblox face. The hair is loaded through
-- CatalogHair, so every client can clone it.

local InsertService = game:GetService("InsertService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CatalogHair = require(ReplicatedStorage.Shared.Util.CatalogHair)
local Look = require(ReplicatedStorage.Shared.Util.Look)

export type Body = Look.Avatar

local AvatarLook = {}

local cache: { [number]: Body } = {}

local function hairIds(list: string): { number }
	local ids = {}
	for token in string.gmatch(list, "%d+") do
		local id = tonumber(token)
		if id and id > 0 then
			table.insert(ids, id)
		end
	end
	return ids
end

-- The flat image of a catalog face: the decal inside the face asset. (The avatar system now bakes
-- a face into the head's own texture, which only fits the stock head's UVs.)
local function faceTexture(faceId: number): string?
	local texture: string? = nil
	local ok, problem = pcall(function()
		local asset = InsertService:LoadAsset(faceId)
		local decal = asset:FindFirstChildWhichIsA("Decal", true)
		if decal and decal.Texture ~= "" then
			texture = decal.Texture
		end
		asset:Destroy()
	end)
	if not ok then
		warn(`[AvatarLook] face {faceId} failed: {problem}`)
	end
	return texture
end

-- Server only; yields on the first call for a user. Nil when the avatar can't be read.
function AvatarLook.fetch(userId: number): Body?
	local cached = cache[userId]
	if cached then
		return cached
	end
	local ok, description = pcall(function()
		return Players:GetHumanoidDescriptionFromUserId(userId)
	end)
	if not ok or description == nil then
		return nil
	end
	local body: Body = {
		face = if description.Face ~= 0 then faceTexture(description.Face) else nil,
		skin = description.HeadColor,
		hair = hairIds(description.HairAccessory),
	}
	local ids: { number } = body.hair or {}
	CatalogHair.preload(ids)
	cache[userId] = body
	return body
end

-- Forgets a user who left.
function AvatarLook.forget(userId: number)
	cache[userId] = nil
end

return AvatarLook
