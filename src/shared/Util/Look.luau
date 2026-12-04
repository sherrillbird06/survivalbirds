--!strict
-- Dresses an R15 rig from an appearance (Config/Appearance) as a Roblox-style
-- avatar: body type scale, smooth plastic skin, clothing as recolored body
-- parts with printed detail and soft cloth shading (the way classic shirt and
-- pants textures look), a flat 2D face, accessory pieces welded to body parts,
-- and the faction armband and backpack patch. Shared: the server dresses
-- characters and human NPCs (so everyone sees them) and the client dresses
-- preview rigs. Pieces never collide or block raycasts, so hit detection
-- still uses the body parts. Cloth detail stops drawing past CLOTH_DISTANCE.
-- A player character also gets an `avatar` (server/Util/AvatarLook): their own Roblox face,
-- skin and hair in place of the drawn face, the palette skin and the look's hair.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AppearanceConfig = require(script.Parent.Parent.Config.Appearance)
local ClothingMaps = require(script.Parent.Parent.Config.ClothingMaps)
local CatalogHair = require(script.Parent.CatalogHair)

type Appearance = AppearanceConfig.Appearance
type Style = AppearanceConfig.Style
type Piece = AppearanceConfig.Piece
type Stroke = AppearanceConfig.Stroke
type Print = AppearanceConfig.Print
type Face = AppearanceConfig.Face
type FaceLayer = { id: string, name: string, image: string? }

-- A player's own face (a decal image), skin and catalog hair ids, from their Roblox avatar.
export type Avatar = { face: string?, skin: Color3?, hair: { number }? }

-- what a head with no catalog face shows: the classic Roblox smile
local CLASSIC_FACE = "rbxasset://textures/face.png"

type Context = {
	skin: Color3,
	hair: Color3,
	eye: Color3,
	accent1: Color3,
	accent2: Color3,
}

-- One SurfaceGui per part face, shared by everything drawn there.
type Canvas = { gui: SurfaceGui, size: Vector2, layer: number }
type Canvases = { [BasePart]: { [Enum.NormalId]: Canvas } }
type Printed = { [BasePart]: { { print: Print, style: Style } } }

