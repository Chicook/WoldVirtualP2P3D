extends RefCounted
class_name Red
## Resolucion del destino de red P2P: argumentos CLI, p2p_session.json y beacon LAN.
## La usan ChunkManager (mundo) y Sonda (consulta antes del carrusel) para que
## ambos lados interpreten las mismas banderas (REGLAS_DE_ACTUALIZACION R8).

const PUERTO_WS := 8911
const PUERTO_BEACON := 8912
const PUERTO_API_P2P := 7890
const PUERTO_PORTAL_MIN := 3030
const PUERTO_PORTAL_MAX := 3040
const PASO_INSTANCIA := 20
const MAX_INSTANCIAS_LOCALES := 50

# Forma del anuncio UDP de descubrimiento. La baliza real mide ~24-36 bytes:
# BALIZA_MAX_BYTES descarta datagramas mayores (ruido o intento de amplificación)
# y BALIZA_MARCA fija el prefijo exacto que respetan C# (DescubrimientoP2P) y el
# emisor (ChunkManager). Es una sugerencia de descubrimiento, no una identidad.
const BALIZA_MARCA := "WOLDVIRTUAL_HOST"
const BALIZA_MAX_BYTES := 128


## Índice de la instancia local (WVP_INSTANCE_ID, 1..50) o 0 en modo normal.
static func indice_instancia() -> int:
	var raw := OS.get_environment("WVP_INSTANCE_ID").strip_edges()
	if raw.is_valid_int():
		var idx := int(raw)
		if idx > 0 and idx <= MAX_INSTANCIAS_LOCALES:
			return idx
	return 0


## Puerto WebSocket del mundo para esta instancia local.
static func puerto_ws_local() -> int:
	var idx := indice_instancia()
	return PUERTO_WS + idx * PASO_INSTANCIA if idx > 0 else PUERTO_WS


## Puerto HTTP de la API P2P local (señal/control), desplazado igual que el mundo.
static func puerto_api_local() -> int:
	var idx := indice_instancia()
	return PUERTO_API_P2P + idx * PASO_INSTANCIA if idx > 0 else PUERTO_API_P2P


## Puerto de la API P2P de un anfitrión a partir del puerto de su mundo (baliza LAN).
## El mundo es WebSocket; la señal y la DAO se piden por HTTP a este otro puerto.
static func puerto_api_desde_ws(puerto_ws: int) -> int:
	var desplazamiento := puerto_ws - PUERTO_WS
	if desplazamiento >= 0 and desplazamiento <= MAX_INSTANCIAS_LOCALES * PASO_INSTANCIA and desplazamiento % PASO_INSTANCIA == 0:
		return PUERTO_API_P2P + desplazamiento
	return PUERTO_API_P2P

# Solo memoria del proceso; incluye la invitación privada, nunca se publica.
static var _objetivo_validado: Dictionary = {}

static func guardar_validacion(objetivo: Dictionary) -> void:
	_objetivo_validado = objetivo.duplicate(true)

static func sesion_validada() -> bool:
	return not _objetivo_validado.is_empty()

static func limpiar_validacion() -> void:
	_objetivo_validado.clear()


