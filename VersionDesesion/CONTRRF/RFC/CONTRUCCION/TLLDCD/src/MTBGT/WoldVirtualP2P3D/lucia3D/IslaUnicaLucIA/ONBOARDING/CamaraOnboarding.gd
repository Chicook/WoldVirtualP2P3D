class_name CamaraOnboarding
extends Node3D
## [ES] Controlador modular de cámara cinematográfica para OnboardingDAO.
##      Mejora la cámara existente con amortiguación exponencial independiente de FPS,
##      micro-respiración cinematográfica en planos de diálogo y transiciones cúbicas de FOV.
## [EN] Modular cinematic camera controller for OnboardingDAO.
##      Upgrades the existing camera with framerate-independent exponential damping,
##      subtle handheld breathing in dialogue shots, and cubic FOV transitions.

## [ES] Campo de visión vertical por defecto (grados).
## [EN] Default vertical field of view (degrees).
@export var fov_defecto: float = 46.0

## [ES] Distancia máxima de renderizado de la cámara.
## [EN] Camera far clip plane distance.
@export var far_defecto: float = 3000.0

## [ES] Constante de amortiguación exponencial para la posición de cámara.
## [EN] Exponential damping constant for camera position.
@export var suavizado_pos: float = 3.2

## [ES] Constante de amortiguación exponencial para el punto de mira.
## [EN] Exponential damping constant for the look-at target.
@export var suavizado_meta: float = 5.0

## [ES] Amplitud de la micro-respiración cinematográfica en planos fijos (metros).
## [EN] Amplitude of subtle cinematic breathing in static shots (meters).
@export var amplitud_respiracion: float = 0.025

## [ES] Ruta oficial del script PhantomCameraHost del addon Phantom Camera.
## [EN] Official path to the PhantomCameraHost script from the Phantom Camera addon.
const PHANTOM_HOST_SCRIPT_PATH: String = "res://addons/phantom_camera/scripts/phantom_camera_host/phantom_camera_host.gd"

var camara: Camera3D
var cam_pos: Node3D
var cam_meta: Node3D
var phantom_host: Node = null

var _tween: Tween
var _tiempo: float = 0.0


## [ES] Inicializa los nodos de posición, foco, la Camera3D activa y adjunta
##      PhantomCameraHost según la documentación oficial cuando el addon está instalado.
## [EN] Initializes position/target anchor nodes, the active Camera3D, and attaches
##      PhantomCameraHost per official documentation when the addon is installed.
func _ready() -> void:
	cam_pos = Node3D.new()
	cam_pos.name = "CamPos"
	add_child(cam_pos)

	cam_meta = Node3D.new()
	cam_meta.name = "CamMeta"
	add_child(cam_meta)

	camara = Camera3D.new()
	camara.name = "CamaraDAO"
	camara.fov = fov_defecto
	camara.far = far_defecto
	add_child(camara)
	_adjuntar_phantom_host()
	camara.current = true


## [ES] Adjunta un PhantomCameraHost como hijo de Camera3D para permitir transiciones
##      con nodos PhantomCamera3D en escenas de recepción, espejo y carrusel.
## [EN] Attaches a PhantomCameraHost child to Camera3D to enable transitions with
##      PhantomCamera3D nodes in reception, mirror, and carousel scenes.
func _adjuntar_phantom_host() -> void:
	if camara == null or not has_node("/root/PhantomCameraManager"):
		return
	if not ResourceLoader.exists(PHANTOM_HOST_SCRIPT_PATH):
		return
	var host_script: Script = ResourceLoader.load(PHANTOM_HOST_SCRIPT_PATH) as Script
	if host_script == null:
		return
	var host: Node = Node.new()
	host.name = "PhantomCameraHost"
	host.set_script(host_script)
	camara.add_child(host)
	phantom_host = host


## [ES] Actualiza posición, seguimiento amortiguado y micro-respiración cada frame.
## [EN] Updates position, damped follow tracking, and subtle breathing each frame.
func actualizar(delta: float, seguir: bool, objetivo: Node3D, offset_seguir: Vector3) -> void:
	if camara == null or cam_pos == null or cam_meta == null:
		return

	_tiempo += delta
	if seguir and objetivo != null:
		var meta: Vector3 = objetivo.global_position + Vector3(0.0, 1.25, 0.0)
		var destino: Vector3 = objetivo.global_position + offset_seguir
		var factor_meta: float = 1.0 - exp(-suavizado_meta * delta)
		var factor_pos: float = 1.0 - exp(-suavizado_pos * delta)
		cam_meta.global_position = cam_meta.global_position.lerp(meta, factor_meta)
		cam_pos.global_position = cam_pos.global_position.lerp(destino, factor_pos)

	var respiracion: Vector3 = Vector3.ZERO
	if not seguir and amplitud_respiracion > 0.0:
		respiracion = Vector3(
			sin(_tiempo * 0.65) * amplitud_respiracion * 0.6,
			sin(_tiempo * 0.95) * amplitud_respiracion,
			cos(_tiempo * 0.55) * amplitud_respiracion * 0.4
		)

	camara.global_position = cam_pos.global_position + respiracion
	if camara.global_position.distance_to(cam_meta.global_position) > 0.05:
		camara.look_at(cam_meta.global_position, Vector3.UP)


## [ES] Coloca la cámara inmediatamente en un encuadre exacto y toma el control.
## [EN] Snaps the camera immediately to an exact framing and makes it current.
func encuadrar(pos: Vector3, meta: Vector3, fov: float = 46.0) -> void:
	_detener_tween()
	cam_pos.global_position = pos
	cam_meta.global_position = meta
	camara.fov = fov
	camara.global_position = pos
	if pos.distance_to(meta) > 0.05:
		camara.look_at(meta, Vector3.UP)
	camara.current = true


## [ES] Realiza una transición cúbica suave de posición, foco y FOV opcional.
## [EN] Performs a smooth cubic transition of position, look-at target, and optional FOV.
func tomar_camara(pos: Vector3, meta: Vector3, dur: float, fov: float = -1.0) -> void:
	_detener_tween()
	_tween = create_tween()
	_tween.set_parallel(true)
	_tween.tween_property(cam_pos, "global_position", pos, dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_tween.tween_property(cam_meta, "global_position", meta, dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	if fov > 0.0:
		_tween.tween_property(camara, "fov", fov, dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


## [ES] Detiene cualquier transición activa de cámara.
## [EN] Stops any active camera transition tween.
func _detener_tween() -> void:
	if _tween != null and _tween.is_valid():
		_tween.kill()