local FOLDER = "AG_Look"
-- a baked garment's SurfaceAppearance on a body part (Config/ClothingMaps); each layer over the first
-- is on a shell this much bigger than the part, per layer
local CLOTH_NAME = "AG_Cloth"
local SHELL_GROW = 0.03
local GUI_PREFIX = "AG_Look"
local BODY_PARTS = {
	"Head",
	"UpperTorso",
	"LowerTorso",
	"LeftUpperArm",
	"LeftLowerArm",
	"LeftHand",
	"RightUpperArm",
	"RightLowerArm",
	"RightHand",
	"LeftUpperLeg",
	"LeftLowerLeg",
	"LeftFoot",
	"RightUpperLeg",
	"RightLowerLeg",
	"RightFoot",
}
-- Parts whose cloth gets shading (hands and feet stay flat, like an avatar's).
local SHADED: { [string]: boolean } = {
	UpperTorso = true,
	LowerTorso = true,
	LeftUpperArm = true,
	LeftLowerArm = true,
	RightUpperArm = true,
	RightLowerArm = true,
	LeftUpperLeg = true,
	LeftLowerLeg = true,
	RightUpperLeg = true,
	RightLowerLeg = true,
}
local FACE_NAMES: { [string]: Enum.NormalId } = { Front = Enum.NormalId.Front, Back = Enum.NormalId.Back }
local FEATURE = Color3.fromRGB(22, 18, 16)
local SCLERA = Color3.fromRGB(240, 238, 232)
local BLACK = Color3.new(0, 0, 0)
local WHITE = Color3.new(1, 1, 1)
local TATTOO_INK = Color3.fromRGB(36, 48, 58)
local CLOTH_PIXELS = 64 -- canvas pixels per stud
local DETAIL_PIXELS = 160 -- emblems
local FACE_PIXELS = 520 -- the face: sharp enough that the ink lines stay crisp up close
local CLOTH_DISTANCE = 80
local FACE_DISTANCE = 150
local SHADE_LAYER = 50

local Look = {}

local function resolve(ref: string, style: Style?, context: Context): Color3
	if ref == "skin" then
		return context.skin
	elseif ref == "hair" then
		return context.hair
	elseif ref == "accent1" then
		return context.accent1
	elseif ref == "accent2" then
		return context.accent2
	elseif ref == "dark" or ref == "light" then
		local base = if style and style.primary then style.primary else FEATURE
		return if ref == "dark" then base:Lerp(BLACK, 0.35) else base:Lerp(WHITE, 0.22)
	elseif ref == "tertiary" and style then
		return style.tertiary or style.secondary or style.primary or FEATURE
	elseif ref == "secondary" and style then
		return style.secondary or style.primary or FEATURE
	elseif style then
		return style.primary or FEATURE
	end
	return FEATURE
end

local function tone(color: string | Color3, style: Style?, context: Context): Color3
	if typeof(color) == "Color3" then
		return color
	end
	return resolve(color, style, context)
end

local function bodyPart(rig: Model, name: string): BasePart?
	local part = rig:FindFirstChild(name)
	return if part and part:IsA("BasePart") then part else nil
end

-- The baked maps for `garment` on `atlas` (ReplicatedStorage.Assets.Clothing), the first layer's
-- (Overlay: skin shows where there's no cloth) or an outer layer's (Transparency: the layer under
-- it shows).
local function clothMaps(garment: string, atlas: string, outer: boolean): SurfaceAppearance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local library = assets and assets:FindFirstChild("Clothing")
	local folder = library and library:FindFirstChild(garment)
	local maps = folder and folder:FindFirstChild(if outer then atlas .. "_Shell" else atlas)
	return if maps and maps:IsA("SurfaceAppearance") then maps else nil
end

local function hasClothMaps(garment: string): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local library = assets and assets:FindFirstChild("Clothing")
	return library ~= nil and library:FindFirstChild(garment) ~= nil
end

-- A shell of the body part's own shape just outside it, for a garment worn over another there.
local function clothShell(folder: Instance, part: BasePart, layer: number): BasePart
	local shell = part:Clone()
	shell:ClearAllChildren()
	shell.Name = `{part.Name}{CLOTH_NAME}{layer}`
	shell.Size = part.Size + Vector3.one * SHELL_GROW * (layer - 1)
	shell.CFrame = part.CFrame
	shell.Anchored = false
	shell.CanCollide = false
	shell.CanQuery = false
	shell.CanTouch = false
	shell.Massless = true
	shell.CastShadow = false
	-- a SurfaceAppearance's alpha only blends (rather than cutting at a half) on a part that is a
	-- little see-through itself
	shell.Transparency = 0.02
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = part
	weld.Part1 = shell
	weld.Parent = shell
	shell.Parent = folder
	return shell
end

local function sideOf(part: BasePart): string?
	if string.sub(part.Name, 1, 4) == "Left" then
		return "Left"
	elseif string.sub(part.Name, 1, 5) == "Right" then
		return "Right"
	end
	return nil
end

-- Welds a modelled piece of equipment to its body part. False if it hasn't been imported.
-- What each of a model's pieces takes from its style: the cloth the primary colour, the trim
-- the secondary, fur the tertiary. Leather, metal and the rest keep their own.
-- Matte finishes (MaterialVariants in default.project.json): flat for skin and hard pieces,
-- a soft weave for cloth. Both take the part's colour and never catch a highlight.
local MATTE = "AG_Matte"

local GEAR_TINT: { [string]: string } = {
	Cloth = "primary",
	Plastic = "primary",
	Trim = "secondary",
	Fur = "tertiary",
}

-- Modelled pieces that came out too big for the blocky hand: shrunk about the part they sit on.
local GEAR_SCALE: { [string]: number } = { Gloves = 0.8, Fingerless = 0.84 }
-- the painted face layers: drawn this much bigger than the head's front, centred this far down
-- it. The eyes and brows sit a little lower than the mouth's layers, so a fringe doesn't hide them
-- The face is a flat plane on the front of the head, and the head rounds away toward its sides:
-- anything drawn out there hangs in the air. At this size the features stay inside the flat part.
local FACE_SCALE = 1.12
local FACE_CENTRE = 0.49
-- the eyes and brows a size bigger than the mouth, as Deepwoken's faces are drawn
local EYES_SCALE = 1.2
local EYES_CENTRE = 0.53
-- catalog hair sits this much higher than the avatar system puts it, so a fringe ends at the brows
local HAIR_LIFT = 0.12
local CLOTH = "AG_Cloth"
local CLOTH_SHADE = 0.62

-- Collars, shoulder pads and straps on the upper body rose up to the mouth and buried the head
-- in the coat: anything that would reach higher than just above the shoulders is squashed down
-- from its bottom edge so the whole face stays clear, the way Deepwoken's heads sit on top.
local CHIN_ROOM = 0.08
local function keepBelowChin(part: BasePart, torso: BasePart)
	local relative = torso.CFrame:ToObjectSpace(part.CFrame)
	if math.abs(relative.UpVector.Y) < 0.9 then
		return -- tilted pieces would shear; leave them
	end
	local half = part.Size / 2
	local top, bottom = -math.huge, math.huge
	for _, x in { -1, 1 } do
		for _, y in { -1, 1 } do
			for _, z in { -1, 1 } do
				local corner = relative * Vector3.new(x * half.X, y * half.Y, z * half.Z)
				top = math.max(top, corner.Y)
				bottom = math.min(bottom, corner.Y)
			end
		end
	end
	local limit = torso.Size.Y / 2 + CHIN_ROOM
	if top <= limit or top - bottom < 1e-3 then
		return
	end
	local squash = math.max((limit - bottom) / (top - bottom), 0.55)
	part.Size = Vector3.new(part.Size.X, part.Size.Y * squash, part.Size.Z)
	local height = (top - bottom) * squash
	part.CFrame = torso.CFrame
		* (relative.Rotation + Vector3.new(relative.Position.X, bottom + height / 2, relative.Position.Z))
end

local function wearGear(folder: Instance, rig: Model, gear: AppearanceConfig.Gear, style: Style): boolean
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local library = assets and assets:FindFirstChild("Gear")
	local source = library and library:FindFirstChild(gear.asset)
	local attach = bodyPart(rig, gear.on)
	if source == nil or attach == nil then
		return false
	end
	for _, child in source:GetChildren() do
		if child:IsA("BasePart") then
			local part = child:Clone()
			local scale = GEAR_SCALE[gear.asset] or 1
			if scale ~= 1 then
				part.Size *= scale
				part.CFrame = attach.CFrame * (child.CFrame.Rotation + child.CFrame.Position * scale)
			else
				part.CFrame = attach.CFrame * child.CFrame
			end
			-- pieces modelled on the R15 rig itself (the weapons kit's packs: shoulder straps pass
			-- beside the head, above the chin line) are already fitted; squashing them sinks the straps
			if attach.Name == "UpperTorso" and not child:GetAttribute("FitsR15") then
				keepBelowChin(part, attach)
			end
			part.Anchored = false
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			part.Massless = true
			local tint = GEAR_TINT[part.Name]
			local colour = if tint == "primary"
				then style.primary
				elseif tint == "secondary" then style.secondary
				elseif tint == "tertiary" then style.tertiary
				else nil
			-- painted pieces (assets/blender/scripts/bake_headgear.py) carry their shading in a
			-- texture: the style's colour tints that instead of the plain part
			local painted = part:FindFirstChildOfClass("SurfaceAppearance")
			if painted and painted:GetAttribute("Painted") then
				if colour then
					painted.Color = colour
				end
			elseif colour then
				part.Color = colour
			end
			if tint and part.Name ~= "Fur" and not (painted and painted:GetAttribute("Painted")) then
				part.Material = Enum.Material.SmoothPlastic
				part.MaterialVariant = if part.Name == "Plastic" then MATTE else CLOTH
				if part.Name ~= "Plastic" then
					-- the cloth surface lifts colours a long way: without this, tans and khakis read white
					part.Color = Color3.new(
						part.Color.R * CLOTH_SHADE,
						part.Color.G * CLOTH_SHADE,
						part.Color.B * CLOTH_SHADE
					)
				end
			end
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = attach
			weld.Part1 = part
			weld.Parent = part
			part.Parent = folder
		end
	end
	return true
end

-- A piece of gear on its own, out of the rig (a dead player's pack on the ground): the style's
-- modelled gear placed as if worn on an upper torso standing at `at`, anchored, without the parts
-- named in `leaveOff` (a strap). Nil for a style without modelled gear.
function Look.gearProp(slot: string, styleId: string, at: CFrame, leaveOff: { string }?): Model?
	local style = AppearanceConfig.style(slot, styleId)
	if style == nil or style.gear == nil then
		return nil
	end
	local model = Instance.new("Model")
	model.Name = styleId
	local torso = Instance.new("Part")
	torso.Name = "UpperTorso"
	torso.Size = Vector3.new(2, 1.6, 1)
	torso.CFrame = at
	torso.Parent = model
	local made = false
	for _, gear in style.gear do
		made = wearGear(model, model, gear, style) or made
	end
	torso:Destroy()
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("WeldConstraint") then
			descendant:Destroy()
		elseif descendant:IsA("BasePart") then
			if leaveOff and table.find(leaveOff, descendant.Name) then
				descendant:Destroy()
			else
				descendant.Anchored = true
			end
		end
	end
	if not made then
		model:Destroy()
		return nil
	end
	return model
end

local function makePiece(folder: Instance, rig: Model, piece: Piece, color: Color3): BasePart?
	local attach = bodyPart(rig, piece.on)
	if attach == nil then
		return nil
	end
	local size = attach.Size
	local part: BasePart
	if piece.shape == "Wedge" then
		part = Instance.new("WedgePart")
	else
		local block = Instance.new("Part")
		if piece.shape == "Ball" then
			block.Shape = Enum.PartType.Ball
		elseif piece.shape == "Cylinder" then
			block.Shape = Enum.PartType.Cylinder
		end
		part = block
	end
	part.Name = `{piece.on}Piece`
	part.Size = size * piece.size
	local offset = if piece.offset then size * piece.offset else Vector3.zero
	local rot = piece.rot or Vector3.zero
	part.CFrame = attach.CFrame
		* CFrame.new(offset)
		* CFrame.Angles(math.rad(rot.X), math.rad(rot.Y), math.rad(rot.Z))
	part.Color = color
	part.Material = piece.material or Enum.Material.SmoothPlastic
	if part.Material == Enum.Material.SmoothPlastic then
		part.MaterialVariant = MATTE
	end
	part.Transparency = piece.transparency or 0
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = attach
	weld.Part1 = part
	weld.Parent = part
	part.Parent = folder
	return part
end

local function faceSize(part: BasePart, face: Enum.NormalId): Vector2
	local size = part.Size
	if face == Enum.NormalId.Left or face == Enum.NormalId.Right then
		return Vector2.new(size.Z, size.Y)
	elseif face == Enum.NormalId.Top or face == Enum.NormalId.Bottom then
		return Vector2.new(size.X, size.Z)
	end
	return Vector2.new(size.X, size.Y)
end

-- The canvas on `face` of `part`, sized to the face so shapes keep their proportions.
local function canvas(
	canvases: Canvases,
	part: BasePart,
	face: Enum.NormalId,
	pixels: number,
	distance: number
): Canvas
	local byFace = canvases[part]
	if byFace == nil then
		byFace = {}
		canvases[part] = byFace
	end
	local existing = byFace[face]
	if existing then
		return existing
	end
	local area = faceSize(part, face) * pixels
	local gui = Instance.new("SurfaceGui")
	gui.Name = `{GUI_PREFIX}{face.Name}`
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(math.max(math.ceil(area.X), 8), math.max(math.ceil(area.Y), 8))
	gui.LightInfluence = 1
	gui.MaxDistance = distance
	gui.ClipsDescendants = true
	gui.Parent = part
	local made: Canvas = { gui = gui, size = gui.CanvasSize, layer = 2 }
	byFace[face] = made
	return made
end

local function nextLayer(c: Canvas): number
	c.layer = math.min(c.layer + 1, SHADE_LAYER - 1)
	return c.layer
end

-- A box around (x, y), w by h, in fractions of the parent; round 0.5 is a pill / oval.
local function box(
	parent: Instance,
	x: number,
	y: number,
	w: number,
	h: number,
	color: Color3,
	zIndex: number,
	round: number?
): Frame
	local frame = Instance.new("Frame")
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(x, y)
	frame.Size = UDim2.fromScale(w, h)
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	frame.ZIndex = zIndex
	if round and round > 0 then
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(round, 0)
		corner.Parent = frame
	end
	frame.Parent = parent
	return frame
end

-- A straight line on a parent `aspect` times wider than tall; its width is a
-- fraction of the parent's height.
local function line(
	parent: Instance,
	aspect: number,
	s: Stroke,
	color: Color3,
	zIndex: number,
	round: number?,
	transparency: number?
): Frame
	local dx, dy = (s.x1 - s.x0) * aspect, s.y1 - s.y0
	local length = math.max(math.sqrt(dx * dx + dy * dy), s.width)
	local frame =
		box(parent, (s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2, length / aspect, s.width, color, zIndex, round)
	frame.Rotation = math.deg(math.atan2(dy, dx))
	frame.BackgroundTransparency = transparency or 0
	return frame
end

-- A centered square taking `fraction` of the canvas's shorter side (emblems).
local function square(c: Canvas, fraction: number, color: Color3?, y: number?): Frame
	local aspect = c.size.X / c.size.Y
	local w, h = fraction, fraction
	if aspect > 1 then
		w = fraction / aspect
	else
		h = fraction * aspect
	end
	local frame = box(c.gui, 0.5, y or 0.5, w, h, color or BLACK, nextLayer(c))
	frame.BackgroundTransparency = if color then 0 else 1
	return frame
end

-- Soft hand-drawn cloth shading: darker toward the bottom and the edges.
local function shade(c: Canvas)
	local fall = box(c.gui, 0.5, 0.5, 1, 1, BLACK, SHADE_LAYER)
	local fallGradient = Instance.new("UIGradient")
	fallGradient.Rotation = 90
	fallGradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.55, 0.9),
		NumberSequenceKeypoint.new(1, 0.66),
	})
	fallGradient.Parent = fall
	local edges = box(c.gui, 0.5, 0.5, 1, 1, BLACK, SHADE_LAYER + 1)
	local edgeGradient = Instance.new("UIGradient")
	edgeGradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.78),
		NumberSequenceKeypoint.new(0.2, 1),
		NumberSequenceKeypoint.new(0.8, 1),
		NumberSequenceKeypoint.new(1, 0.78),
	})
	edgeGradient.Parent = edges
