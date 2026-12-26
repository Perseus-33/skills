# Fractal Lightning, Textured Beams & Needle Sparks (Roblox Luau)

Copy-pasteable, mobile-safe Luau patterns for razor-sharp Battlegrounds lightning, slashing beams, and `VelocityParallel` needle sparks.

## 1. Midpoint-Displacement Fractal Bolt + Capillary Forks

Why simple sine/Perlin kinks look chunky: low segment counts (`5–8`) create blunt zig-zag elbows with uniform thickness. Recursive midpoint displacement across **16–24 segments** with progressive tapering (`width → 0`) and **capillary sub-forks** produces authentic, razor-sharp anime electricity.

```luau
--!strict
local function hash(n: number): number
	local x = math.sin(n * 127.1 + 311.7) * 43758.5453
	return x - math.floor(x)
end

local function signedRand(seed: number): number
	return hash(seed) * 2 - 1
end

-- Generates (2^depth + 1) points from a -> b with crisp fractal kinks.
-- depth = 4 -> 17 points (16 segments); depth = 5 -> 33 points (32 segments).
local function buildFractalPath(
	a: Vector3,
	b: Vector3,
	depth: number,
	jaggedness: number,
	seed: number
): { Vector3 }
	local dir = b - a
	local len = dir.Magnitude
	if len < 1e-4 then
		return { a, b }
	end
	local fwd = dir / len
	local ref = if math.abs(fwd.Y) > 0.92 then Vector3.xAxis else Vector3.yAxis
	local right = fwd:Cross(ref).Unit
	local up = right:Cross(fwd).Unit

	local pts: { Vector3 } = { a, b }
	local spread = len * jaggedness
	for level = 1, depth do
		local nextPts: { Vector3 } = table.create(#pts * 2 - 1)
		for i = 1, #pts - 1 do
			local p0, p1 = pts[i], pts[i + 1]
			table.insert(nextPts, p0)
			local s = seed * 37.3 + level * 113.7 + i * 19.1
			-- Envelope tapers displacement near endpoints so bolt stays pinned to anchor/target
			local t = (i - 0.5) / (#pts - 1)
			local env = math.sin(t * math.pi)
			local offset = (right * signedRand(s) + up * signedRand(s + 5.7)) * (spread * env)
			table.insert(nextPts, (p0 + p1) * 0.5 + offset)
		end
		table.insert(nextPts, pts[#pts])
		pts = nextPts
		spread *= 0.54
	end
	return pts
end
```

## 2. Sharp Layered Beam Builder (Core + Feathered Sheath + Ink Accent)

Always assign a crisp alpha-feathered `Texture` (or use `TextureSpeed` for flowing plasma). Never render thick untextured rectangles (`Width0 > 0.18` on lightning).

