#!/usr/bin/env python3
"""
Generate complete ZMK + ZMK Studio board definition & keymap for dboard_alice15_v3
(Raytac MDBT50Q-1MV2 / nRF52840) directly from Lean-verified spec JSON:
    spec/dboard_alice15.verified.json

Outputs under firmware/zmk/:
  - boards/arm/dboard_alice15_v3/dboard_alice15_v3.dts (exact gpio0/gpio1 + physical_layout0 +-15 deg + vbatt ADC)
  - boards/arm/dboard_alice15_v3/{dboard_alice15_v3_defconfig,Kconfig.board,Kconfig.defconfig,board.cmake,CMakeLists.txt}
  - config/{dboard_alice15_v3.keymap,dboard_alice15_v3.conf,west.yml}
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
ZMK_DIR = ROOT / "firmware" / "zmk"
BOARD_NAME = "dboard_alice15_v3"
BOARD_DIR = ZMK_DIR / "boards" / "arm" / BOARD_NAME
CONFIG_DIR = ZMK_DIR / "config"

# Visual row order (5 physical rows, top-to-bottom, left-to-right) mapped by switch ref.
# Verified to cover all 65 keys from dboard_alice15_ver.1.kicad_pcb exactly once.
PHYSICAL_KEY_ORDER = [
    # Row 0 (Number row, 15 keys: Esc/Macro + ` 1..6 | 7..0 - = Backspace)
    ("SW60", "&kp ESC",   "&kp GRAVE"),
    ("SW52", "&kp GRAVE", "&kp F1"),
    ("SW42", "&kp N1",    "&kp F2"),
    ("SW37", "&kp N2",    "&kp F3"),
    ("SW29", "&kp N3",    "&kp F4"),
    ("SW19", "&kp N4",    "&kp F5"),
    ("SW11", "&kp N5",    "&kp F6"),
    ("SW1",  "&kp N6",    "&kp F7"),
    ("SW10", "&kp N7",    "&kp F8"),
    ("SW18", "&kp N8",    "&kp F9"),
    ("SW28", "&kp N9",    "&kp F10"),
    ("SW36", "&kp N0",    "&kp F11"),
    ("SW41", "&kp MINUS", "&kp F12"),
    ("SW51", "&kp EQUAL", "&kp DEL"),
    ("SW67", "&kp BSPC",  "&kp DEL"),
    # Row 1 (QWERTY row, 14 keys)
    ("SW53", "&kp TAB",   "&bt BT_SEL 0"),
    ("SW43", "&kp Q",     "&bt BT_SEL 1"),
    ("SW30", "&kp W",     "&bt BT_SEL 2"),
    ("SW20", "&kp E",     "&bt BT_SEL 3"),
    ("SW12", "&kp R",     "&out OUT_TOG"),
    ("SW2",  "&kp T",     "&trans"),
    ("SW9",  "&kp Y",     "&trans"),
    ("SW17", "&kp U",     "&trans"),
    ("SW27", "&kp I",     "&kp UP"),
    ("SW35", "&kp O",     "&trans"),
    ("SW40", "&kp P",     "&kp PSCRN"),
    ("SW50", "&kp LBKT",  "&kp HOME"),
    ("SW59", "&kp RBKT",  "&kp END"),
    ("SW66", "&kp BSLH",  "&bt BT_CLR"),
    # Row 2 (ASDF row, 13 keys)
    ("SW54", "&kp LCTRL", "&kp CAPS"),
    ("SW44", "&kp A",     "&trans"),
    ("SW31", "&kp S",     "&trans"),
    ("SW21", "&kp D",     "&trans"),
    ("SW13", "&kp F",     "&trans"),
    ("SW3",  "&kp G",     "&trans"),
    ("SW8",  "&kp H",     "&kp LEFT"),
    ("SW16", "&kp J",     "&kp DOWN"),
    ("SW26", "&kp K",     "&kp UP"),
    ("SW34", "&kp L",     "&kp RIGHT"),
    ("SW39", "&kp SEMI",  "&kp PG_UP"),
    ("SW49", "&kp SQT",   "&kp PG_DN"),
    ("SW65", "&kp RET",   "&trans"),
    # Row 3 (ZXCV row, 14 keys)
    ("SW55", "&kp LSHFT", "&trans"),
    ("SW45", "&kp Z",     "&trans"),
    ("SW32", "&kp X",     "&trans"),
    ("SW22", "&kp C",     "&trans"),
    ("SW14", "&kp V",     "&trans"),
    ("SW4",  "&kp B",     "&trans"),
    ("SW7",  "&kp B",     "&trans"),
    ("SW15", "&kp N",     "&trans"),
    ("SW25", "&kp M",     "&trans"),
    ("SW33", "&kp COMMA", "&trans"),
    ("SW38", "&kp DOT",   "&trans"),
    ("SW48", "&kp FSLH",  "&kp UP"),
    ("SW58", "&kp RSHFT", "&trans"),
    ("SW64", "&mo 1",     "&trans"),
    # Row 4 (Bottom row, 9 keys)
    ("SW56", "&kp LGUI",  "&studio_unlock"),
    ("SW46", "&kp LALT",  "&trans"),
    ("SW23", "&mo 1",     "&trans"),
    ("SW5",  "&kp SPACE", "&trans"),
    ("SW6",  "&kp SPACE", "&trans"),
    ("SW24", "&kp RALT",  "&trans"),
    ("SW47", "&kp LEFT",  "&kp LEFT"),
    ("SW57", "&kp DOWN",  "&kp DOWN"),
    ("SW63", "&kp RIGHT", "&bootloader"),
]


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    keys_by_ref = {k["ref"]: k for k in spec["keys"]}
    pins_by_net = {p["net"]: p for p in spec["mcu_pins"]}

    # Strict 1:1 consistency validation against Lean-verified spec
    order_refs = [ref for ref, _, _ in PHYSICAL_KEY_ORDER]
    assert len(order_refs) == len(spec["keys"]) == 65, f"Expected 65 keys, got {len(order_refs)}"
    assert set(order_refs) == set(keys_by_ref.keys()), (
        f"Key set mismatch: diff={set(order_refs) ^ set(keys_by_ref.keys())}"
    )

    row_gpios = []
    for r in range(10):
        p = pins_by_net[f"row{r}"]
        row_gpios.append(f"            <&{p['zmk_port']} {p['zmk_pin']} (GPIO_ACTIVE_HIGH | GPIO_PULL_DOWN)>")

    col_gpios = []
    for c in range(8):
        p = pins_by_net[f"col{c}"]
        col_gpios.append(f"            <&{p['zmk_port']} {p['zmk_pin']} GPIO_ACTIVE_HIGH>")

    # Build default_transform (65 RC(row, col) entries)
    transform_entries = [f"RC({keys_by_ref[ref]['row']},{keys_by_ref[ref]['col']})" for ref in order_refs]
    # Group neatly by physical row lengths (15, 14, 13, 14, 9)
    row_slices = [(0, 15), (15, 29), (29, 42), (42, 56), (56, 65)]
    transform_lines = [
        "            " + " ".join(transform_entries[s:e])
        for s, e in row_slices
    ]

    # Build ZMK Studio physical_layout0 (1U = 19.05 mm -> 100 centi-U; Y inverted to top-down for ZMK Studio)
    xs = [k["x_mm"] for k in spec["keys"]]
    ys = [k["y_mm"] for k in spec["keys"]]
    min_x = min(xs) - 10.0
    max_y = max(ys) + 10.0

    phys_lines = []
    for ref in order_refs:
        k = keys_by_ref[ref]
        w_cu = round(k["u"] * 100)
        h_cu = 100
        # ZMK key_physical_attrs uses top-left (x, y) in centi-U and rotation in centi-degrees (CW positive in Y-down)
        cx_cu = (k["x_mm"] - min_x) / 19.05 * 100.0
        cy_cu = (max_y - k["y_mm"]) / 19.05 * 100.0
        x_cu = round(cx_cu - w_cu / 2.0)
        y_cu = round(cy_cu - h_cu / 2.0)
        # Y-up CCW +15 deg -> Y-down CW -15 deg in ZMK Studio
        rot_cdeg = -int(k["angle_deg"]) * 100
        rx_cu = round(cx_cu)
        ry_cu = round(cy_cu)
        phys_lines.append(
            f"            <&key_physical_attrs {w_cu:3d} {h_cu:3d} {x_cu:4d} {y_cu:3d} ({rot_cdeg}) {rx_cu:4d} {ry_cu:3d}>"
        )

    BOARD_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Board Devicetree (.dts)
    dts = f"""/*
 * AUTO-GENERATED FROM spec/dboard_alice15.verified.json (Lean 4 formally verified)
 * Board: dboard_alice15_v3 (Raytac MDBT50Q-1MV2 / Nordic nRF52840, TELEC certified)
 */