end

local function drawPrint(canvases: Canvases, part: BasePart, print: Print, style: Style, context: Context)
	local side = sideOf(part)
	for _, faceName in print.faces do
		local normal: Enum.NormalId? = FACE_NAMES[faceName]
		if faceName == "Outer" then
			normal = if side == "Left"
				then Enum.NormalId.Left
				elseif side == "Right" then Enum.NormalId.Right
				else nil
		end
		if normal then
			local c = canvas(canvases, part, normal, CLOTH_PIXELS, CLOTH_DISTANCE)
			local aspect = c.size.X / c.size.Y
			local mirrored = print.mirror == true
				and ((side == "Right" and faceName ~= "Back") or (side == "Left" and faceName == "Back"))
			local function flip(x: number): number
				return if mirrored then 1 - x else x
			end
			local patches: { AppearanceConfig.Patch } = print.patches or {}
			for _, patch in patches do
				box(
					c.gui,
					flip(patch.x),
					patch.y,
					patch.w,
					patch.h,
					tone(patch.color, style, context),
					nextLayer(c),
					patch.round
				)
			end
			local seams: { AppearanceConfig.Seam } = print.seams or {}
			for _, s in seams do
				line(c.gui, aspect, {
					x0 = flip(s.x0),
					y0 = s.y0,
					x1 = flip(s.x1),
					y1 = s.y1,
					width = s.width,
				}, tone(s.color, style, context), nextLayer(c))
			end
		end
	end