## Devuelve {host, port, force_host, is_client, invitacion, nodo_id_corto, source}.
## `invitacion` es la credencial de la sesión que el proxy del anfitrión exige
## en el handshake WebSocket (`?invitacion=`); sin ella no se entra al mundo.
## `nodo_id_corto` es la huella de 16 hex de la identidad del nodo anfitrión.
static func resolver_objetivo() -> Dictionary:
	if sesion_validada():
		return _objetivo_validado.duplicate(true)
	var res := {
		"host": "127.0.0.1",
		"port": PUERTO_WS,
		"force_host": false,
		"is_client": false,
		"invitacion": "",
		"nodo_id_corto": "",
		"source": "predeterminado (loopback local)"
	}

	# 1. Argumentos de linea de comandos (motor y usuario).
	var all_args: Array = OS.get_cmdline_args()
	all_args.append_array(OS.get_cmdline_user_args())
	# El token de invitación nunca se imprime en claro (F2): redactar antes del log.
	var args_log := []
	for a in all_args:
		var s := str(a)
		var idx_inv := s.to_lower().find("invitacion=")
		if idx_inv >= 0:
			s = s.substr(0, idx_inv + 11) + "***"
		args_log.append(s)
	print("[Red/WS] Args evaluados para resolver rol/host: ", args_log)

	var cli_ip := ""
	var cli_port := 0
	var cli_is_client := false
	var cli_force_host := false
	var cli_invitacion := ""

	for i in range(all_args.size()):
		var arg: String = str(all_args[i]).strip_edges()
		if arg == "--client":
			cli_is_client = true
		elif arg == "--force-host" or arg == "--server":
			cli_force_host = true
		elif arg.begins_with("--ip="):
			cli_ip = arg.get_slice("=", 1).strip_edges().replace("\"", "").replace("'", "")
		elif arg.begins_with("--host="):
			cli_ip = arg.get_slice("=", 1).strip_edges().replace("\"", "").replace("'", "")
		elif arg.begins_with("--port="):
			cli_port = int(arg.get_slice("=", 1).strip_edges())
		elif arg == "--ip" or arg == "-ip" or arg == "--host":
			if i + 1 < all_args.size() and not str(all_args[i + 1]).begins_with("-"):
				cli_ip = str(all_args[i + 1]).strip_edges().replace("\"", "").replace("'", "")
		elif arg == "--port":
			if i + 1 < all_args.size() and not str(all_args[i + 1]).begins_with("-"):
				cli_port = int(str(all_args[i + 1]).strip_edges())
		elif arg.begins_with("--peer-url="):
			# substr y no get_slice: la URL puede traer más de un '=' (?invitacion=...).
			var url := arg.substr("--peer-url=".length()).strip_edges().replace("\"", "").replace("'", "")
			if not url.is_empty():
				var token := token_de_url(url)
				if not token.is_empty():
					cli_invitacion = token
				var parsed := parsear_url_host_puerto(url)
				if not parsed.get("host", "").is_empty():
					cli_ip = parsed["host"]
					if cli_port == 0:
						cli_port = parsed["port"]
		elif arg.begins_with("http://") or arg.begins_with("https://") or arg.begins_with("woldvirtual://"):
			var token := token_de_url(arg)
			if not token.is_empty():
				cli_invitacion = token
			var parsed := parsear_url_host_puerto(arg)
			if not parsed.get("host", "").is_empty():
				cli_ip = parsed["host"]
				if cli_port == 0:
					cli_port = parsed["port"]

	if cli_force_host:
		res["force_host"] = true
		if cli_port > 0 and cli_port <= 65535:
			res["port"] = cli_port
		res["source"] = "Linea de comandos (--force-host / --server)"
		return res

	if not cli_ip.is_empty():
		var final_port := cli_port if (cli_port > 0 and cli_port <= 65535) else PUERTO_WS
		res["host"] = cli_ip
		res["port"] = final_port
		res["is_client"] = true
		res["invitacion"] = cli_invitacion
		res["source"] = "Linea de comandos (--client / --ip / --peer-url)"
		return res

	if cli_is_client:
		res["is_client"] = true

	# 2. p2p_session.json escrito por el Visor C#.
	#    No se lee el `res://p2p_session.json` empaquetado en el PCK: es una foto
	#    antigua de una sesión y convertía cualquier arranque autónomo en cliente
	#    de un túnel muerto (mundo vacío, sin isla).
	var posibles_rutas := [
		"user://p2p_session.json",
		OS.get_executable_path().get_base_dir().path_join("test_user_data/user/p2p_session.json"),
		OS.get_executable_path().get_base_dir().path_join("p2p_session.json")
	]

	for ruta in posibles_rutas:
		if FileAccess.file_exists(ruta):
			var fa := FileAccess.open(ruta, FileAccess.READ)
			if fa:
				var txt := fa.get_as_text()
				fa.close()
				var j = JSON.parse_string(txt)
				if j is Dictionary:
					var remote_ip: String = str(j.get("remoteIp", "")).strip_edges()
					var remote_port: int = int(j.get("remotePort", PUERTO_WS))
					var es_cliente: bool = bool(j.get("esCliente", false))
					var es_primero: bool = bool(j.get("esPrimerUsuario", false))
					var rol: String = str(j.get("rolEfectivo", "")).strip_edges()
					var p_url: String = str(j.get("peerUrl", "")).strip_edges()
					var p_invitacion: String = str(j.get("invitacion", "")).strip_edges()
					var p_nodo_corto: String = str(j.get("nodoIdCorto", "")).strip_edges().to_lower()

					# El anfitrión también publica su propio `peerUrl` (el túnel que
					# comparte). Sin esta comprobación se interpretaba a sí mismo como
					# cliente y se quedaba sin isla. Manda el rol explícito.
					if not es_cliente and (es_primero or rol == "servidor_local"):
						res["force_host"] = true
						res["nodo_id_corto"] = p_nodo_corto
						res["source"] = "p2p_session.json (anfitrión local: " + ruta + ")"
						return res

					if not remote_ip.is_empty() and remote_ip != "127.0.0.1" and remote_ip != "localhost":
						res["host"] = remote_ip
						res["port"] = remote_port if remote_port > 0 else PUERTO_WS
						res["is_client"] = true
						res["invitacion"] = p_invitacion
						res["nodo_id_corto"] = p_nodo_corto
						res["source"] = "p2p_session.json (remoteIp explicito: " + ruta + ")"
						return res

					if not p_url.is_empty():
						var parsed := parsear_url_host_puerto(p_url)
						if not parsed.get("host", "").is_empty() and parsed["host"] != "127.0.0.1" and parsed["host"] != "localhost":
							res["host"] = parsed["host"]
							res["port"] = parsed["port"]
							res["is_client"] = true
							res["invitacion"] = p_invitacion if not p_invitacion.is_empty() else token_de_url(p_url)
							res["nodo_id_corto"] = p_nodo_corto
							res["source"] = "p2p_session.json (peerUrl: " + ruta + ")"
							return res

					if es_cliente:
						res["host"] = remote_ip if not remote_ip.is_empty() else "127.0.0.1"
						res["port"] = remote_port if remote_port > 0 else PUERTO_WS
						res["is_client"] = true
						res["invitacion"] = p_invitacion
						res["nodo_id_corto"] = p_nodo_corto
						res["source"] = "p2p_session.json (cliente explícito)"
						return res

					if es_primero:
						res["force_host"] = true
						res["nodo_id_corto"] = p_nodo_corto
						res["source"] = "p2p_session.json (esPrimerUsuario=true)"
						return res

	# 3. Auto-descubrimiento en red local (beacon UDP).
	var lan_host := buscar_host_en_lan(350)
	if not lan_host.is_empty():
		res["host"] = lan_host["host"]
		res["port"] = int(lan_host.get("port", PUERTO_WS))
		res["is_client"] = true
		res["nodo_id_corto"] = str(lan_host.get("nodo_id_corto", ""))
		res["source"] = "Auto-descubrimiento en red local (Beacon UDP LAN)"
		return res

	return res


