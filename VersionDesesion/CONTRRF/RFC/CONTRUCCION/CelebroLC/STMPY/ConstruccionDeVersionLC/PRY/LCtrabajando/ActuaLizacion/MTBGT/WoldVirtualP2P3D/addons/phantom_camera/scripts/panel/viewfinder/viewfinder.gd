@tool
extends Control

#region Constants

const _constants = preload("res://addons/phantom_camera/scripts/phantom_camera/phantom_camera_constants.gd")

# TODO - Should be in a central location
const _camera_2d_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/viewfinder/Camera2DIcon.svg")
const _camera_3d_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/viewfinder/Camera3DIcon.svg")
const _pcam_host_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/phantom_camera_host.svg")
const _pcam_2D_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/phantom_camera_2d.svg")
const _pcam_3D_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/phantom_camera_3d.svg")

const _overlay_color_alpha: float = 0.3

#endregion

#region @onready

@onready var target_point: Panel = %TargetPoint

@onready var dead_zone_container: Control = %DeadZoneContainer

@onready var dead_zone_left: Control = %DeadZoneLeft
@onready var dead_zone_top: Control = %DeadZoneTop
@onready var dead_zone_right: Control = %DeadZoneRight
@onready var dead_zone_bottom: Control = %DeadZoneBottom

@onready var dead_zone_left_dragger: Control = %DeadZoneLeftDragger
@onready var dead_zone_right_dragger: Control = %DeadZoneRightDragger
@onready var dead_zone_top_dragger: Control = %DeadZoneTopDragger
@onready var dead_zone_bottom_dragger: Control = %DeadZoneBottomDragger

@onready var aspect_ratio_container: AspectRatioContainer = %AspectRatioContainer
@onready var camera_viewport_panel: Panel = aspect_ratio_container.get_child(0)
@onready var viewfinder: Control = %Viewfinder
@onready var sub_viewport: SubViewport = %SubViewport

@onready var empty_state_control: Control = %EmptyStateControl
@onready var empty_state_icon: TextureRect = %EmptyStateIcon
@onready var empty_state_text: RichTextLabel = %EmptyStateText
@onready var add_node_button: Button = %AddNodeButton
@onready var add_node_button_text: RichTextLabel = %AddNodeTypeText

@onready var priority_override_button: Button = %PriorityOverrideButton
@onready var priority_override_name_label: Label = %PriorityOverrideNameLabel

@onready var camera_2d: Camera2D = %Camera2D

@onready var pcam_host_list: VBoxContainer = %PCamHostList

#endregion


#region Private Variables

var _no_open_scene_icon: CompressedTexture2D = preload("res://addons/phantom_camera/icons/viewfinder/SceneTypesIcon.svg")
var _no_open_scene_string: String = "[b]2D[/b] or [b]3D[/b] scene open"

var _selected_camera: Node
var _active_pcam: Node

var _is_2d: bool

var _pcam_manager: Node

var _root_node: Node

var _active_scene_root: Node

var _is_editable_instance: bool
var _prev_drag_dead_zone: Vector2

var _has_pcam_host: bool = false
var _physics_based: bool = false

#endregion


#region Public Variables

var pcam_host_group: Array[PhantomCameraHost]

var is_scene: bool

var viewfinder_visible: bool

var pcam_host: PhantomCameraHost

#endregion


#region Private Functions

func _ready() -> void:
	_assign_manager()

	if not Engine.is_editor_hint():
		empty_state_control.visible = false

	priority_override_button.visible = false

	# Triggered when viewport size is changed in Project Settings
	ProjectSettings.settings_changed.connect(_settings_changed)

	# PCam Host List
	pcam_host_list.visible = false
	_visibility_check()

	if EngineDebugger.is_active():
		EngineDebugger.register_message_capture(_constants.DEBUG_PCAM, _send_dead_zone_changed_debug_signal)


func _pcam_host_switch(new_pcam_host: PhantomCameraHost) -> void:
	_set_viewfinder_camera(new_pcam_host, true)


func _exit_tree() -> void:
	if aspect_ratio_container.resized.is_connected(_resized):
		aspect_ratio_container.resized.disconnect(_resized)

	if add_node_button.pressed.is_connected(_visibility_check):
		add_node_button.pressed.disconnect(_visibility_check)

	if is_instance_valid(_active_pcam):
		_disconnect_active_pcam_signals()

	if priority_override_button.pressed.is_connected(_select_override_pcam):
		priority_override_button.pressed.disconnect(_select_override_pcam)


func _process(_delta: float) -> void:
	if not _has_pcam_host or _physics_based: return
	_process_viewfinder()


func _physics_process(_delta: float) -> void:
	if not _has_pcam_host or not _physics_based: return
	_process_viewfinder()


func _process_viewfinder() -> void:
	if Engine.is_editor_hint() and not viewfinder_visible: return
	if not is_instance_valid(_active_pcam): return
	if not is_instance_valid(pcam_host): return

	if not Engine.is_editor_hint():
		target_point.position = camera_viewport_panel.size * _active_pcam.viewport_position - target_point.size / 2

	if not _is_2d: return
	if not is_instance_valid(pcam_host.camera_2d): return

	var window_size_height: float = ProjectSettings.get_setting("display/window/size/viewport_height")
	sub_viewport.size_2d_override = sub_viewport.size * (window_size_height / sub_viewport.size.y)

	camera_2d.global_transform = pcam_host.camera_2d.global_transform
	camera_2d.offset = pcam_host.camera_2d.offset
	camera_2d.zoom = pcam_host.camera_2d.zoom
	camera_2d.ignore_rotation = pcam_host.camera_2d.ignore_rotation
	camera_2d.anchor_mode = pcam_host.camera_2d.anchor_mode
	camera_2d.limit_left = pcam_host.camera_2d.limit_left
	camera_2d.limit_top = pcam_host.camera_2d.limit_top
	camera_2d.limit_right = pcam_host.camera_2d.limit_right
	camera_2d.limit_bottom = pcam_host.camera_2d.limit_bottom