end

local function drawMouth(c: Canvas, face: Face, color: Color3)
	local gui = c.gui
	local aspect = c.size.X / c.size.Y
	local width = face.mouthWidth
	local thick = math.max(2, math.floor(c.size.Y * 0.024 + 0.5))
	if face.mouth == "Smile" or face.mouth == "Frown" then
		-- half of an oval outline, clipped
		local smile = face.mouth == "Smile"
		local widthPx = width * c.size.X
		local depthPx = widthPx * (if smile then 0.32 else 0.22)
		local clip = Instance.new("Frame")
		clip.BackgroundTransparency = 1
		clip.ClipsDescendants = true
		clip.AnchorPoint = Vector2.new(0.5, if smile then 0 else 1)
		clip.Position = UDim2.fromScale(0.5, if smile then face.mouthY else face.mouthY + 0.03)
		clip.Size = UDim2.fromOffset(widthPx + thick * 2, depthPx + thick)
		clip.ZIndex = 3
		clip.Parent = gui
		local ring = Instance.new("Frame")
		ring.BackgroundTransparency = 1
		ring.Size = UDim2.fromOffset(widthPx, depthPx * 2)
		ring.Position = UDim2.fromOffset(thick, if smile then -depthPx else thick)
		ring.ZIndex = 3
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = ring
		local outline = Instance.new("UIStroke")
		outline.Thickness = thick
		outline.Color = color
		outline.Parent = ring
		ring.Parent = clip
	elseif face.mouth == "Grin" then
		local teeth = box(gui, 0.5, face.mouthY + 0.03, width, 0.08, SCLERA, 3, 0.35)
		local outline = Instance.new("UIStroke")
		outline.Thickness = thick * 0.8
		outline.Color = color
		outline.Parent = teeth
		line(gui, aspect, {
			x0 = 0.5 - width * 0.45,
			y0 = face.mouthY + 0.03,
			x1 = 0.5 + width * 0.45,
			y1 = face.mouthY + 0.03,
			width = 0.008,
		}, color:Lerp(SCLERA, 0.5), 4)
	elseif face.mouth == "Smirk" then
		local y = face.mouthY
		line(gui, aspect, {
			x0 = 0.5 - width / 2,
			y0 = y + 0.006,
			x1 = 0.5 + width * 0.32,
			y1 = y - 0.004,
			width = 0.024,
		}, color, 3, 0.5)
		line(gui, aspect, {
			x0 = 0.5 + width * 0.3,
			y0 = y - 0.004,
			x1 = 0.5 + width / 2 + 0.02,
			y1 = y - 0.03,
			width = 0.024,
		}, color, 3, 0.5)
	else
		line(gui, aspect, {
			x0 = 0.5 - width / 2,
			y0 = face.mouthY,
			x1 = 0.5 + width / 2,
			y1 = face.mouthY,
			width = 0.024,
		}, color, 3, 0.5)
	end