## URL WebSocket del anfitrion a partir del host/puerto resueltos.
## - Túneles HTTP (cloudflared / serveo / localhost.run) -> wss://<host>
## - IP o nombre LAN -> ws://host:8911
## En los túneles se añade ?invitacion=... porque el WebNodo del anfitrión
## rechaza el handshake sin la credencial de la sesión.
static func resolver_url_ws(host: String, port: int, invitacion: String = "") -> String:
	var h := host.strip_edges().replace("\"", "").replace("'", "")
	var final_port := port if (port > 0 and port <= 65535) else PUERTO_WS
	var token_efectivo := invitacion.strip_edges()
	var bajo := h.to_lower()
	var url := ""
	if bajo.begins_with("ws://") or bajo.begins_with("wss://"):
		url = h
	elif bajo.begins_with("http://") or bajo.begins_with("https://") or bajo.begins_with("woldvirtual://"):
		if token_efectivo.is_empty():
			token_efectivo = token_de_url(h)
		var parsed := parsear_url_host_puerto(h)
		var host_limpio := str(parsed.get("host", "")).strip_edges()
		var puerto_limpio := int(parsed.get("port", final_port))
		if parece_dominio_publico(host_limpio):
			url = "wss://%s" % host_limpio
		else:
			url = "ws://%s:%d" % [host_limpio, puerto_limpio]
	elif parece_dominio_publico(h):
		url = "wss://%s" % h
	else:
		url = "ws://%s:%d" % [h, final_port]

	if token_efectivo.is_empty() or not token_de_url(url).is_empty():
		return url
	var pos_esquema := url.find("://")
	var tiene_ruta := pos_esquema >= 0 and url.find("/", pos_esquema + 3) >= 0
	var sep := "&" if url.contains("?") else ("?" if tiene_ruta else "/?")
	return "%s%sinvitacion=%s" % [url, sep, token_efectivo.uri_encode()]


