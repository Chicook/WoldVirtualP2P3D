"""Leases de presencia y planificación local de snapshots del mundo.

No inicia red ni túneles. La política de autorización y el callback de snapshots
deben estar inyectados; el callback debe usar la fachada protegida de LucIA.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .world_security import AclAuthorizer, InMemoryReplayCache, ProofOfPresence, ProofVerifier, ReplayCache, nonce_is_valid


class LifecycleError(Exception):
    """Error de ciclo de vida, leases o scheduler."""


@dataclass(frozen=True)
class UserLease:
    subject_id: str
    lease_id: str
    expires_at: float


SnapshotCallback = Callable[[str, str], str]


class WorldLifecycleManager:
    """Leases deduplicados y snapshots horarios/finales con IDs idempotentes.

    `state_path` persiste la hora del último backup horario para que reiniciar
    el proceso no genere un snapshot inmediato en cada arranque. Los leases son
    locales al proceso; la coordinación distribuida/fencing queda fuera de esta fase.
    """

    def __init__(
        self,
        *,
        state_path: Path | str,
        audience: str,
        proof_verifier: ProofVerifier | None,
        acl: AclAuthorizer | None,
        replay_cache: ReplayCache | None = None,
        snapshotter: SnapshotCallback | None,
        clock: Callable[[], float] = time.time,
        lease_ttl_max_s: float = 120.0,
        backup_interval_s: float = 3600.0,
        poll_interval_s: float = 1.0,
    ) -> None:
        if not audience or proof_verifier is None or acl is None or snapshotter is None:
            raise ValueError("El manager requiere audiencia, verificador PoP, ACL y snapshotter protegidos")
        if not (0 < lease_ttl_max_s <= 120 and backup_interval_s == 3600 and poll_interval_s > 0):
            raise ValueError("TTL inválido o backup_interval_s debe ser exactamente 3600 s")
        self._state_path = Path(state_path).expanduser().resolve()
        self._audience = audience
        self._proof_verifier = proof_verifier
        self._acl = acl
        self._replay_cache = replay_cache or InMemoryReplayCache()
        self._snapshotter = snapshotter
        self._clock = clock
        self._lease_ttl_max_s = float(lease_ttl_max_s)
        self._backup_interval_s = float(backup_interval_s)
        self._poll_interval_s = float(poll_interval_s)
        self._leases: dict[str, UserLease] = {}
        self._lock = threading.RLock()
        self._last_hourly_snapshot_at = self._load_last_backup()
        now = self._now()
        self._next_hourly_due = (
            self._last_hourly_snapshot_at + self._backup_interval_s
            if self._last_hourly_snapshot_at is not None
            else now + self._backup_interval_s
        )
        self._cycle = 0
        self._had_active_users = False
        self._final_snapshot_done = True
        self._pending_final_id: str | None = None
        self._instance_id = uuid.uuid4().hex
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_scheduler_error: Exception | None = None

    @property
    def usuarios_activos(self) -> int:
        now = self._now()
        with self._lock:
            return len({lease.subject_id for lease in self._leases.values() if lease.expires_at > now})

    @property
    def last_scheduler_error(self) -> Exception | None:
        return self._last_scheduler_error

    def heartbeat(self, proof: ProofOfPresence, lease_id: str, *, ttl_s: float = 60.0) -> int:
        self._validar_identidad(proof.subject if isinstance(proof, ProofOfPresence) else "", lease_id)
        if not isinstance(ttl_s, (int, float)) or isinstance(ttl_s, bool) or not (0 < ttl_s <= self._lease_ttl_max_s):
            raise LifecycleError("TTL de lease inválido o superior al máximo permitido")
        self._autorizar(proof, "lease.heartbeat", lease_id)
        subject_id = proof.subject
        now = self._now()
        with self._lock:
            self._expire_leases(now)
            if self._pending_final_id is not None and not self._final_snapshot_done:
                self._finalize_cycle()
            existing = self._leases.get(lease_id)
            if existing is not None and existing.subject_id != subject_id:
                raise LifecycleError("lease_id ya pertenece a otro sujeto")
            was_empty = not self._active_subjects(now)
            self._leases[lease_id] = UserLease(subject_id, lease_id, now + float(ttl_s))
            if was_empty:
                self._cycle += 1
                self._had_active_users = True
                self._final_snapshot_done = False
                self._pending_final_id = None
                if self._last_hourly_snapshot_at is None:
                    self._next_hourly_due = now + self._backup_interval_s
                elif self._next_hourly_due < now:
                    self._next_hourly_due = now
            return len(self._active_subjects(now))

    def leave(self, proof: ProofOfPresence, lease_id: str) -> int:
        self._validar_identidad(proof.subject if isinstance(proof, ProofOfPresence) else "", lease_id)
        self._autorizar(proof, "lease.leave", lease_id)
        subject_id = proof.subject
        now = self._now()
        with self._lock:
            self._expire_leases(now)
            existing = self._leases.get(lease_id)
            if existing is not None and existing.subject_id != subject_id:
                raise LifecycleError("lease_id no pertenece al sujeto autenticado")
            self._leases.pop(lease_id, None)
            active = self._active_subjects(now)
            if not active and self._had_active_users:
                self._finalize_cycle()
            return len(active)

    def tick(self) -> None:
        """Expira leases y ejecuta como máximo un backup horario debido."""
        now = self._now()
        with self._lock:
            self._expire_leases(now)
            if self._pending_final_id is not None and not self._final_snapshot_done:
                self._finalize_cycle()
            if self._active_subjects(now) and now >= self._next_hourly_due:
                snapshot_id = f"hourly-{int(now // self._backup_interval_s):012d}"
                self._crear_snapshot("hourly", snapshot_id)
                self._last_hourly_snapshot_at = now
                self._persist_state()
                self._next_hourly_due = now + self._backup_interval_s
            elif not self._active_subjects(now):
                # El tiempo ocioso no genera ráfagas de snapshots al siguiente ingreso.
                self._next_hourly_due = now + self._backup_interval_s

    def start_scheduler(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._scheduler_loop,
                name="WorldLifecycleScheduler",
                daemon=True,
            )
            self._thread.start()

    def stop_scheduler(self, timeout_s: float = 5.0) -> None:
        self._stop_event.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=max(0.0, timeout_s))
            if thread.is_alive():
                raise LifecycleError("El scheduler no terminó dentro del timeout")
            self._thread = None

    def _scheduler_loop(self) -> None:
        while not self._stop_event.wait(self._poll_interval_s):
            try:
                self.tick()
                self._last_scheduler_error = None
            except Exception as exc:
                self._last_scheduler_error = exc

    def _expire_leases(self, now: float) -> None:
        previously_active = bool(self._active_subjects(now, ignore_expired=True))
        for lease_id, lease in tuple(self._leases.items()):
            if lease.expires_at <= now:
                del self._leases[lease_id]
        if previously_active and not self._active_subjects(now) and self._had_active_users:
            self._finalize_cycle()

    def _finalize_cycle(self) -> None:
        if self._final_snapshot_done:
            return
        if self._pending_final_id is None:
            self._pending_final_id = f"final-{self._instance_id}-{self._cycle:08d}"
        self._crear_snapshot("final", self._pending_final_id)
        self._final_snapshot_done = True
        self._pending_final_id = None
        self._had_active_users = False

    def _active_subjects(self, now: float, *, ignore_expired: bool = False) -> set[str]:
        return {
            lease.subject_id for lease in self._leases.values()
            if ignore_expired or lease.expires_at > now
        }

    def _autorizar(self, proof: ProofOfPresence | None, action: str, resource: str) -> None:
        now = datetime.now(timezone.utc)
        if (not isinstance(proof, ProofOfPresence)
                or not isinstance(proof.subject, str) or not proof.subject.strip()
                or proof.audience != self._audience
                or not nonce_is_valid(proof.nonce)
                or not isinstance(proof.proof, bytes) or not proof.proof
                or not isinstance(proof.expires_at, datetime) or proof.expires_at.tzinfo is None
                or proof.expires_at <= now):
            raise LifecycleError("PoP de lease ausente, caducado o con audiencia incorrecta")
        try:
            if self._proof_verifier.verify(proof, now=now) is not True:
                raise LifecycleError("ProofOfPresence de lease inválido")
            if not self._replay_cache.consume(
                proof.subject, proof.nonce, proof.expires_at, now=now,
            ):
                raise LifecycleError("Nonce PoP repetido o cache anti-replay saturada")
            if self._acl.authorize(proof.subject, action, resource) is not True:
                raise LifecycleError("ACL denegó operación de lease")
        except LifecycleError:
            raise
        except Exception as exc:
            raise LifecycleError("Fallo de autorización de lease; denegación fail-closed") from exc

    def _crear_snapshot(self, kind: str, snapshot_id: str) -> str:
        result = self._snapshotter(kind, snapshot_id)
        if not isinstance(result, str) or not result.strip():
            raise LifecycleError("El snapshotter no confirmó un artefacto guardado")
        return result

    def _now(self) -> float:
        value = self._clock()
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise LifecycleError("El reloj del ciclo de vida devolvió un instante inválido")
        return float(value)

    @staticmethod
    def _validar_identidad(subject_id: str, lease_id: str) -> None:
        if (not isinstance(subject_id, str) or not subject_id.strip() or len(subject_id) > 128
                or not isinstance(lease_id, str) or not lease_id.strip() or len(lease_id) > 128):
            raise LifecycleError("subject_id/lease_id inválido")

    def _load_last_backup(self) -> float | None:
        if not self._state_path.exists():
            return None
        try:
            raw = self._state_path.read_text(encoding="utf-8")
            if len(raw.encode("utf-8")) > 4096:
                raise ValueError("state file demasiado grande")
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("schema_version") != 1:
                raise ValueError("schema_version inválido")
            value = data["last_hourly_snapshot_at"]
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(float(value)) or value < 0
                    or float(value) > self._now() + 5.0):
                raise ValueError("marca temporal inválida")
            return float(value)
        except Exception as exc:
            raise LifecycleError("Estado del scheduler inválido; se detiene fail-closed") from exc

    def _persist_state(self) -> None:
        if self._last_hourly_snapshot_at is None:
            return
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            {"schema_version": 1, "last_hourly_snapshot_at": self._last_hourly_snapshot_at},
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        fd, temp_name = tempfile.mkstemp(prefix=".lifecycle-", suffix=".tmp", dir=self._state_path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self._state_path)
        except Exception:
            Path(temp_name).unlink(missing_ok=True)
            raise