/dts-v1/;
#include <nordic/nrf52840_qiaa.dtsi>
#include <dt-bindings/zmk/matrix_transform.h>
#include <physical_layouts.dtsi>

/ {{
    model = "dboard_alice15_v3";
    compatible = "dboard,alice15-v3";

    chosen {{
        zephyr,code-partition = &code_partition;
        zephyr,sram = &sram0;
        zephyr,flash = &flash0;
        zmk,kscan = &kscan0;
        zmk,physical-layout = &physical_layout0;
        zmk,battery = &vbatt;
    }};

    vbatt: vbatt {{
        compatible = "zmk,battery-voltage-divider";
        io-channels = <&adc 0>; /* P0.02 / AIN0 (MDBT50Q pad 11) */
        output-ohms = <2000000>;
        full-ohms = <3000000>; /* 1.0 MOhm + 2.0 MOhm Basic-part divider */
    }};

    leds {{
        compatible = "gpio-leds";
        status_led: led_0 {{
            gpios = <&gpio1 0 GPIO_ACTIVE_HIGH>; /* P1.00 (MDBT50Q pad 47) */
            label = "Logo Status LED";
        }};
    }};

    kscan0: kscan {{
        compatible = "zmk,kscan-gpio-matrix";
        diode-direction = "col2row";
        wakeup-source;

        row-gpios =
{",\n".join(row_gpios)};

        col-gpios =
{",\n".join(col_gpios)};
    }};

    default_transform: keymap_transform_0 {{
        compatible = "zmk,matrix-transform";
        rows = <10>;
        columns = <8>;
        map = <
{chr(10).join(transform_lines)}
        >;
    }};

    physical_layout0: physical_layout_0 {{
        compatible = "zmk,physical-layout";
        display-name = "Alice 15 (65-key)";
        kscan = <&kscan0>;
        transform = <&default_transform>;
        keys =
{",\n".join(phys_lines)};
    }};
}};

