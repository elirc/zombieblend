-- 01_lighting: night preset. Saves each original once as MM_Orig_<Property>. Idempotent (re-run to retune).
local L = game:GetService("Lighting")
local log = {}
local function set(inst, prop, value)
	local key = "MM_Orig_" .. prop
	if inst:GetAttribute(key) == nil then
		local old = inst[prop]
		if typeof(old) == "EnumItem" then old = tostring(old) end
		inst:SetAttribute(key, old)
	end
	inst[prop] = value
	table.insert(log, `{inst.Name}.{prop}: {inst:GetAttribute(key)} -> {inst[prop]}`)
end
set(L, "ClockTime", 0.6)
set(L, "Ambient", Color3.fromRGB(42, 48, 52))
set(L, "OutdoorAmbient", Color3.fromRGB(88, 98, 102))
set(L, "Brightness", 1.1)
set(L, "EnvironmentDiffuseScale", 0.15)
set(L, "EnvironmentSpecularScale", 0.2)
set(L, "ExposureCompensation", 0.25)
local A = L.Atmosphere
set(A, "Density", 0.62)
set(A, "Offset", 0)
set(A, "Color", Color3.fromRGB(122, 132, 122))
set(A, "Decay", Color3.fromRGB(52, 58, 54))
set(A, "Glare", 0)
set(A, "Haze", 4)
local CC = L.ColorCorrection
set(CC, "Brightness", 0.01)
set(CC, "Contrast", 0.1)
set(CC, "Saturation", -0.38)
set(CC, "TintColor", Color3.fromRGB(232, 240, 226))
local B = L.Bloom
set(B, "Intensity", 0.5)
set(B, "Size", 24)
set(B, "Threshold", 1.4)
set(L.SunRays, "Enabled", false)
set(L.DepthOfField, "Enabled", false)
set(L.Sky, "StarCount", 300)
game:GetService("ChangeHistoryService"):SetWaypoint("MM_Map night lighting")
return table.concat(log, "\n")
