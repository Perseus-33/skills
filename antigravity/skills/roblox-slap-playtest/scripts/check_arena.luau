--!strict
-- From the trusted project root. Read the existing place without invoking the builder.
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local catalog = require("../../../animations/vfx/MoveCatalog")
local file = "roblox-slap-playtest.rbxl"
local place = roblox.deserializePlace(fs.readFile(file)) :: any
local clips = place.ReplicatedStorage.Animations
local atlases = place.ReplicatedStorage.ImpactAtlases
local vfx = place.StarterPlayer.StarterPlayerScripts.VFX
local light = place.Lighting
local function count(label: string, actual: number, expected: number)
	assert(actual == expected, `{label} expected {expected}, got {actual}`)
end

count("clips", #clips:GetChildren(), 61)
count("impact atlases", #atlases:GetChildren(), 27)
assert(atlases:FindFirstChild("steel_slash"), "Missing steel_slash")
assert(light.ClockTime == 14 and light.TimeOfDay == "14:00:00", "Expected 14:00 daylight")
for _, item in place:GetDescendants() do
	assert(not item:IsA("BloomEffect"), "Baked BloomEffect at " .. item:GetFullName())
end
assert(vfx.PlaytestArenaUI:IsA("LocalScript") and not vfx.PlaytestArenaUI.Disabled, "Arena UI disabled")
local modules = 0
for _, item in vfx:GetDescendants() do
	if not (item:IsA("ModuleScript") or item:IsA("LocalScript")) then continue end
	local folder = if item.Parent == vfx then "" else item.Parent.Name .. "/"
	local suffix = if item:IsA("ModuleScript") then ".luau" else ".client.luau"
	local path = "animations/vfx/" .. folder .. item.Name .. suffix
	assert(fs.readFile(path) == item.Source, "Stale packed script for " .. path)
	if item:IsA("ModuleScript") then modules += 1 end
end
count("VFX modules", modules, 28)

local exports = "animations/exports/rbxm/"
local exported = 0
for _, name in fs.readDir(exports) do
	local id = name:match("^(.+)%.rbxm$")
	if not id then continue end
	local original = roblox.deserializeModel(fs.readFile(exports .. name))
	local saved = clips:FindFirstChild(id)
	assert(#original == 1 and original[1].Name == id and original[1]:IsA("KeyframeSequence"), name)
	assert(saved and roblox.serializeModel({ saved }) == roblox.serializeModel(original), "Stale or missing " .. id)
	exported += 1
end
count("RBXM inputs", exported, #clips:GetChildren())

-- Only parse the router's literal batch sets. Never execute client-side modules.
local router = vfx.VFXRouter.Source :: string
local routes: { [string]: string } = {}
for group, body in router:gmatch("local%s+(BATCH%d+_%u+)%s*:[^=]+=%s*(%b{})") do
	assert(body, "Missing router table " .. group)
	for id in body:gmatch("([%w_]+)%s*=%s*true") do
		assert(not routes[id], "Duplicate router entry " .. id)
		routes[id] = group
	end
end
for _, entry in catalog.Moves do
	local id = entry.id
	local clip = assert(clips:FindFirstChild(id), "Missing catalog clip " .. id)
	if entry.category ~= "Victory" and entry.category ~= "Finisher" then continue end
	local kind = if entry.category == "Victory" then "VICTORIES" else "FINISHERS"
	local expected = `BATCH{entry.batch}_{kind}`
	assert(routes[id] == expected, `{id} expected once in {expected}, got {routes[id]}`)
	routes[id] = nil
	if entry.category == "Finisher" then
		assert(atlases:FindFirstChild(id), "Missing atlas for " .. id)
	end
	-- Batch 11 metadata predates the complete marker lists.
	if entry.batch >= 12 then
		local markers: { [string]: boolean } = {}
		for _, child in clip:GetDescendants() do
			if child:IsA("KeyframeMarker") then markers[child.Name] = true end
		end
		for _, marker in entry.markers do
			assert(markers[marker], `{id} lacks marker {marker}`)
		end
	end
end
for id in routes do error("Router entry outside catalog " .. id) end
print(`Checked {file} read-only — {exported} clips, {#atlases:GetChildren()} impact atlases, {modules} VFX modules, 14:00 daylight, zero baked BloomEffect, {#catalog.Moves} catalog moves`)