&adc {{
    status = "okay";
}};

&gpiote {{
    status = "okay";
}};

&gpio0 {{
    status = "okay";
}};

&gpio1 {{
    status = "okay";
}};

zephyr_udc0: &usbd {{
    status = "okay";
}};

&flash0 {{
    partitions {{
        compatible = "fixed-partitions";
        #address-cells = <1>;
        #size-cells = <1>;

        sd_partition: partition@0 {{
            reg = <0x00000000 0x00026000>;
        }};
        code_partition: partition@26000 {{
            reg = <0x00026000 0x000c6000>;
        }};
        storage_partition: partition@ec000 {{
            reg = <0x000ec000 0x00008000>;
        }};
        boot_partition: partition@f4000 {{
            reg = <0x000f4000 0x0000c000>;
        }};
    }};
}};
"""
    (BOARD_DIR / f"{BOARD_NAME}.dts").write_text(dts, encoding="utf-8")

    # 2. Board Kconfig / defconfig / CMake files
    (BOARD_DIR / "Kconfig.board").write_text(
        f"""config BOARD_DBOARD_ALICE15_V3
    bool "dboard_alice15_v3 (MDBT50Q-1MV2)"
    depends on SOC_NRF52840_QIAA
""",
        encoding="utf-8",
    )

    (BOARD_DIR / "Kconfig.defconfig").write_text(
        """if BOARD_DBOARD_ALICE15_V3

config BOARD
    default "dboard_alice15_v3"

config ZMK_KEYBOARD_NAME
    default "dboard_alice15"

if USB_DEVICE_STACK
config USB_NRFX
    default y
endif

config BT_CTLR
    default BT

endif
""",
        encoding="utf-8",
    )

    (BOARD_DIR / f"{BOARD_NAME}_defconfig").write_text(
        """CONFIG_SOC_SERIES_NRF52X=y
CONFIG_SOC_NRF52840_QIAA=y
CONFIG_BOARD_DBOARD_ALICE15_V3=y

# Enable P0.18 hardware nRESET (SW68 bottom reset button & double-tap UF2 bootloader)
CONFIG_GPIO_AS_PINRESET=y