## Extrae ?invitacion=<token> de un enlace de sesión (vacío si no hay).
static func token_de_url(url: String) -> String:
	var marca := "invitacion="
	var idx := url.find(marca)
	if idx < 0:
		return ""
	var resto := url.substr(idx + marca.length())
	var fin := resto.find("&")
	if fin >= 0:
		resto = resto.substr(0, fin)
	return resto.uri_decode().strip_edges()


## True para nombres de dominio enroutables por Internet (no IP, no LAN).
static func parece_dominio_publico(h: String) -> bool:
	var bajo := h.to_lower()
	if bajo.is_empty() or bajo == "localhost":
		return false
	if bajo.is_valid_ip_address():
		return false
	for sufijo in [".local", ".lan", ".home", ".internal", ".localdomain"]:
		if bajo.ends_with(sufijo):
			return false
	return bajo.contains(".")


static func parsear_url_host_puerto(url_str: String) -> Dictionary:
	var clean := url_str.strip_edges().replace("\"", "").replace("'", "")
	clean = clean.replace("wss://", "").replace("ws://", "").replace("https://", "").replace("http://", "").replace("woldvirtual://", "").strip_edges()
	clean = clean.get_slice("?", 0)
	if clean.contains("/"):
		clean = clean.split("/")[0]
	var host := clean
	var port := PUERTO_WS
	if clean.contains(":"):
		var partes := clean.split(":")
		host = partes[0].strip_edges()
		var p := int(partes[1].strip_edges())
		# 3030..3040 (WebNodo), 7890 (API P2P), 80/443 (HTTP) -> WebSocket del motor.
		if (p >= PUERTO_PORTAL_MIN and p <= PUERTO_PORTAL_MAX) or p == PUERTO_API_P2P or p == 80 or p == 443:
			port = PUERTO_WS
		elif p > 0 and p <= 65535:
			port = p
	return {"host": host, "port": port}


## Puerto WebSocket anunciado en la baliza, o 0 si el texto no tiene la forma
## exacta `WOLDVIRTUAL_HOST_WS_<puerto>[_API_<puerto>][_N_<16hex>]`.
static func parsear_puerto_ws_baliza(msg: String) -> int:
	var prefijo := BALIZA_MARCA + "_WS_"
	if not msg.begins_with(prefijo):
		return 0
	var resto := msg.substr(prefijo.length())
	var cola := ""
	var corte := resto.find("_")
	if corte >= 0:
		cola = resto.substr(corte)
		resto = resto.substr(0, corte)
	if not resto.is_valid_int() or resto.begins_with("-") or resto.begins_with("+"):
		return 0
	var puerto := int(resto)
	if puerto <= 0 or puerto > 65535:
		return 0
	if not cola.is_empty():
		var prefijo_api := "_API_"
		if cola.begins_with(prefijo_api):
			var api := cola.substr(prefijo_api.length())
			var cola_nodo := ""
			var corte_api := api.find("_")
			if corte_api >= 0:
				cola_nodo = api.substr(corte_api)
				api = api.substr(0, corte_api)
			if not api.is_valid_int() or api.begins_with("-") or api.begins_with("+"):
				return 0
			var puerto_api := int(api)
			if puerto_api <= 0 or puerto_api > 65535:
				return 0
			if not cola_nodo.is_empty() and not es_huella_nodo_baliza(cola_nodo):
				return 0
		elif not es_huella_nodo_baliza(cola):
			return 0
	return puerto


