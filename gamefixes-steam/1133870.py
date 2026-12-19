"""Game fix for Space Engineers 2"""

from protonfixes import util


def early() -> None:
    # Game fails to start on NVIDIA GPUs (missing libraries) unless the GPU is hidden
    util.set_environment('PROTON_HIDE_NVIDIA_GPU', '1')
