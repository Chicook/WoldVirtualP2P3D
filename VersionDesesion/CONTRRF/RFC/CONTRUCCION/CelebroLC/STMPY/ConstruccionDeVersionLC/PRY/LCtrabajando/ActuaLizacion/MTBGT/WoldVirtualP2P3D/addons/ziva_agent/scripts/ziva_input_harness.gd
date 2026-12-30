extends Node

# Injected-input harness for the run_scene tool, registered as the
# "ZivaPlaytestIO" autoload before the embed plays. It runs INSIDE the live
# game, so get_tree().get_root() is the real game viewport (autoload/root
# CanvasLayers included) and Input.parse_input_event is the same channel a
# player's hardware feeds.
#
# Every parameter arrives through the sidecar JSON the tool writes - nothing is
# substituted into this file - so the tool and the QA session drive one tested
# implementation, and this file ships as a normal addon asset.
#
# It runs in one of two modes, chosen by which sidecar the tool left behind:
#
# - batch (run_scene): replay the timed `inputs`, record what each press/release
#   edge actually cost in frames and ms, and capture the root texture onto
#   results_path.
# - session (QA session): dial plugin-server's socket and serve
#   act/observe/watch/drive/stop ops turn by turn, holding the tree paused
#   between them so the world cannot move while the caller is deciding. Probe
#   expressions come entirely from the caller; nothing here knows anything about
#   the game being played.

const PARAMS_PATH := "res://.godot/ziva_playtest_inputs.json"
const SESSION_PATH := "res://.godot/ziva_qa_session.json"

# A press released in the same frame it was issued is invisible to
# Input.is_action_pressed / is_physical_key_pressed pollers, which sample once
# per frame: a 0ms hold delivers zero observed frames. Every press is therefore
# held at least this many PHYSICS frames and the clamp is reported. Physics
# frames, not render frames: game logic polls input on the fixed physics tick,
# while render frames run as fast as the machine draws - measured 165fps against
# a 60Hz tick, where a 2-render-frame tap spans 0-1 ticks and simply vanishes
# from the game's point of view while the delivery record says it landed.
const MIN_HOLD_FRAMES := 2

# Full process+draw cycles between the last input and the read, so autoload
# CanvasLayer HUDs, the post-input scene state, and layout are in the frame.
const SETTLE_FRAMES := 5

# Anthropic rejects images whose longest edge pushes the request past its
# 5MB-per-image limit; mirrors clamp_image_longest_edge in gdext/src/common.h so
# an oversized viewport does not bill a 4K PNG per observation.
const MAX_FRAME_EDGE := 1568

# Process frames a capture waits for a drawn frame before giving up. At 60fps
# this is ~1s: long enough for any window that is drawing at all, short enough
# that a window that is not costs one op instead of the session's 120s deadline.
const CAPTURE_DRAW_TIMEOUT_FRAMES := 60

# How often a batch run rewrites its started marker; the editor's stall check
# allows several of these.
const HEARTBEAT_MS := 500

# Nodes the purity digest walks before it stops. A bound, not a target: the digest
# runs twice per probe, and a scene big enough to exceed this is one where a
# partial digest still catches anything a probe does to the nodes it reached.
const DIGEST_NODE_LIMIT := 4000
# How far the aim ray reaches, and how many Controls the UI census will count
# before it stops. Both bound the per-act cost of measuring the world.
const AIM_RAY_LENGTH := 50.0
const UI_CENSUS_LIMIT := 400

# Hard stop on an `until` wait, in wall-clock time rather than frames. The session
# gives an op 120s (OP_TIMEOUT_MS in qa-session/service.ts); an op that outruns
# that leaves this harness serving a request nobody is waiting for, which stalls
# every op behind it. This is that ceiling with room for the reply to land.
const UNTIL_WALL_CLOCK_BUDGET_MS := 90_000