# Enable DCDC for ultra-low BLE power consumption
CONFIG_BOARD_ENABLE_DCDC=y
CONFIG_BOARD_ENABLE_DCDC_HV=n

# Adafruit nRF52 UF2 Bootloader compatible
CONFIG_BUILD_OUTPUT_UF2=y
CONFIG_MPU_ALLOW_FLASH_WRITE=y
CONFIG_NVS=y
CONFIG_SETTINGS_NVS=y
CONFIG_FLASH=y
CONFIG_FLASH_PAGE_LAYOUT=y
CONFIG_FLASH_MAP=y

# GPIO / USB / BLE / Battery ADC
CONFIG_GPIO=y
CONFIG_ADC=y
CONFIG_USB_DEVICE_STACK=y
CONFIG_ZMK_USB=y
CONFIG_ZMK_BLE=y
CONFIG_ZMK_BATTERY_REPORTING=y
CONFIG_ZMK_SLEEP=y
CONFIG_ZMK_STUDIO=y
""",
        encoding="utf-8",
    )

    (BOARD_DIR / "board.cmake").write_text(
        """board_runner_args(jlink "--device=nrf52840" "--speed=4000")
board_runner_args(openocd "--cmd-pre-init" "source [find target/nrf52.cfg]")
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
include(${ZEPHYR_BASE}/boards/common/openocd.board.cmake)
""",
        encoding="utf-8",
    )

    (BOARD_DIR / "CMakeLists.txt").write_text(
        "# No custom C sources required; board is purely Devicetree-driven.\n",
        encoding="utf-8",
    )

    # 3. Default Keymap (Layer 0: QWERTY Alice + Layer 1: Fn / BLE / ZMK Studio)
    layer0_lines = [
        "                " + " ".join(f"{PHYSICAL_KEY_ORDER[i][1]:10s}" for i in range(s, e))
        for s, e in row_slices
    ]
    layer1_lines = [
        "                " + " ".join(f"{PHYSICAL_KEY_ORDER[i][2]:14s}" for i in range(s, e))
        for s, e in row_slices
    ]

    keymap = f"""/*
 * AUTO-GENERATED FROM spec/dboard_alice15.verified.json
 * Default 65-key Alice keymap with BLE profile switching and ZMK Studio support.
 */

#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
#include <dt-bindings/zmk/bt.h>
#include <dt-bindings/zmk/outputs.h>

/ {{
    keymap {{
        compatible = "zmk,keymap";

        default_layer {{
            display-name = "Base";
            bindings = <
{chr(10).join(layer0_lines)}
            >;
        }};

        fn_layer {{
            display-name = "Fn/BLE";
            bindings = <
{chr(10).join(layer1_lines)}
            >;
        }};
    }};
}};
"""
    (CONFIG_DIR / f"{BOARD_NAME}.keymap").write_text(keymap, encoding="utf-8")

    (CONFIG_DIR / f"{BOARD_NAME}.conf").write_text(
        """# ZMK user configuration for dboard_alice15_v3 (MDBT50Q-1MV2)
CONFIG_ZMK_KEYBOARD_NAME="dboard_alice15"

# Power management (deep sleep after 15 minutes idle)
CONFIG_ZMK_SLEEP=y
CONFIG_ZMK_IDLE_SLEEP_TIMEOUT=900000

# TELEC-compliant BLE TX power (0 dBm nominal; do not exceed certified rating)
CONFIG_BT_CTLR_TX_PWR_0=y

# Enable ZMK Studio for live GUI keymap editing over USB/BLE
CONFIG_ZMK_STUDIO=y
CONFIG_ZMK_STUDIO_LOCKING=n

# Battery reporting
CONFIG_ZMK_BATTERY_REPORTING=y
""",
        encoding="utf-8",
    )

    (CONFIG_DIR / "west.yml").write_text(
        """manifest:
  remotes:
    - name: zmkfirmware
      url-base: https://github.com/zmkfirmware
  projects:
    - name: zmk
      remote: zmkfirmware
      revision: main
      import: app/west.yml
  self:
    path: config
""",
        encoding="utf-8",
    )

    print(
        f"[zmk] Generated {BOARD_DIR.relative_to(ROOT)}/ and {CONFIG_DIR.relative_to(ROOT)}/ "
        f"(65 keys, 10x8 MDBT50Q GPIOs, ZMK Studio physical layout)"
    )


if __name__ == "__main__":
    main()