end

-- A flat Roblox-style face: whites, colored irises, lids and lashes, brows and
-- a simple mouth, drawn on the head's front.
local function drawFace(
	c: Canvas,
	appearance: Appearance,
	context: Context,
	eyeBand: boolean,
	covered: boolean
)
	local face = AppearanceConfig.find(AppearanceConfig.FACES, appearance.face) or AppearanceConfig.FACES[1]
	local gui = c.gui
	-- the ink stays crisp and dark in shade instead of fading into the skin
	gui.LightInfluence = 0.55
	local aspect = c.size.X / c.size.Y
	if eyeBand then
		box(gui, 0.5, face.eyeY, 0.82, 0.22, context.skin, 1)
	end
	-- the painted parts, tinted where the painting is grey: the irises to the eye colour,
	-- the brows to the hair
	local parts = AppearanceConfig.FACE_PARTS
	local eyes = AppearanceConfig.find(parts.eyes, appearance.eyes) or parts.eyes[1]
	if eyes then
		local brows = AppearanceConfig.find(parts.brows, appearance.brows) or parts.brows[1]
		local nose = AppearanceConfig.find(parts.noses, appearance.nose)
		local mouth = AppearanceConfig.find(parts.mouths, appearance.mouth) or parts.mouths[1]
		-- the painting is drawn for a flat square; on the blocky head the features read small
		-- and low under a bare forehead, so they're drawn a size up with the eyes lifted to
		-- just above the middle, as Deepwoken's faces sit
		local function layer(image: string, tint: Color3, zIndex: number, upper: boolean?)
			local label = Instance.new("ImageLabel")
			label.BackgroundTransparency = 1
			label.AnchorPoint = Vector2.new(0.5, 0.5)
			label.Position = UDim2.fromScale(0.5, if upper then EYES_CENTRE else FACE_CENTRE)
			local scale = if upper then EYES_SCALE else FACE_SCALE
			label.Size = UDim2.fromScale(scale, scale)
			label.Image = image
			label.ImageColor3 = tint
			label.ZIndex = zIndex
			label.Parent = gui
		end
		layer(eyes.whites, WHITE, 3, true)
		layer(eyes.iris, context.eye, 4, true)
		layer(eyes.lines, WHITE, 5, true)
		if brows and brows.image then
			-- brows stay dark whatever the hair: light hair only lightens them a little
			layer(brows.image, context.hair:Lerp(Color3.fromRGB(28, 22, 20), 0.65), 6, true)
		end
		if nose and nose.image then
			layer(nose.image, WHITE, 5)
		end
		-- wear and scars under the features, facial hair and piercings over them
		local function part(list: { FaceLayer }, key: string): FaceLayer?
			local found = AppearanceConfig.find(list, appearance[key])
			return if found and found.image then found else nil
		end
		local marks = part(parts.marks, "marks")
		if marks then
			layer(marks.image :: string, WHITE, 1, true)
		end
		local brow = part(parts.pierceBrow, "pierceBrow")
		if brow then
			layer(brow.image :: string, WHITE, 8, true)
		end
		if not covered then
			if mouth and mouth.image then
				layer(mouth.image, WHITE, 5)
			end
			local beard = part(parts.facialHair, "facialHair")
			if beard then
				layer(beard.image :: string, context.hair, 7)
			end
			for _, key in { "pierceNose", "pierceLip" } do
				local piercing = part((parts :: any)[key], key)
				if piercing then
					layer(piercing.image :: string, WHITE, 8)
				end
			end
		end
		return
	end
	for _, side in { -1, 1 } do
		local x = 0.5 + side * face.eyeSpacing / 2
		local w, h = face.eyeSize.X, face.eyeSize.Y
		local irisY = face.eyeY + h * 0.02
		local iris = math.min(h * 0.95, w * 0.62 * aspect) -- in face heights
		box(gui, x, face.eyeY, w, h, SCLERA, 3, 0.5)
		box(gui, x, irisY, iris / aspect, iris, context.eye, 4, 0.5)
		box(gui, x, irisY, iris * 0.5 / aspect, iris * 0.5, FEATURE, 5, 0.5)
		box(
			gui,
			x + iris * 0.22 / aspect,
			irisY - iris * 0.18,
			iris * 0.3 / aspect,
			iris * 0.3,
			WHITE,
			6,
			0.5
		)
		local top = face.eyeY - h / 2
		local lidLine = top + h * face.lid
		if face.lid > 0 then
			box(gui, x, (top - 0.01 + lidLine) / 2, w * 1.15, lidLine - top + 0.01, context.skin, 7)
		end
		-- upper lash line, flicked up at the outer corner
		line(gui, aspect, {
			x0 = x - side * w * 0.5,
			y0 = lidLine,
			x1 = x + side * w * 0.58,
			y1 = lidLine - 0.014,
			width = 0.024,
		}, FEATURE, 8, 0.5)
		local inner = 0.5 + side * (face.eyeSpacing / 2 - 0.08)
		local outer = 0.5 + side * (face.eyeSpacing / 2 + 0.08)
		local tilt = math.rad(face.browAngle) * 0.16
		line(gui, aspect, {
			x0 = inner,
			y0 = face.browY + tilt,
			x1 = outer,
			y1 = face.browY - tilt,
			width = face.browThickness,
		}, context.hair, 8, 0.5)
	end
	if not covered then
		drawMouth(c, face, context.skin:Lerp(FEATURE, 0.7))
	end