func _settings_changed() -> void:
	var viewport_size: Vector2 = Vector2(
			ProjectSettings.get_setting("display/window/size/viewport_width"),
			ProjectSettings.get_setting("display/window/size/viewport_height")
	)
	aspect_ratio_container.ratio = viewport_size.x / viewport_size.y
	camera_viewport_panel.size.x = viewport_size.x / (viewport_size.y / sub_viewport.size.y)

	# Applies Project Settings to Viewport
	sub_viewport.canvas_item_default_texture_filter = ProjectSettings.get_setting("rendering/textures/canvas_textures/default_texture_filter")


func _visibility_check() -> void:
	if not is_inside_tree(): return
	if not viewfinder_visible: return
	if not Engine.has_singleton(_constants.PCAM_MANAGER_NODE_NAME): return
	if not is_instance_valid(Engine.get_singleton(_constants.PCAM_MANAGER_NODE_NAME)): return
	_assign_manager()

	var pcam_host: PhantomCameraHost
	var has_camera: bool = false

	if not Engine.get_singleton(_constants.PCAM_MANAGER_NODE_NAME).get_phantom_camera_hosts().is_empty():
		has_camera = true
		pcam_host = Engine.get_singleton(_constants.PCAM_MANAGER_NODE_NAME).get_phantom_camera_hosts()[0]
		_set_pcam_host(pcam_host)

	var root: Node = EditorInterface.get_edited_scene_root()
	if root is Node2D:
		var camera_2d: Camera2D

		if has_camera:
			camera_2d = pcam_host.camera_2d
		else:
			camera_2d = _get_camera_2d()

		_is_2d = true
		is_scene = true
		add_node_button.visible = true
		_check_camera(root, camera_2d)
	elif root is Node3D:
		var camera_3d: Camera3D
		if has_camera:
			camera_3d = pcam_host.camera_3d
		elif root.get_viewport() != null:
			if root.get_viewport().get_camera_3d() != null:
				camera_3d = root.get_viewport().get_camera_3d()

		_is_2d = false
		is_scene = true
		add_node_button.visible = true
		_check_camera(root, camera_3d)
	else:
		# Is not a 2D or 3D scene
		is_scene = false
		_set_empty_viewfinder_state(_no_open_scene_string, _no_open_scene_icon)
		add_node_button.visible = false

		# Checks if a new scene is created and changes viewfinder accordingly
		if not get_tree().node_added.is_connected(_node_added_to_scene):
			get_tree().node_added.connect(_node_added_to_scene)

	if not priority_override_button.pressed.is_connected(_select_override_pcam):
		priority_override_button.pressed.connect(_select_override_pcam)


func _node_added_to_scene(node: Node) -> void:
	if node is Node2D or node is Node3D:
		get_tree().node_added.disconnect(_node_added_to_scene)
		_visibility_check()


func _get_camera_2d() -> Camera2D:
	var edited_scene_root: Node = EditorInterface.get_edited_scene_root()

	if edited_scene_root == null: return null

	var viewport: Viewport = edited_scene_root.get_viewport()
	if viewport == null: return null

	var viewport_rid: RID = viewport.get_viewport_rid()
	if viewport_rid == null: return null

	var camerasGroupName: String = "__cameras_%d" % viewport_rid.get_id()
	var cameras: Array[Node] = get_tree().get_nodes_in_group(camerasGroupName)

	for camera in cameras:
		if camera is Camera2D and camera.is_current:
			return camera

	return null


func _check_camera(root: Node, camera: Node) -> void:
	var camera_string: String
	var pcam_string: String
	var color: Color
	var camera_icon: CompressedTexture2D
	var pcam_icon: CompressedTexture2D

	if _is_2d:
		camera_string = _constants.CAMERA_2D_NODE_NAME
		pcam_string = _constants.PCAM_2D_NODE_NAME
		color = _constants.COLOR_2D
		camera_icon = _camera_2d_icon
		pcam_icon = _pcam_2D_icon
	else:
		camera_string = _constants.CAMERA_3D_NODE_NAME
		pcam_string = _constants.PCAM_3D_NODE_NAME
		color = _constants.COLOR_3D
		camera_icon = _camera_3d_icon
		pcam_icon = _pcam_3D_icon

	if camera:
#		Has Camera
		if camera.get_children().size() > 0:
			for cam_child in camera.get_children():
				if cam_child is PhantomCameraHost:
					_set_pcam_host(cam_child)

				if pcam_host:
					if get_tree().root.get_node(_constants.PCAM_MANAGER_NODE_NAME).get_phantom_camera_2ds() or \
					get_tree().root.get_node(_constants.PCAM_MANAGER_NODE_NAME).get_phantom_camera_3ds():
						## Pcam exists in tree
						_set_viewfinder(root, true)
						_set_viewfinder_state()
						%NoSupportMsg.visible = false
					else:
						## No PCam in scene
						_update_button(pcam_string, pcam_icon, color)
						_set_empty_viewfinder_state(pcam_string, pcam_icon)
				else:
					## No PCamHost in scene
