-- Builds SoundService.MM_Audio and sets the 3D listener. Run in Edit mode (execute_luau). Safe to run again.
local SS = game:GetService("SoundService")
local root = SS:FindFirstChild("MM_Audio")
if not root then root = Instance.new("Folder") root.Name = "MM_Audio" root.Parent = SS end
root:ClearAllChildren()
local function mk(class, name, props) local i = Instance.new(class) i.Name = name for k, v in props or {} do i[k] = v end i.Parent = root return i end
local output = mk("AudioDeviceOutput", "Output")
local limiter = mk("AudioLimiter", "Limiter", { MaxLevel = -1, Release = 0.1 })
local bus = mk("AudioFader", "Bus", { Volume = 1 })
local ambience = mk("AudioFilter", "Ambience", { FilterType = Enum.AudioFilterType.Lowpass24dB, Frequency = 420, Q = 0.7 })
mk("Folder", "Voices") mk("Folder", "Emitters") -- filled at runtime by AudioEngine, on each client only
local function wire(a, b, n) local w = Instance.new("Wire") w.Name = n w.SourceInstance = a w.TargetInstance = b w.Parent = root end
wire(bus, limiter, "BusToLimiter") wire(ambience, limiter, "AmbienceToLimiter") wire(limiter, output, "LimiterToOutput")
SS.DefaultListenerLocation = Enum.ListenerLocation.Camera -- was Default
game:GetService("ChangeHistoryService"):SetWaypoint("MM 05: audio")
