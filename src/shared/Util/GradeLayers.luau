--!strict
-- Several colour corrections as one (PlayerGrade): the same picture as a ColorCorrectionEffect for
-- each layer, one after another.

export type Layer = { tint: Color3?, saturation: number?, contrast: number?, brightness: number? }
export type Grade = { tint: Color3, saturation: number, contrast: number, brightness: number }

local GradeLayers = {}

function GradeLayers.combine(layers: { [string]: Layer }): Grade
	local r, g, b = 1, 1, 1
	local saturation, contrast, brightness = 1, 1, 0
	for _, layer in layers do
		local tint = layer.tint
		if tint then
			r, g, b = r * tint.R, g * tint.G, b * tint.B
		end
		saturation *= 1 + (layer.saturation or 0)
		contrast *= 1 + (layer.contrast or 0)
		brightness += layer.brightness or 0
	end
	return {
		tint = Color3.new(r, g, b),
		saturation = saturation - 1,
		contrast = contrast - 1,
		brightness = brightness,
	}
end

return table.freeze(GradeLayers)