end

local function drawTattoo(canvases: Canvases, rig: Model, appearance: Appearance, context: Context)
	local tattoo = AppearanceConfig.find(AppearanceConfig.TATTOOS, appearance.tattoo)
	if tattoo == nil or #tattoo.strokes == 0 then
		return
	end
	for _, pair in
		{
			{ name = "LeftLowerArm", face = Enum.NormalId.Left },
			{ name = "RightLowerArm", face = Enum.NormalId.Right },
		}
	do
		local arm = bodyPart(rig, pair.name)
		if arm and arm.Color == context.skin then -- sleeves hide it
			local c = canvas(canvases, arm, pair.face, CLOTH_PIXELS, CLOTH_DISTANCE)
			local aspect = c.size.X / c.size.Y
			for _, s in tattoo.strokes do
				line(c.gui, aspect, s, TATTOO_INK, nextLayer(c), nil, 0.15)
			end
		end
	end
end

local function drawEmblem(
	canvases: Canvases,
	part: BasePart,
	face: Enum.NormalId,
	appearance: Appearance,
	context: Context,
	patch: boolean
)
	local emblem = AppearanceConfig.find(AppearanceConfig.EMBLEMS, appearance.emblem)
		or AppearanceConfig.EMBLEMS[1]
	local c = canvas(canvases, part, face, DETAIL_PIXELS, CLOTH_DISTANCE)
	local holder = if patch then square(c, 0.5, context.accent1, 0.45) else square(c, 1, nil)
	local zIndex = nextLayer(c)
	for _, s in emblem.strokes do
		line(holder, 1, s, context.accent2, zIndex)
	end
end

-- Seats a catalog hair accessory on the head's matching attachment, `lift` studs lower on its
-- mount (higher on the head). Returns its handle, or nil (and destroys it) if it can't be seated.
local function seatHair(rig: Model, accessory: Accessory, lift: number): MeshPart?
	local handle = accessory:FindFirstChild("Handle")
	local mount = handle and handle:FindFirstChildOfClass("Attachment")
	local head = bodyPart(rig, "Head")
	local target = head and mount and head:FindFirstChild(mount.Name)
	if
		handle == nil
		or not handle:IsA("BasePart")
		or mount == nil
		or head == nil
		or target == nil
		or not target:IsA("Attachment")
	then
		accessory:Destroy()
		return nil
	end
	-- the avatar system re-seats hair by its attachment, so the lift goes on the attachment
	mount.CFrame *= CFrame.new(0, -lift, 0)
	handle.CFrame = target.WorldCFrame * mount.CFrame:Inverse()
	handle.CanCollide = false
	handle.CanQuery = false
	handle.CanTouch = false
	handle.Massless = true
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = head
	weld.Part1 = handle
	weld.Parent = handle
	accessory.Parent = rig
	return if handle:IsA("MeshPart") then handle else nil
end