# Render-FPS ceiling while the tree is frozen between ops. A paused game still
# draws, and with vsync off it draws as fast as the machine allows - measured
# ~165fps, 31k frames rendered during one 191s stall, all of them identical.
# Ten per second keeps the socket served and the window alive at ~6% of the
# cost; _thaw() restores the game's own cap before any act runs.
const PAUSED_RENDER_FPS_CAP := 10

# A probe can evaluate to the whole world: one real run returned a 248,127-char
# value, and everything a probe returns crosses the socket into model context.
# The prefix keeps enough to be useful; the marker carries the full length and a
# hash of the full text, so a change past the cap still reads as a change.
const PROBE_VALUE_MAX_CHARS := 4096
# Entries in a Dictionary or Array before the log records its shape instead of
# its contents. Well under anything var_to_str struggles with, and far past any
# value worth reading in a ledger row.
const CONTAINER_LOG_LIMIT := 512
# How deep a container is walked before the log says so instead of recursing.
const CONTAINER_LOG_DEPTH := 6

# Physics frames a servo pulse tolerates the probed value not moving at all
# before it stops blaming timing and names the real cause: this input does not
# drive that probe. Two seconds at a 20Hz tick - a mechanic that ramps from
# zero still shows SOME movement well inside that.
const SERVO_STALL_FRAMES := 40

# Watched-signal events buffered between op replies. A signal wired to a
# per-frame emitter would otherwise grow without bound; past the cap the count
# of dropped events rides the reply instead, so the overflow is loud.
const MAX_PENDING_EVENTS := 100

# Foreign-input labels an act carries back. The count is the measurement; these
# only have to say WHAT arrived, and a key somebody leant on repeats forever.
const MAX_FOREIGN_LABELS := 8

# A game_drive body longer than this is not one maneuver, and every byte of it
# is model output that crossed the socket. Split it.
const DRIVE_SOURCE_MAX_CHARS := 8000

# ---------------------------------------------------------------- recording
#
# One JPEG per CAPTURE_EVERY_PHYSICS physics frames while the game is actually
# running, with the agent's stated goal and the input the game really received
# drawn into the frame. Off unless the session sidecar carries `record`.

# PHYSICS frames between captures, not a frame rate: two ticks is 30fps of game
# time in a 60Hz game and 10fps in a 20Hz one, and in both cases the video plays
# back at real speed with no timestamp math. Anything reading this back has to
# derive the rate from the project's physics rate, not assume 60.
const CAPTURE_EVERY_PHYSICS := 2

# Measured on a real GPU: 2.9ms average to read the viewport back and 15.0ms to
# encode at this quality, so the encode dominates. That cost lands on drawn
# frames (159fps -> 129fps) and NOT on game time - physics measured 59.08Hz
# while recording against 59.05Hz while not.
const RECORD_JPEG_QUALITY := 0.75

# ------------------------------------------------------------------- speed

const SPEED_MONITORS := {
	"process_ms": ["TIME_PROCESS"],
	"physics_ms": ["TIME_PHYSICS_PROCESS"],
	"navigation_ms": ["TIME_NAVIGATION_PROCESS"],
	"draw_calls": ["RENDER_TOTAL_DRAW_CALLS_IN_FRAME"],
	"objects_drawn": ["RENDER_TOTAL_OBJECTS_IN_FRAME"],
	"primitives": ["RENDER_TOTAL_PRIMITIVES_IN_FRAME"],
	"nodes": ["OBJECT_NODE_COUNT"],
	"orphan_nodes": ["OBJECT_ORPHAN_NODE_COUNT"],
	"physics_bodies": ["PHYSICS_2D_ACTIVE_OBJECTS", "PHYSICS_3D_ACTIVE_OBJECTS"],
	"collision_pairs": ["PHYSICS_2D_COLLISION_PAIRS", "PHYSICS_3D_COLLISION_PAIRS"],
	"shader_compiles_total": [
		"PIPELINE_COMPILATIONS_CANVAS",
		"PIPELINE_COMPILATIONS_MESH",
		"PIPELINE_COMPILATIONS_SURFACE",
		"PIPELINE_COMPILATIONS_DRAW",
		"PIPELINE_COMPILATIONS_SPECIALIZATION",
	],
}
const SPEED_CENSUS_TOP := 15
const EDITOR_REPLY_TIMEOUT_MS := 3000

