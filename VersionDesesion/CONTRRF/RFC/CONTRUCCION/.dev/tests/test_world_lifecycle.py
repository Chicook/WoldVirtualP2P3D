from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import uuid

import pytest

from STM_HRTS.estado import LifecycleError, ProofOfPresence, WorldLifecycleManager


@dataclass
class _Clock:
    now: float = 1000.0

    def __call__(self):
        return self.now


class _Verifier:
    def verify(self, proof, *, now):
        return proof.proof == b"valid"


def _proof(subject="user-a"):
    return ProofOfPresence(
        subject=subject, audience="lifecycle", expires_at=datetime.now(timezone.utc) + timedelta(minutes=1),
        nonce=uuid.uuid4().hex, proof=b"valid",
    )


def _manager(tmp_path, clock, snapshots, *, authorize=lambda *args: True, poll=0.01):
    return WorldLifecycleManager(
        state_path=tmp_path / "lifecycle-state.json",
        audience="lifecycle", proof_verifier=_Verifier(), acl=type(
            "Acl", (), {"authorize": staticmethod(authorize)}
        )(),
        snapshotter=lambda kind, snapshot_id: snapshots.append((kind, snapshot_id)) or f"artifact:{snapshot_id}",
        clock=clock,
        poll_interval_s=poll,
    )


def test_leases_deduplican_usuarios_y_finalizan_solo_al_llegar_a_cero(tmp_path):
    clock, snapshots = _Clock(), []
    manager = _manager(tmp_path, clock, snapshots)
    assert manager.heartbeat(_proof("user-a"), "lease-a1") == 1
    assert manager.heartbeat(_proof("user-a"), "lease-a2") == 1
    assert manager.heartbeat(_proof("user-b"), "lease-b1") == 2
    assert manager.leave(_proof("user-a"), "lease-a1") == 2
    assert snapshots == []
    assert manager.leave(_proof("user-a"), "lease-a2") == 1
    assert snapshots == []
    assert manager.leave(_proof("user-b"), "lease-b1") == 0
    manager.tick()
    assert [kind for kind, _ in snapshots] == ["final"]


def test_expiracion_de_ultimo_lease_emite_un_solo_snapshot_final(tmp_path):
    clock, snapshots = _Clock(), []
    manager = _manager(tmp_path, clock, snapshots)
    manager.heartbeat(_proof(), "lease-a", ttl_s=10)
    clock.now += 11
    manager.tick()
    manager.tick()
    assert manager.usuarios_activos == 0
    assert [kind for kind, _ in snapshots] == ["final"]


def test_backup_horario_cada_3600_s_y_no_al_arrancar_ni_duplicado(tmp_path):
    clock, snapshots = _Clock(), []
    manager = _manager(tmp_path, clock, snapshots)
    manager.tick()
    assert snapshots == []
    manager.heartbeat(_proof(), "lease-a", ttl_s=120)
    for _ in range(35):
        clock.now += 100
        manager.heartbeat(_proof(), "lease-a", ttl_s=120)
    manager.tick()
    assert snapshots == []
    clock.now += 99
    manager.heartbeat(_proof(), "lease-a", ttl_s=120)
    clock.now += 1
    manager.heartbeat(_proof(), "lease-a", ttl_s=120)
    manager.tick()
    manager.tick()
    assert [kind for kind, _ in snapshots] == ["hourly"]

    restarted = _manager(tmp_path, clock, snapshots)
    assert snapshots == [("hourly", snapshots[0][1])]
    restarted.heartbeat(_proof(), "lease-a", ttl_s=120)
    restarted.tick()
    assert len(snapshots) == 1
    for _ in range(36):
        clock.now += 100
        restarted.heartbeat(_proof(), "lease-a", ttl_s=120)
    restarted.heartbeat(_proof(), "lease-a", ttl_s=120)
    restarted.tick()
    assert [kind for kind, _ in snapshots] == ["hourly", "hourly"]


def test_leases_fallan_cerrados_si_acl_falla_o_snapshotter_no_confirma(tmp_path):
    clock = _Clock()
    manager = _manager(tmp_path, clock, [], authorize=lambda *args: False)
    with pytest.raises(LifecycleError):
        manager.heartbeat(_proof(), "lease-a")
    assert manager.usuarios_activos == 0

    no_artifact = WorldLifecycleManager(
        state_path=tmp_path / "other-state.json", audience="lifecycle",
        proof_verifier=_Verifier(),
        acl=type("Acl", (), {"authorize": staticmethod(lambda *args: True)})(),
        snapshotter=lambda kind, snapshot_id: "", clock=clock,
    )
    no_artifact.heartbeat(_proof(), "lease-a")
    with pytest.raises(LifecycleError, match="no confirmó"):
        no_artifact.leave(_proof(), "lease-a")


def test_heartbeat_rechaza_replay_del_mismo_pop(tmp_path):
    manager = _manager(tmp_path, _Clock(), [])
    proof = _proof()
    assert manager.heartbeat(proof, "lease-a") == 1
    with pytest.raises(LifecycleError, match="Nonce PoP repetido"):
        manager.heartbeat(proof, "lease-b")


def test_scheduler_se_puede_detener_sin_dejar_hilo_activo(tmp_path):
    manager = _manager(tmp_path, _Clock(), [], poll=0.005)
    manager.start_scheduler()
    manager.stop_scheduler()
    assert manager._thread is None


def test_estado_de_backup_corrupto_o_con_fecha_futura_falla_cerrado(tmp_path):
    state_path = tmp_path / "lifecycle-state.json"
    clock = _Clock()
    state_path.write_text('{"schema_version":1,"last_hourly_snapshot_at":9999999}', encoding="utf-8")
    with pytest.raises(LifecycleError):
        _manager(tmp_path, clock, [])