-- Wears a look's catalog hair, lifted so a fringe ends at the drawn brows. Tints it flat when the
-- chosen colour isn't the one its texture was painted in.
local function wearCatalogHair(rig: Model, style: Style, colorIndex: number, color: Color3): boolean
	local accessory = style.catalog and CatalogHair.clone(style.catalog)
	if accessory == nil then
		return false
	end
	local handle = seatHair(rig, accessory, HAIR_LIFT)
	if accessory.Parent ~= rig then
		return false
	end
	if style.native ~= colorIndex and handle and handle:FindFirstChildOfClass("SurfaceAppearance") == nil then
		handle.TextureID = ""
		handle.Color = color
		handle.Material = Enum.Material.SmoothPlastic
	end
	return true
end

local function setScale(humanoid: Humanoid, name: string, value: number): boolean
	local scale = humanoid:FindFirstChild(name)
	if scale and scale:IsA("NumberValue") and math.abs(scale.Value - value) > 1e-3 then
		scale.Value = value
		return true
	end
	return false
end

-- Applies `raw` (sanitized first) to an R15 rig. Yields briefly when the body
-- type changes, so pieces are sized against the rescaled body. With an `avatar`, the face, skin
-- and hair are the player's own.
function Look.apply(rig: Model, raw: unknown, avatar: Avatar?)
	local appearance = AppearanceConfig.sanitize(raw)
	local humanoid = rig:FindFirstChildOfClass("Humanoid")
	local body = AppearanceConfig.find(AppearanceConfig.BODY_TYPES, appearance.body)
		or AppearanceConfig.BODY_TYPES[1]
	if humanoid then
		local changed = setScale(humanoid, "BodyWidthScale", body.width)
		changed = setScale(humanoid, "BodyDepthScale", body.depth) or changed
		changed = setScale(humanoid, "BodyHeightScale", body.height) or changed
		if changed then
			RunService.Heartbeat:Wait()
			RunService.Heartbeat:Wait()
		end
	end

	local old = rig:FindFirstChild(FOLDER)
	if old then
		old:Destroy()
	end
	for _, name in BODY_PARTS do
		local part = bodyPart(rig, name)
		if part then
			for _, child in part:GetChildren() do
				local drawn = child:IsA("SurfaceGui") and string.sub(child.Name, 1, #GUI_PREFIX) == GUI_PREFIX
				local cloth = child:IsA("SurfaceAppearance") and child.Name == CLOTH_NAME
				if drawn or cloth then
					child:Destroy()
				end
			end
		end
	end
	local folder = Instance.new("Folder")
	folder.Name = FOLDER
	for _, child in rig:GetChildren() do
		if
			child:IsA("BodyColors")
			or child:IsA("Clothing")
			or child:IsA("ShirtGraphic")
			or child:IsA("Accessory")
		then
			child:Destroy() -- the look owns every color; avatar clothing and accessories would fight it
		end
	end

	local context: Context = {
		skin = if avatar and avatar.skin
			then avatar.skin
			else AppearanceConfig.SKIN_TONES[appearance.skin :: number] or AppearanceConfig.SKIN_TONES[1],
		hair = AppearanceConfig.HAIR_COLORS[appearance.hairColor :: number]
			or AppearanceConfig.HAIR_COLORS[1],
		eye = AppearanceConfig.EYE_COLORS[appearance.eyeColor :: number] or AppearanceConfig.EYE_COLORS[1],
		accent1 = AppearanceConfig.ACCENTS[appearance.accent1 :: number] or AppearanceConfig.ACCENTS[1],
		accent2 = AppearanceConfig.ACCENTS[appearance.accent2 :: number] or AppearanceConfig.ACCENTS[2],
	}
	for _, name in BODY_PARTS do
		local part = bodyPart(rig, name)
		if part then
			part.Color = context.skin
			part.Material = Enum.Material.SmoothPlastic
			part.MaterialVariant = MATTE -- flat and matte, like a painted figure
			if part:IsA("MeshPart") then
				part.TextureID = "" -- no avatar textures under the look
			end
		end
	end

	local canvases: Canvases = {}
	local clothed: { [BasePart]: boolean } = {}
	local printed: Printed = {}
	local hidesHair, hidesFace, eyeBand = false, false, false
	local headColor: Color3? = nil
	local packPiece: BasePart? = nil
	local shirt: Style? = nil
	local trousers: Style? = nil
	local baked: { string } = {} -- the baked garments worn, in the order they go on
	local bakedStyle: { [Style]: boolean } = {}
	for _, slot in AppearanceConfig.SLOT_ORDER do
		local style = AppearanceConfig.style(slot, appearance[slot])
		if slot == "boots" and trousers and not (style and style.gear) then
			style = nil -- painted boots are part of the trousers' painting; modelled ones go over them
		end
		if style then
			if style.shirt then
				shirt = style
			end
			if style.trousers then
				trousers = style
			end
			local garment = ClothingMaps.garmentFor(style.id)
			if garment and hasClothMaps(garment) then
				table.insert(baked, garment)
				bakedStyle[style] = true
			end
			local painted = style.shirt ~= nil or style.trousers ~= nil
			local paints: { AppearanceConfig.Paint } = if painted then {} else style.paint or {}
			for _, paint in paints do
				local color = resolve(paint.color, style, context)
				for _, name in paint.parts do
					local part = bodyPart(rig, name)
					if part then
						part.Color = color
						clothed[part] = color ~= context.skin
						printed[part] = nil -- new cloth covers the old prints
					end
				end
			end
			local prints: { Print } = if painted then {} else style.prints or {}
			for _, print in prints do
				for _, name in print.parts do
					local part = bodyPart(rig, name)
					if part then
						local list = printed[part] or {}
						table.insert(list, { print = print, style = style })
						printed[part] = list
					end
				end
			end
			local modelled = false
			local gear: { AppearanceConfig.Gear } = style.gear or {}
			for _, item in gear do
				modelled = wearGear(folder, rig, item, style) or modelled
			end
			local pieces: { Piece } = if modelled then {} else style.pieces or {}
			for index, piece in pieces do
				local made = makePiece(folder, rig, piece, resolve(piece.color, style, context))
				if slot == "backpack" and index == 1 then
					packPiece = made
				end
			end
			hidesHair = hidesHair or style.hidesHair == true
			hidesFace = hidesFace or style.hidesFace == true
			eyeBand = eyeBand or style.eyeBand == true
			if style.headColor then
				headColor = resolve(style.headColor, style, context)
			end
		end
	end

	-- the classic templates, for the clothes not baked yet
	if shirt and not bakedStyle[shirt] then
		local clothing = Instance.new("Shirt")
		clothing.ShirtTemplate = shirt.shirt :: string
		clothing.Parent = rig
	end
	if trousers and not bakedStyle[trousers] then
		local clothing = Instance.new("Pants")
		clothing.PantsTemplate = trousers.trousers :: string
		clothing.Parent = rig
	end
	-- the baked clothes: the innermost on the part itself, each one over it on a shell
	for name, garments in ClothingMaps.layers(baked) do
		local part = bodyPart(rig, name)
		local atlas = ClothingMaps.atlasOf(name)
		if part and atlas then
			for layer, garment in garments do
				local maps = clothMaps(garment, atlas, layer > 1)
				if maps then
					local look = maps:Clone()
					look.Name = CLOTH_NAME
					look.Parent = if layer == 1 then part else clothShell(folder, part, layer)
				end
			end
		end
	end
	-- what the first-person arms wear, since the body underneath is bare skin
	rig:SetAttribute("SleeveColor", if shirt and not shirt.shortSleeves then shirt.primary else nil)

	for part, entries in printed do
		for _, entry in entries do
			drawPrint(canvases, part, entry.print, entry.style, context)
		end
	end
	for part, isCloth in clothed do
		if isCloth and SHADED[part.Name] then
			shade(canvas(canvases, part, Enum.NormalId.Front, CLOTH_PIXELS, CLOTH_DISTANCE))
			shade(canvas(canvases, part, Enum.NormalId.Back, CLOTH_PIXELS, CLOTH_DISTANCE))
			local side = sideOf(part)
			if side then
				local outer = if side == "Left" then Enum.NormalId.Left else Enum.NormalId.Right
				shade(canvas(canvases, part, outer, CLOTH_PIXELS, CLOTH_DISTANCE))
			end
		end
	end

	if not hidesHair and avatar then
		-- the avatar's own hair, where the avatar system puts it, in its own colours
		local ids: { number } = avatar.hair or {}
		for _, id in ids do
			local accessory = CatalogHair.clone(id)
			if accessory then
				seatHair(rig, accessory, 0)
			end
		end
	elseif not hidesHair then
		local hair = AppearanceConfig.find(AppearanceConfig.HAIR, appearance.hair)
		local worn = hair ~= nil
			and hair.catalog ~= nil
			and wearCatalogHair(rig, hair, appearance.hairColor :: number, context.hair)
		local pieces: { Piece } = if hair and hair.pieces and not worn then hair.pieces else {}
		for _, piece in pieces do
			makePiece(folder, rig, piece, context.hair)
		end
	end
	local head = bodyPart(rig, "Head")
	if head then
		if headColor then
			head.Color = headColor
		end
		for _, child in head:GetChildren() do
			if child:IsA("Decal") then
				child:Destroy() -- the drawn face replaces any decal face
			end
		end
		-- the stock head carries Roblox's default face in its texture: it showed through faintly
		if head:IsA("MeshPart") and head.TextureID ~= "" then
			head.TextureID = ""
		end
		if avatar then
			-- the player's own Roblox face, unless a face cover hides it: drawn flat on the front like
			-- the drawn faces, since a decal follows the stock head mesh's UVs and lands askew
			if not hidesFace then
				local c = canvas(canvases, head, Enum.NormalId.Front, FACE_PIXELS, FACE_DISTANCE)
				local image = Instance.new("ImageLabel")
				image.Name = "AvatarFace"
				image.BackgroundTransparency = 1
				image.Size = UDim2.fromScale(1, 1)
				image.Image = avatar.face or CLASSIC_FACE
				image.ZIndex = nextLayer(c)
				image.Parent = c.gui
			end
		else
			drawFace(
				canvas(canvases, head, Enum.NormalId.Front, FACE_PIXELS, FACE_DISTANCE),
				appearance,
				context,
				eyeBand,
				hidesFace
			)
		end
	end
	if shirt == nil or shirt.shortSleeves then
		drawTattoo(canvases, rig, appearance, context)
	end

	-- the patch on the backpack (the plastic armband on the left arm is gone: owner, 2026-12-03)
	if packPiece then
		drawEmblem(canvases, packPiece, Enum.NormalId.Back, appearance, context, true)
	end

	folder.Parent = rig
end

return Look