```luau
export type RazorBolt = {
	attachments: { Attachment },
	coreBeams: { Beam },
	haloBeams: { Beam },
}

local function createRazorBolt(
	parentPart: BasePart,
	segments: number,
	coreColor: Color3,
	haloColor: Color3,
	textureId: string,
	textureSpeed: number?
): RazorBolt
	local atts: { Attachment } = table.create(segments + 1)
	local cores: { Beam } = table.create(segments)
	local halos: { Beam } = table.create(segments)

	for i = 1, segments + 1 do
		local att = Instance.new("Attachment")
		att.Name = "BoltPt_" .. tostring(i)
		att.Parent = parentPart
		atts[i] = att
		if i == 1 then continue end

		-- Layer 1: Razor blinding core (0.04–0.08 studs, HDR Brightness = 12)
		local core = Instance.new("Beam")
		core.Attachment0, core.Attachment1 = atts[i - 1], att
		core.Color = ColorSequence.new(coreColor)
		core.Transparency = NumberSequence.new(0.0)
		core.LightEmission = 1
		core.LightInfluence = 0
		core.Brightness = 12
		core.Texture = textureId
		core.TextureMode = Enum.TextureMode.Stretch
		core.TextureSpeed = textureSpeed or 6
		core.Segments = 1
		core.FaceCamera = true
		core.ZOffset = 0.05
		core.Parent = atts[i - 1]
		cores[i - 1] = core

		-- Layer 2: Soft translucent chromatic halo (2.2x width, high transparency)
		local halo = Instance.new("Beam")
		halo.Attachment0, halo.Attachment1 = atts[i - 1], att
		halo.Color = ColorSequence.new(haloColor)
		halo.Transparency = NumberSequence.new(0.55)
		halo.LightEmission = 1
		halo.LightInfluence = 0
		halo.Brightness = 4.5
		halo.Texture = textureId
		halo.TextureMode = Enum.TextureMode.Stretch
		halo.TextureSpeed = (textureSpeed or 6) * 0.75
		halo.Segments = 1
		halo.FaceCamera = true
		halo.ZOffset = 0.0
		halo.Parent = atts[i - 1]
		halos[i - 1] = halo
	end

	return { attachments = atts, coreBeams = cores, haloBeams = halos }
end

local function updateRazorBolt(
	bolt: RazorBolt,
	pts: { Vector3 },
	baseCoreWidth: number,
	taperToNeedle: boolean,
	fadeAlpha: number
)
	local n = #bolt.coreBeams
	for i = 1, n + 1 do
		local pt = pts[math.min(i, #pts)]
		bolt.attachments[i].Position = pt
	end
	for i = 1, n do
		local t0 = (i - 1) / n
		local t1 = i / n
		-- Sharp needle taper: strong root -> razor 0.00 tip
		local s0 = if taperToNeedle then math.pow(1 - t0, 1.35) else (0.55 + 0.45 * math.sin(t0 * math.pi))
		local s1 = if taperToNeedle then math.pow(1 - t1, 1.35) else (0.55 + 0.45 * math.sin(t1 * math.pi))
		local w0 = baseCoreWidth * s0
		local w1 = if taperToNeedle and i == n then 0 else baseCoreWidth * s1

		local c = bolt.coreBeams[i]
		c.Width0, c.Width1 = w0, w1
		c.Transparency = NumberSequence.new(math.clamp(fadeAlpha, 0, 1))

		local h = bolt.haloBeams[i]
		h.Width0, h.Width1 = w0 * 2.35, w1 * 2.35
		h.Transparency = NumberSequence.new(math.clamp(0.52 + fadeAlpha * 0.48, 0, 1))
	end
end
```

## 3. Razor `VelocityParallel` Needle Sparks (Replaces `sparkles_main.dds`)

```luau
local function createNeedleSparks(
	parent: Instance,
	color: ColorSequence,
	textureId: string,
	qualityScale: number
): ParticleEmitter
	local em = Instance.new("ParticleEmitter")
	em.Texture = textureId
	em.Color = color
	em.LightEmission = 1
	em.LightInfluence = 0
	em.Brightness = 8
	em.Orientation = Enum.ParticleOrientation.VelocityParallel
	-- Stretch sparks into razor-sharp kinetic streaks along velocity
	em.Squash = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 2.2),
		NumberSequenceKeypoint.new(0.5, 1.8),
		NumberSequenceKeypoint.new(1.0, 0.4),
	})
	em.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.14),
		NumberSequenceKeypoint.new(0.25, 0.24),
		NumberSequenceKeypoint.new(1.0, 0.0),
	})
	em.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.0),
		NumberSequenceKeypoint.new(0.7, 0.15),
		NumberSequenceKeypoint.new(1.0, 1.0),
	})
	em.Speed = NumberRange.new(32, 74)
	em.Drag = 5.5
	em.Lifetime = NumberRange.new(0.14, 0.34)
	em.SpreadAngle = Vector2.new(180, 180)
	em.Acceleration = Vector3.new(0, -28, 0)
	em.Rate = 0
	em.Parent = parent
	-- Call em:Emit(math.max(6, math.round(28 * qualityScale))) on impact beat
	return em
end
```

## 4. 24–30 Hz Snap Timing & Capillary Fork Rule

- Step lightning fractal seeds at **`24 Hz`** (`local step = math.floor(age * 24)`) — never slow 6–10 Hz rubbery wiggly noodles, and never static frozen zig-zags.
- Spawn **3–6 capillary sub-forks** branching off interior indices (`i = 4, 7, 10, 13`) of every primary bolt at **`0.35–0.45×` core width** (`0.015–0.030` studs) and `depth = 3` (8 segments), tapering strictly to `0.00` sharp tips.
- For **anime ink contrast**, pair only 1–2 primary hero arcs with a razor-thin dark silhouette edge (`#090C12`, `0.025–0.045` studs, `LightEmission = 0`, offset slightly behind in `ZOffset = -0.05`) — never thick opaque black bars.