# Frames on disk before the stride DOUBLES and every second frame already
# written is deleted. p90 of a real run is 498s of live play - about 15k frames
# - so a recorder that simply stopped at the cap would bite one run in five and
# lose the END, which is where the verdict is decided. Overridable per session
# by the `record_max_frames` sidecar key.
const MAX_FRAMES := 9000

# The overlay's geometry is fixed VIEWPORT pixels rather than scaled to the
# game. A recorded frame keeps the viewport's own resolution - MAX_FRAME_EDGE
# exists because an observation crosses a socket, and these go straight to disk
# - so a canvas coordinate here is a pixel coordinate in the file, which is what
# lets the e2e gate probe the caption panel and the REC badge by coordinate.
const OVERLAY_LAYER := 128
const OVERLAY_PAD := 24.0
const CHIP_HEIGHT := 34.0
const CAPTION_FONT_SIZE := 28
# The floor the caption font shrinks to (see _fit_caption). A goal still too wide
# at this size is drawn untrimmed; nothing ellipsizes it.
const CAPTION_FONT_MIN := 16
const CHIP_FONT_SIZE := 22
# Opaque, not translucent: the gate reads these colours back out of a lossy
# JPEG, and a panel blended over the game is a different colour in every frame.
const PANEL_COLOR := Color(0.05, 0.06, 0.09)
# The caption floats OVER the game, so it is translucent.
const CAPTION_PANEL_COLOR := Color(0.05, 0.06, 0.09, 0.72)
const CHIP_PANEL_COLOR := Color(0.06, 0.07, 0.10, 0.82)
const CAPTION_SUB_FONT_SIZE := 20
const CHIP_ROW_GAP := 62.0
# Where the gate reads, and nowhere else.
const SENTINEL_X := 24.0
const SENTINEL_Y := 46.0
const SENTINEL_W := 60.0
const SENTINEL_H := 6.0
# Under the overlay, above the game.
const SEAT_LAYER := 1
const HARNESS_GROUP := "ziva_input_harness"
const BARE_MODIFIERS := ["Alt", "Ctrl", "Shift", "Meta", "Command", "Option", "Super"]
const REC_COLOR := Color(0.86, 0.13, 0.15)
const CHIP_COLOR := Color(0.16, 0.55, 0.36)
const CURSOR_COLOR := Color(1.0, 0.95, 0.4)
const TRAIL_COLOR := Color(1.0, 0.85, 0.2, 0.55)
const RIPPLE_MS := 450
const TRAIL_POINTS := 40
const MOUSE_LABELS := {
	MOUSE_BUTTON_LEFT: "LMB", MOUSE_BUTTON_RIGHT: "RMB", MOUSE_BUTTON_MIDDLE: "MMB"
}

# Inputs left pressed across acts by `sustain`, label -> the entry that pressed
# them, so the release edge is dispatched through exactly the same channel.
var _sustained: Dictionary = {}
# Inputs auto-held for the duration of an in-flight `until` wait, label -> entry.
# Always emptied before the act returns; only `sustain` outlives an act.
var _wait_held: Dictionary = {}
# Modifier keycodes this session holds down. Only these are stamped on injected
# events: the host's Input state also carries the real keyboard (and a Super whose
# key-up the desktop swallowed), which must not reach a seated game.
var _held_modifiers: Dictionary = {}
# Signal taps armed by game_watch, "node_path:signal" -> true. Recorders stay
# connected for the session's life; the session ends with the process.
var _watches: Dictionary = {}
# Events those taps recorded since the last op reply drained them.
var _events: Array = []
var _events_dropped := 0
# The game's own Engine.max_fps, captured at the first freeze so _thaw() can
# restore it. -1 = not captured yet (max_fps itself is never negative).
var _running_max_fps: int = -1
var _params: Dictionary = {}
var _start_ms: int = 0
var _start_frame: int = 0
var _beat_ms := 0
var _beat_first_frame := 0
var _beat_first_drawn := 0
var _beat_last_drawn := 0
# target -> Control, for the click-to-focus + text readback below.
var _typed_targets: Dictionary = {}

