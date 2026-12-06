board_runner_args(jlink "--device=nrf52840" "--speed=4000")
board_runner_args(openocd "--cmd-pre-init" "source [find target/nrf52.cfg]")
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
include(${ZEPHYR_BASE}/boards/common/openocd.board.cmake)