## Huella corta (16 hex minúsculas) de la identidad del nodo en la baliza
## (`_N_<16hex>`), o "" si no viene o no tiene la forma exacta.
static func huella_nodo_baliza(msg: String) -> String:
	var marca := "_N_"
	var idx := msg.rfind(marca)
	if idx < 0:
		return ""
	var huella := msg.substr(idx + marca.length())
	if not es_huella_nodo_baliza(marca + huella):
		return ""
	return huella


static func es_huella_nodo_baliza(s: String) -> bool:
	if not s.begins_with("_N_"):
		return false
	var h := s.substr(3)
	if h.length() != 16:
		return false
	for i in range(h.length()):
		var c := h[i]
		if not ((c >= "0" and c <= "9") or (c >= "a" and c <= "f")):
			return false
	return true


## Huella corta del nodo local según el canal de confianza que publica C#
## (user://canal_local.json) o la identidad persistente; "" si no existe.
static func nodo_id_local_corto() -> String:
	for ruta in ["user://canal_local.json", "user://identidad_nodo.json"]:
		if not FileAccess.file_exists(ruta):
			continue
		var fa := FileAccess.open(ruta, FileAccess.READ)
		if fa == null:
			continue
		var txt := fa.get_as_text()
		fa.close()
		var j = JSON.parse_string(txt)
		if not (j is Dictionary):
			continue
		var nodo_id := str(j.get("nodo_id", "")).strip_edges().to_lower()
		if nodo_id.length() >= 16:
			return nodo_id.substr(0, 16)
	return ""


## La baliza sólo se acepta desde la red local (IPv4 privada, loopback o enlace local).
static func ip_lan_permitida(ip: String) -> bool:
	if not ip.is_valid_ip_address():
		return false
	var partes := ip.split(".")
	if partes.size() != 4:
		return false
	var a := int(partes[0])
	var b := int(partes[1])
	if a == 10:
		return true
	if a == 172 and b >= 16 and b <= 31:
		return true
	if a == 192 and b == 168:
		return true
	if a == 127:
		return true
	if a == 169 and b == 254:
		return true
	return false


static func buscar_host_en_lan(timeout_ms: int = 350) -> Dictionary:
	var listener := PacketPeerUDP.new()
	var bind_err := listener.bind(PUERTO_BEACON)
	if bind_err != OK:
		return {}

	var start_time := Time.get_ticks_msec()
	while Time.get_ticks_msec() - start_time < timeout_ms:
		OS.delay_msec(25)
		if listener.get_available_packet_count() > 0:
			var pkt := listener.get_packet()
			if pkt.size() > BALIZA_MAX_BYTES:
				continue
			var msg := pkt.get_string_from_utf8()
			var sender_ip := listener.get_packet_ip()
			var beacon_port := parsear_puerto_ws_baliza(msg)
			if beacon_port > 0 and ip_lan_permitida(sender_ip):
				var mis_ips := IP.get_local_addresses()
				if not mis_ips.has(sender_ip) and sender_ip != "127.0.0.1":
					listener.close()
					print("[Red/WS] Par anfitrion detectado en LAN: ", sender_ip, ":", beacon_port)
					return {
						"host": sender_ip,
						"port": beacon_port,
						"nodo_id_corto": huella_nodo_baliza(msg)
					}
	listener.close()
	return {}