var _ws: WebSocketPeer = null
var _greeted := false
# Ops are strictly one at a time: each one is a coroutine spanning many frames,
# and a second op entering mid-flight would interleave two games' worth of input.
var _serving := false
# Set the moment a probe is caught writing to the game. A side effect cannot be
# undone, so the run is poisoned from that point on and no verdict drawn from it
# is worth anything: every later op refuses, and stop reports it.
var _tainted := ""
# Non-zero while this harness is inside its own parse_input_event/flush pair.
# Both dispatch synchronously, so the window is exact: whatever _input() sees
# with this at zero, nobody in this session sent.
var _injecting := 0
# Foreign edges seen since the act in flight thawed the tree, and what they
# were. Reset by _op_act, so a stray press between ops is never billed to an act.
var _foreign_in_act := 0
var _foreign_labels: Array = []

# Empty unless this session was told to record; every recorder path is gated on
# it, so a session without the sidecar keys behaves exactly as it always did.
var _record_dir := ""
var _record_max_frames := MAX_FRAMES
var _record_stride := CAPTURE_EVERY_PHYSICS
# The next frame_%06d index to write. Names are never reused, so decimation can
# delete from the middle without renumbering anything the encoder will read.
var _record_next := 0
var _record_kept := PackedInt32Array()
# Milliseconds the game was actually RUNNING. This, not wall clock, is what the
# encoder turns into a frame rate: a session spends most of its life frozen
# while the agent thinks, and none of that is in the video.
var _record_live_ms := 0.0
var _record_last_physics := -1
var _record_error := ""
var _capturing := false
var _capture_waited := 0
var _overlay: CanvasLayer = null
var _overlay_draw: Node2D = null
# The agent's stated goal for the op in flight - the caption's top line. The
# line under it is derived from _held, which is what the game actually got, so
# the two can disagree on screen. That disagreement is the whole point.
var _intent := ""
var _held: Dictionary = {}
var _caption_fit: Dictionary = {}
var _seat: SubViewport = null
var _seat_requested := false
var _seated_scene: Node = null
var _session_goal := ""
var _sig_cursor := Vector2i(-9999, -9999)
var _sig_held := -1
var _sig_intent := -1
var _sig_ripples := -1
var _sig_frozen := false
var _trail: Array = []
var _ripples: Array = []
var _speed_on := false
var _speed: Dictionary = {}
var _speed_monitors: Dictionary = {}
var _speed_last_usec := 0
var _editor_replies: Dictionary = {}


func _ready() -> void:
	if EngineDebugger.is_active() and not EngineDebugger.has_capture("ziva_pt"):
		EngineDebugger.register_message_capture("ziva_pt", _on_capture)
	if FileAccess.file_exists(SESSION_PATH):
		# Two autoloads pointing at this script means two harnesses dialling one
		# session. The second socket is refused with a 409 and the game then quits
		# - silent and baffling. A duplicate stands down loudly and lets the first
		# one work.
		if get_tree().get_nodes_in_group(HARNESS_GROUP).size() > 0:
			printerr(
				"ziva_input_harness: this script is registered as MORE THAN ONE autoload in "
				+ "project.godot. Only the first will drive the session; remove the duplicate "
				+ "entry (both point at res://addons/ziva_agent/scripts/ziva_input_harness.gd)."
			)
