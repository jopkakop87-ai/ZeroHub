"""Hardware monitor (GPU / CPU / RAM) and Game Boost helpers."""

import logging
import subprocess
from typing import Optional

import psutil
from PySide6.QtCore import QObject, QTimer, Signal


class SystemMonitor(QObject):
    """Background hardware stats collector, emits `stats_updated` every 2 seconds.

    GPU data comes from nvidia-smi (CREATE_NO_WINDOW so no console flashes);
    non-NVIDIA systems simply get None for GPU fields.
    """

    stats_updated = Signal(dict)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        psutil.cpu_percent(interval=None)  # prime the counter

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self.collect)

    def start(self) -> None:
        if not self._timer.isActive():
            self._timer.start()
            self.collect()

    def stop(self) -> None:
        self._timer.stop()

    @staticmethod
    def _get_gpu_stats() -> tuple[Optional[str], Optional[int], Optional[int]]:
        """Query nvidia-smi for name/load/temp. Returns (None, None, None) on failure."""
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=1.0,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
            )
            if result.returncode != 0 or not result.stdout.strip():
                return (None, None, None)
            name, load, temp = [part.strip() for part in result.stdout.splitlines()[0].split(",")]
            return (name, int(load), int(temp))
        except Exception:
            return (None, None, None)

    def collect(self) -> None:
        """Gather CPU/RAM/GPU stats and emit them."""
        try:
            cpu = psutil.cpu_percent(interval=None)
            vm = psutil.virtual_memory()
            gpu_name, gpu_load, gpu_temp = self._get_gpu_stats()

            self.stats_updated.emit({
                "cpu_percent": round(cpu),
                "ram_used_gb": round(vm.used / (1024 ** 3), 1),
                "ram_total_gb": round(vm.total / (1024 ** 3), 1),
                "gpu_name": gpu_name,
                "gpu_load": gpu_load,
                "gpu_temp": gpu_temp,
            })
        except Exception as e:
            self.logger.debug(f"stats collect error: {e}")


HIGH_PERFORMANCE_GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"


def _get_active_power_plan_guid() -> Optional[str]:
    """Return GUID of the currently active Windows power scheme, or None."""
    try:
        result = subprocess.run(
            ["powercfg", "/getactivescheme"],
            capture_output=True, text=True, timeout=2.0,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
        # Output like: "Power scheme GUID: <guid> (High performance) ..."
        for token in result.stdout.split():
            token = token.strip("()")
            if len(token) == 36 and token.count("-") == 4:
                return token
    except Exception:
        pass
    return None


def apply_game_boost(pid: int) -> Optional[str]:
    """Set high process priority + High Performance power plan.

    Returns the previous power scheme GUID so it can be restored later, or None.
    """
    try:
        psutil.Process(pid).nice(psutil.HIGH_PRIORITY_CLASS)
    except Exception as e:
        logging.getLogger(__name__).debug(f"Game boost: could not set priority for {pid}: {e}")

    previous_guid = _get_active_power_plan_guid()

    try:
        subprocess.run(
            ["powercfg", "/setactive", HIGH_PERFORMANCE_GUID],
            capture_output=True, timeout=2.0,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
    except Exception as e:
        logging.getLogger(__name__).debug(f"Game boost: powercfg setactive failed: {e}")

    return previous_guid


def restore_power_plan(previous_guid: Optional[str]) -> None:
    """Restore the original Windows power scheme after a game session ends."""
    if not previous_guid or previous_guid == HIGH_PERFORMANCE_GUID:
        return
    try:
        subprocess.run(
            ["powercfg", "/setactive", previous_guid],
            capture_output=True, timeout=2.0,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
    except Exception as e:
        logging.getLogger(__name__).debug(f"restore_power_plan failed: {e}")