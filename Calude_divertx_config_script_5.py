import socket
import json
import os
from tkinter import Tk, filedialog
from colorama import Fore, Back, Style, init
import time

# Initialize colorama
init(autoreset=False)

# ── Visual layer ─────────────────────────────────────────────────────────────
import re as _re
import shutil as _shutil

def _term_width():
    try:
        return _shutil.get_terminal_size((80, 24)).columns
    except Exception:
        return 80

_W     = max(62, min(78, _term_width()))     # total card width (incl. borders)
_INNER = _W - 2                              # printable width between borders

# Palette
_ACCENT = Fore.CYAN
_MUTE   = Fore.WHITE + Style.DIM
_OK     = Fore.GREEN
_WARN   = Fore.YELLOW
_BAD    = Fore.RED

_ANSI = _re.compile(r"\x1b\[[0-9;]*m")
def _vis(s):
    """Visible width of a string, ignoring ANSI colour codes."""
    return len(_ANSI.sub("", s))

def _clear():
    os.system("cls" if os.name == "nt" else "clear")

def _rule(char="─", color=Fore.CYAN):
    print(color + char * _W + Style.RESET_ALL)

# ── framed-card primitives ───────────────────────────────────────────────────
def _edge(left, right, color=_ACCENT):
    print(color + left + "─" * _INNER + right + Style.RESET_ALL)

def _sep(color=_ACCENT):
    print(color + "├" + "─" * _INNER + "┤" + Style.RESET_ALL)

def _row(text="", color=Fore.WHITE, indent=3):
    body = " " * indent + text
    pad  = max(0, _INNER - _vis(body))
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + body + " " * pad + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_center(text="", color=Fore.WHITE):
    left  = max(0, (_INNER - _vis(text)) // 2)
    right = max(0, _INNER - _vis(text) - left)
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + " " * left + text + " " * right + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_split(left_text, right_text, lcolor=Fore.WHITE, rcolor=Fore.WHITE, indent=3):
    gap = max(1, _INNER - indent - _vis(left_text) - _vis(right_text) - 2)
    print(_ACCENT + "│" + Style.RESET_ALL
          + lcolor + " " * indent + left_text + Style.RESET_ALL
          + " " * gap
          + rcolor + right_text + Style.RESET_ALL
          + "  " + _ACCENT + "│" + Style.RESET_ALL)

def _done(msg="Operation complete"):
    """Tidy success line (used outside the framed menu)."""
    print()
    print(_OK + Style.BRIGHT + "  ✓  " + msg + Style.RESET_ALL)

def _pause(msg="Press Enter to return to the menu"):
    """Wait for the user before the screen is cleared and the menu redrawn."""
    print()
    print(_MUTE + "  ↵  " + msg + " …" + Style.RESET_ALL)
    input()

_LOGO = [
    "██████╗ ██╗██╗   ██╗███████╗██████╗ ████████╗   ██╗  ██╗",
    "██╔══██╗██║██║   ██║██╔════╝██╔══██╗╚══██╔══╝   ╚██╗██╔╝",
    "██║  ██║██║██║   ██║█████╗  ██████╔╝   ██║        ╚███╔╝ ",
    "██║  ██║██║╚██╗ ██╔╝██╔══╝  ██╔══██╗   ██║        ██╔██╗ ",
    "██████╔╝██║ ╚████╔╝ ███████╗██║  ██║   ██║       ██╔╝ ██╗",
    "╚═════╝ ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═╝   ╚═╝       ╚═╝  ╚═╝",
]

def _banner():
    _clear()
    _edge("╭", "╮")
    _row_center("")
    if _vis(_LOGO[0]) <= _INNER:
        for ln in _LOGO:
            _row_center(ln, _ACCENT + Style.BRIGHT)
    else:
        _row_center("D I V E R T · X", _ACCENT + Style.BRIGHT)
    _row_center("")
    _row_split("Divert-X Configuration Tool", "v7", _MUTE, _WARN + Style.BRIGHT)
    _row_center("")
    _edge("╰", "╯")

def _section(label, color=_WARN):
    _row("")
    _row(label.upper(), color + Style.BRIGHT, indent=3)

def _print_menu(connected_to=""):
    _banner()
    _edge("╭", "╮")
    if connected_to:
        _row_split("●  Connected", connected_to, _OK + Style.BRIGHT, Fore.WHITE)
    else:
        _row_split("○  Not connected", "—", _BAD + Style.BRIGHT, _MUTE)
    _sep()
    groups = [
        ("Divert-X", _OK, [
            (1, "Set Parameter — Single"),
            (2, "Set Parameters — All"),
            (3, "Check Parameter — Single"),
            (4, "Check Parameters — All"),
            (5, "Health Check"),
        ]),
        ("Divert-X Motor", _ACCENT, [
            (6,  "Set Motor Parameter — Single"),
            (7,  "Set Motor Parameters — All"),
            (8,  "Check Motor Parameter — Single"),
            (9,  "Check Motor Parameters — All"),
            (10, "Motor Health Check"),
        ]),
        ("Conveyor Card", Fore.MAGENTA, [
            (11, "Set Parameter — Single"),
            (12, "Set Parameters — All"),
            (13, "Check Parameter — Single"),
            (14, "Check Parameters — All"),
            (15, "Health Check"),
        ]),
        ("File Operations", _WARN, [
            (16, "Configure Divert-X from Config File"),
            (17, "Configure Motor Parameters from Config File"),
            (18, "Download Divert-X Config  →  JSON"),
            (19, "Download Motor Config  →  JSON"),
        ]),
    ]
    for title, color, items in groups:
        _section(title, color)
        for k, v in items:
            _row(f"{k:>2}  ·  {v}", color, indent=5)
    _sep()
    _row(f"{20:>2}  ·  Exit", _BAD + Style.BRIGHT, indent=5)
    _edge("╰", "╯")

# === Constants ===
SELECTIONS = {
    1: "Divert-X: Set Parameter - Single",
    2: "Divert-X: Set Parameters - All",
    3: "Divert-X: Check Parameter - Single",
    4: "Divert-X: Check Parameters - All",
    5: "Divert-X: Health Check",
    6: "Divert-X: Set Motor Parameter - Single",
    7: "Divert-X: Set Motor Parameters - All",
    8: "Divert-X: Check Motor Parameter - Single",
    9: "Divert-X: Check Motor Parameters - All",
    10: "Divert-X: Motor Health Check",
    11: "Conveyor Card: Set Parameter - Single",
    12: "Conveyor Card: Set Parameters - All",
    13: "Conveyor Card: Check Parameter - Single",
    14: "Conveyor Card: Check Parameters - All",
    15: "Conveyor Card: Health Check",
    16: "Configure Divert-X using Config File",
    17: "Configure Motor Parameters using Config File",
    18: "Download DivertX Config to JSON File",
    19: "Download Motor Config to JSON File",
    20: "Exit"
}

SELECTION_SET_SINGLE_PARAM      = 1
SELECTION_SET_ALL_PARAM         = 2
SELECTION_CHECK_SINGLE_PARAM    = 3
SELECTION_CHECK_ALL_PARAM       = 4
SELECTION_SET_DIVERT_X_HEALTH_CHECK = 5
SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE   = 6
SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL      = 7
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE = 8
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL    = 9
SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK   = 10
SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE   = 11
SELECTION_SET_CONVEYOR_CARD_PARAM_ALL      = 12
SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE = 13
SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL    = 14
SELECTION_CONVEYOR_CARD_HEALTH_CHECK = 15
SELECTION_CONFIGURE_WITH_FILE = 16
SELECTION_CONFIGURE_MOTOR_WITH_FILE = 17
SELECTION_DOWNLOAD_CONFIG           = 18
SELECTION_DOWNLOAD_MOTOR_CONFIG     = 19
SELECTION_EXIT                  = 20

CMD_TYPE_CHECK_CONFIG	        = 0x04
CMD_TYPE_SET_CONFIG		        = 0x08
CMD_TYPE_POP_UP_MOTOR_CONTROL	= 0x09
CMD_TYPE_SET_POP_UP_CONFIG		= 0x0A
CMD_TYPE_CHECK_POP_UP_CONFIG	= 0x0B
CMD_TYPE_HEALTH_CHECK			= 0x0C
CMD_TYPE_OUTPUT_PIN_CHECK		= 0x0D

CMD_TYPE_CHECK_PARAM_RESPONSE	= 0x81

CMD_CAN_IN_OUT_CONFIG                       = 0x01
CMD_TOTE_DEFAULT_OUT_CONFIG                 = 0x02
CMD_WCS_RETRY_COUNTS_CONFIG                 = 0x03
CMD_CONVEYOR_MODE_CONFIG                    = 0x04
CMD_S1_CAN_ID_CONFIG                        = 0x05
CMD_S2_CAN_ID_CONFIG                        = 0x06
CMD_S3_CAN_ID_CONFIG                        = 0x07
CMD_S4_CAN_ID_CONFIG                        = 0x08
CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG    = 0x09
CMD_BARCODE_1_PORT_CONFIG                   = 0x0A
CMD_BARCODE_2_PORT_CONFIG                   = 0x0B
CMD_BARCODE_3_PORT_CONFIG                   = 0x0C
CMD_BARCODE_4_PORT_CONFIG                   = 0x0D
CMD_PARALLEL_TRANSFER_CONFIG                = 0x0E
CMD_TOTE_REJECTION_FLOW_CONFIG              = 0x0F
CMD_URL_CONFIG                              = 0x10
CMD_DIVERT_X_IP_CONFIG                      = 0x11
CMD_DIVERT_X_SUBNET_CONFIG                  = 0x12
CMD_DIVERT_X_GATEWAY_CONFIG                 = 0x13
CMD_DEST_IP_CONFIG                          = 0x14
CMD_DEST_PORT_CONFIG                        = 0x15
CMD_ETH_MASTER_CONFIG                       = 0x16
CMD_RESET_POP_UP                            = 0x17
CMD_S1_CAN_GATEWAY                          = 0x18
CMD_S2_CAN_GATEWAY                          = 0x19
CMD_S3_CAN_GATEWAY                          = 0x1A
CMD_S4_CAN_GATEWAY                          = 0x1B
CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY          = 0x1C
CMD_BARCODE_1_GATEWAY                       = 0x1D
CMD_BARCODE_2_GATEWAY                       = 0x1E
CMD_BARCODE_3_GATEWAY                       = 0x1F
CMD_BARCODE_4_GATEWAY                       = 0x20
CMD_POP_TYPE_CONFIG                         = 0x21
CMD_DEBUG_MODE_CONFIG                       = 0x22
CMD_DEBUG_DEVICE_IP_CONFIG                  = 0x23
CMD_DEBUG_DEVICE_PORT_CONFIG                = 0x24
CMD_S1_REVERSE_CMD                          = 0x25
CMD_S2_REVERSE_CMD                          = 0x26
CMD_S3_REVERSE_CMD                          = 0x27
CMD_S4_REVERSE_CMD                          = 0x28
CMD_S1_SLUG_FREE_DELAY_TIME                 = 0x29
CMD_S2_SLUG_FREE_DELAY_TIME                 = 0x2A
CMD_S3_SLUG_FREE_DELAY_TIME                 = 0x2B
CMD_S4_SLUG_FREE_DELAY_TIME                 = 0x2C
CMD_TOTE_RETRY_TIME                         = 0x2D
CMD_S1_TOTE_CENTRE_TIMEOUT                  = 0x2E
CMD_S2_TOTE_CENTRE_TIMEOUT                  = 0x2F
CMD_S3_TOTE_CENTRE_TIMEOUT                  = 0x30
CMD_S4_TOTE_CENTRE_TIMEOUT                  = 0x31
CMD_STORE_PARAMETER                         = 0x32
CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME  = 0x33
CMD_ETHERNET_LOG_PORT                       = 0x34
CMD_FW_VERSION_CONFIG                       = 0x35
# 0x36 reserved / unused
CMD_SET_MQTT_BROKER_IP                      = 0x37
CMD_ENABLE_TOTE_TRACKING                    = 0x38
CMD_SET_MQTT_BROKER_PORT                    = 0x39
CMD_SET_REQUEST_TOPIC                       = 0x3A
CMD_SET_RESPONSE_TOPIC                      = 0x3B
CMD_SET_SCADA_REQUEST_TOPIC                 = 0x3C
CMD_SET_SCADA_RESPONSE_TOPIC                = 0x3D
CMD_S1_ALT_OUT_DIR_CONFIG                   = 0x3E
CMD_S2_ALT_OUT_DIR_CONFIG                   = 0x3F
CMD_S3_ALT_OUT_DIR_CONFIG                   = 0x40
CMD_S4_ALT_OUT_DIR_CONFIG                   = 0x41
CMD_FORCE_DIV_TIMEOUT_CONFIG                = 0x42
CMD_FORCE_DIV_ENABLE_CONFIG                 = 0x43
CMD_S1_INPUT_RATIO_CONFIG                   = 0x44
CMD_S2_INPUT_RATIO_CONFIG                   = 0x45
CMD_S3_INPUT_RATIO_CONFIG                   = 0x46
CMD_S4_INPUT_RATIO_CONFIG                   = 0x47
CMD_S1_INRATIO_TIMER_CONFIG                 = 0x48
CMD_S2_INRATIO_TIMER_CONFIG                 = 0x49
CMD_S3_INRATIO_TIMER_CONFIG                 = 0x4A
CMD_S4_INRATIO_TIMER_CONFIG                 = 0x4B
CMD_S1_DEVICE_TYPE_CONFIG                   = 0x4C
CMD_S2_DEVICE_TYPE_CONFIG                   = 0x4D
CMD_S3_DEVICE_TYPE_CONFIG                   = 0x4E
CMD_S4_DEVICE_TYPE_CONFIG                   = 0x4F
CMD_POP_CTRL_DEVICE_TYPE_CONFIG             = 0x50   # check only (Pop-Up Ctrl is always AT Card)
CMD_DIVERTX_TAG_CONFIG                      = 0x51   # WES tag (4 ASCII decimal digits, 1-9999)
# --- Output-ratio wheel (Default_Output_Ratio mode) — new in v7 ------------
CMD_S1_OUTPUT_RATIO_CONFIG                  = 0x53   # per-port wheel weight, 0..25
CMD_S2_OUTPUT_RATIO_CONFIG                  = 0x54
CMD_S3_OUTPUT_RATIO_CONFIG                  = 0x55
CMD_S4_OUTPUT_RATIO_CONFIG                  = 0x56

RESP_TYPE_POP_CHECK_RESPONSE	= 0x8A
RESP_TYPE_HEALTH_CHECK			= 0x8B
RESP_TYPE_POP_UP_ERROR_GENERATION	= 0x8C
RESP_POP_UP_ANY_ERROR			= 0x01
RESP_POP_UP_CRATE_JAM_ERROR		= 0x02
CMD_SET_BOOT_MODE				= 0x65
CMD_CHECK_DIVERT_X_ERROR        = 0x01


# === Tri-Motor Variables ===
CMD_MOTOR_RPM					= 0x01
CMD_MOTOR_ACCELERATION			= 0x02
CMD_MOTOR_DECELERATION			= 0x03
CMD_MOTOR_DIRECTION				= 0x04
CMD_TOTAL_CARDS					= 0x05
CMD_CONVEYOR_MODE				= 0x06
CMD_STOP_TIME					= 0x07
CMD_EMPTY_STOP_TIME				= 0x08
CMD_ERROR_DESTINATION_ADDRESS	= 0x09
CMD_UNIQUE_ADDRESS				= 0x0A
CMD_ADDRESSING_MODE				= 0x0B
CMD_RESET_DEVICE				= 0x0C
CMD_MOTOR_OC					= 0x0D
CMD_DEBUG_MODE					= 0x0F
CMD_MOTOR_SUDDEN_STOP			= 0x10
CMD_MOTOR_UV					= 0x11
CMD_MOTOR_OV					= 0x12
CMD_CRATE_JAM_TIME				= 0x13
CMD_MOTOR_TICKS					= 0x14
CMD_MERGE_MODE					= 0x15
CMD_GRAVITY_MODE				= 0x16
CMD_RETRY_TIME					= 0x17
CMD_SLUG_CRATE_JAM_TICKS		= 0x18
CMD_SLUG_NEAR_BOX_TICKS			= 0x19
CMD_BOX_PASS_TIME_THRESHOLD		= 0x1A
CMD_CURRENT_PRINT				= 0x1B
CMD_VOLTAGE_PRINT				= 0x1C
CMD_RPM_PRINT					= 0x1D
CMD_CROSSOVER_MODE				= 0x1E
CMD_REVERSE_MODE				= 0x1F
CMD_SENSOR_MODE					= 0x20
CMD_STORE_PARAMS				= 0x21
CMD_LOG							= 0x22
CMD_MODBUS_MODE					= 0x23
CMD_FW_VERSION					= 0x24

# === Command Types Conveyor Card===
CMD_SET_RPM                         = 0x01
CMD_SET_ACCELERATION                = 0x02
CMD_SET_DECELERATION                = 0x03
CMD_SET_MOTOR_DIRECTION             = 0x04
CMD_SET_TOTAL_CARDS                 = 0x05
CMD_SET_CONVEYOR_MODE               = 0x06
CMD_SET_STOP_TIME                   = 0x07
CMD_SET_EMPTY_STOP_TIME             = 0x08
CMD_SET_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_SET_UNIQUE_ID                   = 0x0A
CMD_SET_ADDRESSING_MODE             = 0x0B
CMD_RESET_DEVICE                    = 0x0C
CMD_SET_MOTOR_ON_TH                 = 0x0D
CMD_SET_MOTOR_OFF_TH                = 0x0E
CMD_SET_DEBUG_MODE                  = 0x0F
CMD_SET_SUDDEN_STOP                 = 0x10
CMD_SET_LOW_VOLTAGE_TH              = 0x11
CMD_SET_HIGH_VOLTAGE_TH             = 0x12
CMD_SET_CRATE_JAM_TIME              = 0x13
CMD_SET_MOTOR_TICKS_TH              = 0x14
CMD_SET_MERGER_MODE                 = 0x15
CMD_SET_GRAVITY_MODE                = 0x16
CMD_SET_CAN_RETRY_TIME              = 0x17
CMD_SET_SLUG_CRATE_JAM_TICKS        = 0x18
CMD_SET_SLUG_NEAR_BOX_TICKS         = 0x19
CMD_SET_BOX_PASS_TIME_TH            = 0x1A
CMD_SET_CURRENT_PRINT               = 0x1B
CMD_SET_VOLTAGE_PRINT               = 0x1C
CMD_SET_RPM_PRINT                   = 0x1D
CMD_SET_CROSSOVER_MODE              = 0x1E
CMD_SET_REVERSE_MODE                = 0x1F
CMD_SET_SENSOR_MODE                 = 0x20
CMD_SET_STORE_PARAMETERS            = 0x21
CMD_SET_LOG_LEVEL                   = 0x22
CMD_SET_MODBUS_MODE                 = 0x23
CMD_SET_BAUDRATE                    = 0x24
CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME = 0x25
CMD_SET_DELAY_SLUG_FREE_TIME        = 0x26
CMD_SET_ERROR_SIGNAL_MODE           = 0x27
CMD_SET_RESET_SIGNAL_MODE           = 0x28
CMD_CAN_ADDRESS_COUNTER             = 0x29

CMD_CHECK_RPM                         = 0x01
CMD_CHECK_ACCELERATION                = 0x02
CMD_CHECK_DECELERATION                = 0x03
CMD_CHECK_MOTOR_DIRECTION             = 0x04
CMD_CHECK_TOTAL_CARDS                 = 0x05
CMD_CHECK_CONVEYOR_MODE               = 0x06
CMD_CHECK_STOP_TIME                   = 0x07
CMD_CHECK_EMPTY_STOP_TIME             = 0x08
CMD_CHECK_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_CHECK_MOTOR_ON_TH                 = 0x0A
CMD_CHECK_MOTOR_OFF_TH                = 0x0B
CMD_CHECK_DEBUG_MODE                  = 0x0C
CMD_CHECK_SUDDEN_STOP                 = 0x0D
CMD_CHECK_LOW_VOLTAGE_TH              = 0x0E
CMD_CHECK_HIGH_VOLTAGE_TH             = 0x0F
CMD_CHECK_CRATE_JAM_TIME              = 0x10
CMD_CHECK_MOTOR_TICKS_TH              = 0x11
CMD_CHECK_MERGER_MODE                 = 0x12
CMD_CHECK_GRAVITY_MODE                = 0x13
CMD_CHECK_CAN_RETRY_TIME              = 0x14
CMD_CHECK_SLUG_CRATE_JAM_TICKS        = 0x15
CMD_CHECK_SLUG_NEAR_BOX_TICKS         = 0x16
CMD_CHECK_BOX_PASS_TIME_TH            = 0x17
CMD_CHECK_CROSSOVER_MODE              = 0x18
CMD_CHECK_REVERSE_MODE                = 0x19
CMD_CHECK_SENSOR_MODE                 = 0x1A
CMD_CHECK_STORE_PARAMETERS            = 0x1B
CMD_CHECK_FIRMWARE_VERSION            = 0x1C
CMD_CHECK_LOG_LEVEL                   = 0x1E
CMD_CHECK_MODBUS_MODE                 = 0x1F
CMD_CHECK_BAUDRATE                    = 0x20
CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME = 0x21
CMD_CHECK_DELAY_SLUG_FREE_TIME        = 0x22
CMD_CHECK_ERROR_SIGNAL_MODE           = 0x23
CMD_CHECK_RESET_SIGNAL_MODE           = 0x24

# === Functions ===

def connect_to_server(ip, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((ip, port))
        print(Fore.GREEN + f"  [✓] Connected to {ip}:{port}" + Style.RESET_ALL)
        return sock
    except Exception as e:
        print(Fore.RED + f"  [✗] Connection error: {e}" + Style.RESET_ALL)
        return None

def send_can_command(sock, command):
    try:
        json_data = json.dumps({"SYSTEM_CODE": command})
        sock.sendall(json_data.encode("utf-8") + b'\n')
    except Exception as e:
        print(Fore.RED + f"[x] Sending error: {e}" + Style.RESET_ALL)

def display_msg_in_out_config(selection_type):
    messages = {
        SELECTION_SET_SINGLE_PARAM: "Set In/Out",
        SELECTION_CHECK_SINGLE_PARAM: "Check In/Out"
    }
    return messages.get(selection_type, "Unknown selection")

def get_validated_input(prompt, valid_range=None, input_type=int):
    while True:
        try:
            value = input_type(input(prompt).strip())
            if valid_range and value not in valid_range:
                print(f"[x] Invalid input! Must be one of {valid_range}.")
                continue
            return value
        except ValueError:
            print("[x] Invalid input! Must be a valid value.")

def get_in_out_params():
    try:
        print("\n[?] Enter In/Out values for S1 to S4 (0: None, 1: Out, 2: In)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_tote_flow_params():
    """
    Prompts the user to enter tote flow values for S1 to S4 and validates the input.
    Firmware Tote_Flow_Default_Config enum (typedefs.h):
        0 = WCS, 1 = Straight, 2 = Left, 3 = Right, 4 = I/O, 5 = Output Ratio.

    Returns:
        list: A list of integers representing the tote flow values for S1 to S4.
        None: If the input is invalid.
    """
    try:
        print("\n[?] Enter tote flow values for S1 to S4")
        print("    (0: WCS, 1: Straight, 2: Left, 3: Right, 4: I/O, 5: Output Ratio)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2, 3, 4, 5]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_network_params():
    try:
        ip_address = input("Enter: ").strip()
        ip_parts = ip_address.split(".")
        if len(ip_parts) == 4:
            ip_parts = [int(part) for part in ip_parts]
            if all(0 <= part <= 255 for part in ip_parts):
                return ip_parts
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None
    except ValueError:
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None

def get_ethernet_retry_time_param():
    try:
        print("\n[?] Enter value for ethernet retry count:")
        retry_time = int(input("Enter ethernet retry count: ").strip())
        return retry_time
    except ValueError:
        print("[x] Invalid input! Must be a valid integer.")
        return None

def get_parallel_transfer_params():
    try:
        print("\n[?] Enter parallel transfer values for S1 to S4 (0: Disable, 1: Enable)")
        params = []
        for i in range(4):
            while True:
                try:
                    value = int(input(f"S{i+1}: ").strip())
                    if value in [0, 1]:
                        params.append(value)
                        break
                    else:
                        print("[x] Invalid input! Must be 0 (Disable) or 1 (Enable).")
                except ValueError:
                    print("[x] Invalid input! Must be an integer.")
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type):
    prefix = f"{conveyor_side:02X}{card_id:02X}{decesion_type:02X}{cmd_type:02X}"

    if (decesion_type == CMD_TYPE_CHECK_POP_UP_CONFIG) or (decesion_type == CMD_TYPE_CHECK_CONFIG) or (decesion_type == CMD_TYPE_HEALTH_CHECK):
        return prefix
    else:
        try:
            if isinstance(param, list):
                if not param:
                    print("[x] Error: Parameter list is empty.")
                    return None
                param = [int(val) for val in param]
                special_cmd_types = {
                    CMD_CAN_IN_OUT_CONFIG,
                    CMD_TOTE_DEFAULT_OUT_CONFIG,
                    CMD_PARALLEL_TRANSFER_CONFIG,
                    CMD_TOTE_REJECTION_FLOW_CONFIG,
                }
                if cmd_type in special_cmd_types:
                    return f"{prefix}{''.join(f'{val:01X}' for val in param)}"
                else:
                    return f"{prefix}{''.join(f'{val:02X}' for val in param)}"
            elif isinstance(param, str):
                return f"{prefix}{param}"
            else:
                param = int(param)
                if (decesion_type == CMD_TYPE_SET_CONFIG and (conveyor_side >=1 and conveyor_side <= 4)):
                    special_cmd_types = {
                        CMD_SET_MOTOR_DIRECTION, CMD_SET_TOTAL_CARDS, CMD_SET_CONVEYOR_MODE,
                        CMD_SET_ERROR_DESTINATION_ADDRESS, CMD_SET_UNIQUE_ID, CMD_SET_ADDRESSING_MODE,
                        CMD_RESET_DEVICE, CMD_SET_MERGER_MODE, CMD_SET_GRAVITY_MODE,
                        CMD_SET_SLUG_NEAR_BOX_TICKS, CMD_SET_CURRENT_PRINT, CMD_SET_VOLTAGE_PRINT,
                        CMD_SET_RPM_PRINT, CMD_SET_CROSSOVER_MODE, CMD_SET_REVERSE_MODE,
                        CMD_SET_SENSOR_MODE, CMD_SET_STORE_PARAMETERS, CMD_SET_LOG_LEVEL,
                        CMD_SET_MODBUS_MODE, CMD_SET_BAUDRATE, CMD_SET_ERROR_SIGNAL_MODE,
                        CMD_SET_RESET_SIGNAL_MODE, CMD_CAN_ADDRESS_COUNTER,
                    }
                    if cmd_type in special_cmd_types:
                        return f"{prefix}{param:02X}"
                    else:
                        return f"{prefix}{param:04X}"
                else:
                    return f"{prefix}{param:04X}"
        except ValueError:
            print("[x] Error: param contains non-integer or invalid values.")
            return None

def parse_system_code(system_code):
    if len(system_code) < 12:
        print("[x] SYSTEM_CODE is too short to parse.")
        return

    prefix = system_code[0:4]
    conveyor_side = int(system_code[0:2], 16)
    response_type = system_code[4:6].upper()
    command_type = str(int(system_code[6:8].upper(), 16))
    additional_data = system_code[8:]

    if response_type == f"{RESP_TYPE_POP_CHECK_RESPONSE:02X}":
        command_types = {
            "1": "In/Out", "2": "Tote Flow", "3": "Ethernet Retry Count", "4": "Conveyor Mode",
            "5": "S1 CAN ID", "6": "S2 CAN ID", "7": "S3 CAN ID", "8": "S4 CAN ID",
            "9": "Divert-X Motor Control CAN ID",
            "10": "Barcode 1 Port", "11": "Barcode 2 Port", "12": "Barcode 3 Port", "13": "Barcode 4 Port",
            "14": "Parallel Transfer", "15": "Tote Rejection Flow", "16": "URL",
            "17": "Divert-X IP", "18": "Divert-X Subnet", "19": "Divert-X Gateway",
            "20": "Destination IP", "21": "Destination Port", "22": "Ethernet Master",
            "23": "Reset Pop-Up",
            "24": "S1 CAN Gateway", "25": "S2 CAN Gateway", "26": "S3 CAN Gateway", "27": "S4 CAN Gateway",
            "28": "Divert-X Motor Control Gateway",
            "29": "Barcode 1 Gateway", "30": "Barcode 2 Gateway", "31": "Barcode 3 Gateway", "32": "Barcode 4 Gateway",
            "33": "Pop-Up Type", "34": "Debug Mode", "35": "Debug Device IP", "36": "Debug Device Port",
            "37": "S1 Reverse Command", "38": "S2 Reverse Command", "39": "S3 Reverse Command", "40": "S4 Reverse Command",
            "41": "S1 Slug Free Delay Time", "42": "S2 Slug Free Delay Time",
            "43": "S3 Slug Free Delay Time", "44": "S4 Slug Free Delay Time",
            "45": "Tote Retry Time",
            "46": "S1 Tote Centre Timeout", "47": "S2 Tote Centre Timeout",
            "48": "S3 Tote Centre Timeout", "49": "S4 Tote Centre Timeout",
            "50": "Store Parameter", "51": "PLC Load Presence Feedback Update Time",
            "55": "Set MQTT Broker IP", "56": "Enable Tote Tracking", "57": "Set MQTT Broker Port",
            "58": "Set Request Topic", "59": "Set Response Topic",
            "52": "Ethernet Log Port", "53": "Firmware Version",
            "60": "SCADA Request Topic", "61": "SCADA Response Topic",
            "62": "S1 Alt Out Direction", "63": "S2 Alt Out Direction",
            "64": "S3 Alt Out Direction", "65": "S4 Alt Out Direction",
            "66": "Force Diversion Timeout", "67": "Force Diversion Enable",
            "68": "S1 Input Ratio", "69": "S2 Input Ratio", "70": "S3 Input Ratio", "71": "S4 Input Ratio",
            "72": "S1 In-Ratio Timer", "73": "S2 In-Ratio Timer", "74": "S3 In-Ratio Timer", "75": "S4 In-Ratio Timer",
            "76": "S1 Device Type", "77": "S2 Device Type", "78": "S3 Device Type", "79": "S4 Device Type",
            "80": "Pop-Up Control Device Type",
            "81": "Divert-X Tag Number",
            # 0x53-0x56 = 83..86 — Output-ratio wheel (Default_Output_Ratio mode)
            "83": "S1 Output Ratio", "84": "S2 Output Ratio",
            "85": "S3 Output Ratio", "86": "S4 Output Ratio",
        }

        if command_type == "1":  # In/Out
            config_map = {"0": "None", "1": "Out", "2": "In"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {config_map.get(char, 'Unknown')}")
        elif command_type == "2":  # Tote Flow  — includes 5 = Output Ratio
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "3":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "4":
            mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["5", "6", "7", "8", "9"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["10", "11", "12", "13"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "14":
            transfer_map = {"0": "Disable", "1": "Enable"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {transfer_map.get(char, 'Unknown')}")
        elif command_type == "15":  # Tote Rejection Flow
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "16":
            url_clean = "".join(ch for ch in additional_data if 32 <= ord(ch) < 127)
            print(f"URL: {url_clean if url_clean else '(not set)'}")
        elif command_type in ["17", "18", "19", "20", "35"]:
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "21":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "22":
            master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
            print(f"{command_types.get(command_type, 'Unknown')}: {master_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["24", "25", "26", "27"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["28", "29", "30", "31", "32"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type == "33":
            popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
            print(f"{command_types.get(command_type, 'Unknown')}: {popup_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "34":
            debug_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {debug_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "36":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["37", "38", "39", "40"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["41", "42", "43", "44"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "45":
            print(f"Tote Retry Time: {int(additional_data, 16)} ms")
        elif command_type in ["46", "47", "48", "49"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "50":
            print(f"{command_types.get(command_type, 'Unknown')}: {'Stored' if additional_data == '01' else 'Not Stored'}")
        elif command_type == "51":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "55":
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "56":
            tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {tracking_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "57":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "58":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "59":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "52":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "53":
            fw_val = int(additional_data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            fw_char = ""
            if len(additional_data) >= 8:
                try:
                    fw_char = " - " + bytes.fromhex(additional_data[4:8]).decode('ascii', errors='ignore').rstrip('\x00')
                except Exception:
                    pass
            print(f"{command_types.get(command_type, 'Unknown')}: {major}.{minor:02d}{fw_char}")
        elif command_type == "60":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "61":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["62", "63", "64", "65"]:
            dir_map = {"0": "None", "1": "S1", "2": "S2", "3": "S3", "4": "S4"}
            idx = int(command_type) - 61
            raw_val = int(additional_data, 16)
            print(f"{command_types.get(command_type, 'Unknown')} S{idx}: {dir_map.get(str(raw_val), str(raw_val))}")
        elif command_type == "66":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "67":
            enable_map = {"0": "Disable", "1": "Enable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {enable_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["68", "69", "70", "71"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["72", "73", "74", "75"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type in ["76", "77", "78", "79", "80"]:
            device_map = {"0": "None", "1": "AT Card", "2": "RollX"}
            print(f"{command_types.get(command_type, 'Unknown')}: {device_map.get(str(int(additional_data, 16)), str(int(additional_data, 16)))}")
        elif command_type == "81":
            try:
                print(f"{command_types.get(command_type, 'Unknown')}: {int(str(additional_data).strip())}")
            except Exception:
                print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["83", "84", "85", "86"]:  # S1-S4 Output Ratio (0..MAX_OUTPUT_RATIO)
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        else:
            print(f"[x] Unknown command type: {command_type}")
    elif response_type == f"{CMD_TYPE_CHECK_PARAM_RESPONSE:02X}":
        if (conveyor_side == 5):
            command_types = {
                str(CMD_MOTOR_RPM): "Motor RPM",
                str(CMD_MOTOR_ACCELERATION): "Acceleration",
                str(CMD_MOTOR_DECELERATION): "Deceleration",
                str(CMD_STOP_TIME): "Stop Time",
                str(CMD_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_MOTOR_OC): "Motor Overcurrent",
                str(CMD_MOTOR_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_MOTOR_UV): "Motor Undervoltage",
                str(CMD_MOTOR_OV): "Motor Overvoltage",
                str(CMD_MOTOR_TICKS): "Motor Ticks",
                str(CMD_STORE_PARAMS): "Store Parameters",
            }
            if command_type in command_types:
                print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
        else:
            command_types = {
                str(CMD_CHECK_RPM): "Motor RPM", str(CMD_CHECK_ACCELERATION): "Acceleration",
                str(CMD_CHECK_DECELERATION): "Deceleration", str(CMD_CHECK_MOTOR_DIRECTION): "Motor Direction",
                str(CMD_CHECK_TOTAL_CARDS): "Total Cards", str(CMD_CHECK_CONVEYOR_MODE): "Conveyor Mode",
                str(CMD_CHECK_STOP_TIME): "Stop Time", str(CMD_CHECK_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS): "Error Destination Address",
                str(CMD_CHECK_MOTOR_ON_TH): "Motor Overcurrent",
                str(CMD_CHECK_DEBUG_MODE): "Debug Mode", str(CMD_CHECK_MERGER_MODE): "Merger Mode",
                str(CMD_CHECK_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_CHECK_LOW_VOLTAGE_TH): "Motor Undervoltage",
                str(CMD_CHECK_HIGH_VOLTAGE_TH): "Motor Overvoltage",
                str(CMD_CHECK_CRATE_JAM_TIME): "Crate Jam Time",
                str(CMD_CHECK_SENSOR_MODE): "Sensor Mode",
                str(CMD_CHECK_STORE_PARAMETERS): "Store Parameters",
                str(CMD_CHECK_FIRMWARE_VERSION): "Firmware Version",
                str(CMD_CHECK_GRAVITY_MODE): "Gravity Mode",
                str(CMD_CHECK_CAN_RETRY_TIME): "Retry Time",
                str(CMD_CHECK_SLUG_CRATE_JAM_TICKS): "Slug Crate Jam Ticks",
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS): "Slug Near Box Ticks",
                str(CMD_CHECK_BOX_PASS_TIME_TH): "Box Pass Time Threshold",
                str(CMD_CHECK_CROSSOVER_MODE): "Crossover Mode",
                str(CMD_CHECK_MOTOR_TICKS_TH): "Motor Ticks",
                str(CMD_CHECK_LOG_LEVEL): "Log Level",
                str(CMD_CHECK_MODBUS_MODE): "Modbus Mode",
                str(CMD_CHECK_BAUDRATE): "Baudrate",
                str(CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME): "PLC Motor Control Stop Time",
                str(CMD_CHECK_DELAY_SLUG_FREE_TIME): "Delay Slug Free Time",
                str(CMD_CHECK_ERROR_SIGNAL_MODE): "Error Signal Mode",
                str(CMD_CHECK_RESET_SIGNAL_MODE): "Reset Signal Mode",
            }
            special_cmd_types = {
                str(CMD_CHECK_MOTOR_DIRECTION), str(CMD_CHECK_TOTAL_CARDS), str(CMD_CHECK_CONVEYOR_MODE),
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS), str(CMD_CHECK_SUDDEN_STOP),
                str(CMD_CHECK_MERGER_MODE), str(CMD_CHECK_GRAVITY_MODE),
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS), str(CMD_CHECK_DEBUG_MODE),
                str(CMD_CHECK_SENSOR_MODE), str(CMD_CHECK_STORE_PARAMETERS),
                str(CMD_CHECK_LOG_LEVEL), str(CMD_CHECK_MODBUS_MODE),
                str(CMD_CHECK_BAUDRATE), str(CMD_CHECK_ERROR_SIGNAL_MODE),
                str(CMD_CHECK_RESET_SIGNAL_MODE), str(CMD_CHECK_LOW_VOLTAGE_TH),
                str(CMD_CHECK_HIGH_VOLTAGE_TH), str(CMD_CHECK_CROSSOVER_MODE),
            }
            if command_type in command_types:
                if command_type in special_cmd_types:
                    if command_type == str(CMD_CHECK_MOTOR_DIRECTION):
                        direction_map = {"0": "Clockwise", "1": "Anti-Clockwise"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {direction_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_CONVEYOR_MODE):
                        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_MERGER_MODE):
                        merger_map = {"0": "Disable", "1": "Enable", "2": "Zippy Mode"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {merger_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_GRAVITY_MODE):
                        gravity_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {gravity_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_SENSOR_MODE):
                        sensor_map = {"0": "Dark", "1": "Light"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {sensor_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif (command_type == str(CMD_CHECK_STORE_PARAMETERS) or command_type == str(CMD_CHECK_LOG_LEVEL) or command_type == str(CMD_CHECK_MODBUS_MODE) or command_type == str(CMD_CHECK_DEBUG_MODE) or command_type == str(CMD_CHECK_SUDDEN_STOP) or command_type == str(CMD_CHECK_CROSSOVER_MODE)):
                        store_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {store_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_BAUDRATE):
                        baudrate_map = {"0": "9600", "1": "115200"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {baudrate_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_ERROR_SIGNAL_MODE):
                        error_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {error_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_RESET_SIGNAL_MODE):
                        reset_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {reset_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    else:
                        print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data[0:2], 16)}")
                else:
                    if (command_type == str(CMD_CHECK_FIRMWARE_VERSION)):
                        firmware_version = int(additional_data[0:2], 16)
                        fw_char = ""
                        if len(additional_data) >= 6:
                            try:
                                fw_char = " - " + bytes.fromhex(additional_data[2:6]).decode('ascii', errors='ignore').rstrip('\x00')
                            except Exception:
                                pass
                        print(f"{command_types.get(command_type, 'Unknown')}: {((firmware_version & 0xFF00)>> 8)}.{(firmware_version & 0x00FF)}{fw_char}")
                    else:
                        print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
    elif response_type == f"{RESP_TYPE_HEALTH_CHECK:02X}":
        health_check_map = {
            "0": "Healthy", "1": "Start Up Tote Error", "2": "Crate Jam Error",
            "3": "Tri Motor Error", "4": "Tote Misaligned Error",
            "5": "Extra Direction Error", "6": "CAN Heartbeat Error",
            "7": "No Direction Error",
        }
        print(f" Divert-X Health Check: {health_check_map.get(str(int(additional_data[0:5], 16)), 'Unknown')}")
    else:
        print(f"[x] Unknown response type: {response_type}")

def get_conveyor_side():
    valid_conveyor_side = [1, 2, 3, 4, 5]
    while True:
        try:
            conveyor_side = int(input(Fore.CYAN + "Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4, 5: Divert-X Motors): " + Style.RESET_ALL))
            if conveyor_side in valid_conveyor_side:
                return conveyor_side
            else:
                print(Fore.RED + f"[x] Invalid conveyor_side! Must be one of {valid_conveyor_side}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def get_motor_type():
    valid_motor_types = [1, 2, 3]
    while True:
        try:
            motor_type = int(input(Fore.CYAN + "Enter Motor Type (1: Roller, 2: Belt, 3: Lifter): " + Style.RESET_ALL))
            if motor_type in valid_motor_types:
                return motor_type
            else:
                print(Fore.RED + f"[x] Invalid motor type! Must be one of {valid_motor_types}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def load_configuration_file():
    """Open file dialog to select and load a configuration file."""
    try:
        root = Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        file_path = None
        try:
            file_path = filedialog.askopenfilename(
                title="Select Configuration File",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
        finally:
            root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected." + Style.RESET_ALL)
            return None
        try:
            with open(file_path, 'r') as f:
                config = json.load(f)
            print(Fore.BLUE + f"[✓] Configuration file '{os.path.basename(file_path)}' loaded successfully!" + Style.RESET_ALL)
            return config
        except json.JSONDecodeError:
            print(Fore.RED + f"[x] Error: Invalid JSON in file '{os.path.basename(file_path)}'" + Style.RESET_ALL)
            return None
        except Exception as e:
            print(Fore.RED + f"[x] Error reading file: {str(e)}" + Style.RESET_ALL)
            return None
    except Exception as e:
        print(Fore.RED + f"[x] Error: {str(e)}" + Style.RESET_ALL)
        return None

def format_config_value(value, indent=2):
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = []
        for k, v in value.items():
            if isinstance(v, dict):
                formatted_value = format_config_value(v, indent + 2)
                lines.append(f"{k}:{formatted_value}")
            else:
                lines.append(f"{k}: {v}")
        return '\n' + ' ' * indent + ('\n' + ' ' * indent).join(lines)
    return str(value)

def to_hex_str(val, length=4):
    return format(val, '0{}X'.format(length)).upper()

def apply_config(sock, config):
    """
    Apply configuration from a dictionary to the device.
    """
    if not config:
        print(Fore.RED + "[x] No configuration provided to apply." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Configuration ===" + Style.RESET_ALL + "\n")

    sections = [
        ('In/Out Configuration', [('InOut', '')]),
        ('Tote Flow', [('ToteFlow', '')]),
        ('Network Settings', [
            ('EthernetRetryCount', ''),
            ('DivertX', 'DivertX'),
            ('Destination', 'Destination'),
            ('EthernetMaster', '')
        ]),
        ('Conveyor Settings', [
            ('ConveyorMode', ''),
            ('PopUpType', ''),
            ('StoreParameter', '')
        ]),
        ('CAN Configuration', [
            ('CAN_ID', 'CAN IDs'),
            ('CANGateways', 'Gateways')
        ]),
        ('Barcode Settings', [('BarcodePorts', 'Ports')]),
        ('Transfer Settings', [
            ('ParallelTransfer', 'Parallel Transfer'),
            ('ToteRejectionFlow', 'Tote Rejection Flow')
        ]),
        ('Timing Settings', [
            ('SlugFreeDelayTime', 'Slug Free Delay Time'),
            ('ToteRetryTime', 'Tote Retry Time'),
            ('ToteCentreTimeout', 'Tote Centre Timeout'),
            ('PLCLoadPresenceFeedbackUpdateTime', 'PLC Load Presence Feedback Update Time')
        ]),
        ('Debug Settings', [('Debug', '')]),
        ('Reverse Commands', [('ReverseCommand', '')]),
        ('Multi-Lane / Device', [
            ('InputRatio', 'Input Ratio'),
            ('InRatioTimer', 'In-Ratio Timer (ms)'),
            ('OutputRatio', 'Output Ratio (Default_Output_Ratio wheel weight)'),
            ('DeviceType', 'Device Type'),
            ('DivertXTag', ''),
            ('EthernetLogPort', '')
        ])
    ]

    for section_name, section_items in sections:
        print(Fore.YELLOW + section_name + ":" + Style.RESET_ALL)
        section_has_content = False
        for key, display_name in section_items:
            if key in config:
                value = config[key]
                if value is not None:
                    section_has_content = True
                    if isinstance(value, dict):
                        if display_name:
                            print(f"  {display_name}:")
                            indent = '    '
                        else:
                            indent = '  '
                        for k, v in value.items():
                            print(f"{indent}{k}: {v}")
                    else:
                        print(f"  {key}: {value}")
        if section_has_content:
            print()

    if 'URLCheck' in config and 'Error' in config['URLCheck']:
        print(Fore.RED + "Note: URL Check Error - " + str(config['URLCheck']['Error']) + Style.RESET_ALL + "\n")

    while True:
        confirm = input(Fore.CYAN + "Do you want to apply this configuration? (yes/no): " + Style.RESET_ALL).strip().lower()
        if confirm in ['y', 'yes']:
            break
        elif confirm in ['n', 'no']:
            print(Fore.YELLOW + "[!] Configuration application cancelled." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending configuration commands..." + Style.RESET_ALL)

    # --- Store Parameter ENABLE (unlock EEPROM writes) ---
    cmd_store_enable = "00000A320001"
    print(Fore.MAGENTA + f"[CMD]  {cmd_store_enable} (Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
    send_can_command(sock, cmd_store_enable)
    time.sleep(0.3)

    # --- InOut ---
    inout_map = {'NONE': '0', 'OUT': '1', 'IN': '2'}
    inout = config.get('InOut', {})
    s1 = inout_map.get(str(inout.get('S1', 'None')).upper(), '0')
    s2 = inout_map.get(str(inout.get('S2', 'None')).upper(), '0')
    s3 = inout_map.get(str(inout.get('S3', 'None')).upper(), '0')
    s4 = inout_map.get(str(inout.get('S4', 'None')).upper(), '0')
    cmd_inout = f"00000A01{s1}{s2}{s3}{s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_inout} (InOut S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_inout)
    time.sleep(0.2)

    # --- ToteFlow (accepts 5 = Output Ratio) ---
    tote_flow_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    tote_flow = config.get('ToteFlow', {})
    tf_s1 = tote_flow_map.get(str(tote_flow.get('S1', 'WCS')).upper(), '0')
    tf_s2 = tote_flow_map.get(str(tote_flow.get('S2', 'WCS')).upper(), '0')
    tf_s3 = tote_flow_map.get(str(tote_flow.get('S3', 'WCS')).upper(), '0')
    tf_s4 = tote_flow_map.get(str(tote_flow.get('S4', 'WCS')).upper(), '0')
    cmd_tote_flow = f"00000A02{tf_s1}{tf_s2}{tf_s3}{tf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_tote_flow} (Tote Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_tote_flow)
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    eth_retry_count = int(config.get('EthernetRetryCount', 1))
    if not (1 <= eth_retry_count <= 255):
        print(Fore.YELLOW + f"[!] Invalid EthernetRetryCount '{eth_retry_count}', defaulting to 1." + Style.RESET_ALL)
        eth_retry_count = 1
    cmd_eth_retry = f"00000A03{eth_retry_count:04X}"
    print(Fore.BLUE + f"[CMD]  {cmd_eth_retry} (Ethernet Retry Count)" + Style.RESET_ALL)
    send_can_command(sock, cmd_eth_retry)
    time.sleep(0.2)

    # --- ConveyorMode ---
    conveyor_mode_map = {'SINGULATED': '1', 'SLUG': '2', 'DISABLE': '3'}
    conveyor_mode_value = str(config.get('ConveyorMode', 'Singulated')).upper()
    conveyor_mode_digit = conveyor_mode_map.get(conveyor_mode_value, '1')
    cmd_conveyor_mode = f"00000A04{conveyor_mode_digit.zfill(4)}"
    print(Fore.BLUE + f"[CMD]  {cmd_conveyor_mode} (Conveyor Mode: {conveyor_mode_value})" + Style.RESET_ALL)
    send_can_command(sock, cmd_conveyor_mode)
    time.sleep(0.2)

    # --- CAN IDs ---
    can_id_config = config.get('CAN_ID', {})
    can_id_cmds = [
        ('S1', '00000A05', 'Belt Clockwise'),
        ('S2', '00000A06', 'Roller Clockwise'),
        ('S3', '00000A07', 'Belt Anticlockwise'),
        ('S4', '00000A08', 'Roller Anticlockwise'),
        ('DivertXMotorControl', '00000A09', 'Motor Control'),
    ]
    for key, opcode, desc in can_id_cmds:
        can_id = int(can_id_config.get(key, 0))
        if not (1 <= can_id <= 255):
            print(Fore.YELLOW + f"[!] Invalid CAN ID for {desc} ({key}): '{can_id}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{can_id:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- BarcodePorts ---
    barcode_ports = config.get('BarcodePorts', {})
    barcode_cmds = [
        ('Barcode1', '00000A0A', 'Barcode Scanner 1'),
        ('Barcode2', '00000A0B', 'Barcode Scanner 2'),
        ('Barcode3', '00000A0C', 'Barcode Scanner 3'),
        ('Barcode4', '00000A0D', 'Barcode Scanner 4'),
    ]
    for key, opcode, desc in barcode_cmds:
        port_val = barcode_ports.get(key)
        if port_val is None:
            print(Fore.YELLOW + f"[!] No port value for {desc} ({key}), skipping." + Style.RESET_ALL)
            continue
        try:
            port_digit = int(port_val)
        except Exception:
            print(Fore.YELLOW + f"[!] Invalid port value for {desc} ({key}): '{port_val}', skipping." + Style.RESET_ALL)
            continue
        if not (1 <= port_digit <= 4):
            print(Fore.YELLOW + f"[!] Port value for {desc} ({key}) out of range: '{port_digit}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{port_digit:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ParallelTransfer ---
    parallel_transfer = config.get('ParallelTransfer', {})
    pt_map = {'ENABLE': '1', 'DISABLE': '0'}
    pt_s1 = pt_map.get(str(parallel_transfer.get('S1', 'Disable')).upper(), '0')
    pt_s2 = pt_map.get(str(parallel_transfer.get('S2', 'Disable')).upper(), '0')
    pt_s3 = pt_map.get(str(parallel_transfer.get('S3', 'Disable')).upper(), '0')
    pt_s4 = pt_map.get(str(parallel_transfer.get('S4', 'Disable')).upper(), '0')
    cmd_parallel_transfer = f"00000A0E{pt_s1}{pt_s2}{pt_s3}{pt_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_parallel_transfer} (Parallel Transfer S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_parallel_transfer)
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts 5 = Output Ratio same as ToteFlow) ---
    tote_rejection_flow = config.get('ToteRejectionFlow', {})
    trf_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    trf_s1 = trf_map.get(str(tote_rejection_flow.get('S1', 'WCS')).upper(), '0')
    trf_s2 = trf_map.get(str(tote_rejection_flow.get('S2', 'WCS')).upper(), '0')
    trf_s3 = trf_map.get(str(tote_rejection_flow.get('S3', 'WCS')).upper(), '0')
    trf_s4 = trf_map.get(str(tote_rejection_flow.get('S4', 'WCS')).upper(), '0')
    cmd_trf = f"00000A0F{trf_s1}{trf_s2}{trf_s3}{trf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_trf} (Tote Rejection Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_trf)
    time.sleep(0.2)

    # --- DivertX IP ---
    mb_ip = config.get('DivertX', {}).get('IP')
    if mb_ip:
        try:
            ip_parts = [int(part) for part in mb_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mbip = f"00000A11{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mbip} (DivertX IP {mb_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mbip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.IP value: '{mb_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.IP: '{mb_ip}', skipping." + Style.RESET_ALL)

    # --- DivertX Subnet ---
    subnet_mask = config.get('DivertX', {}).get('Subnet')
    if subnet_mask:
        try:
            subnet_parts = [int(part) for part in subnet_mask.strip().split('.')]
            if len(subnet_parts) == 4 and all(0 <= p <= 255 for p in subnet_parts):
                hex_subnet = ''.join(f'{p:02x}' for p in subnet_parts)
                cmd_subnet = f"00000A12{hex_subnet}"
                print(Fore.BLUE + f"[CMD]  {cmd_subnet} (Subnet Mask {subnet_mask})" + Style.RESET_ALL)
                send_can_command(sock, cmd_subnet)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Subnet value: '{subnet_mask}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Subnet: '{subnet_mask}', skipping." + Style.RESET_ALL)

    # --- DivertX Gateway ---
    gateway = config.get('DivertX', {}).get('Gateway')
    if gateway:
        try:
            gateway_parts = [int(part) for part in gateway.strip().split('.')]
            if len(gateway_parts) == 4 and all(0 <= p <= 255 for p in gateway_parts):
                hex_gateway = ''.join(f'{p:02x}' for p in gateway_parts)
                cmd_gateway = f"00000A13{hex_gateway}"
                print(Fore.BLUE + f"[CMD]  {cmd_gateway} (Gateway {gateway})" + Style.RESET_ALL)
                send_can_command(sock, cmd_gateway)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Gateway value: '{gateway}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Gateway: '{gateway}', skipping." + Style.RESET_ALL)

    # --- Destination IP ---
    dest_ip = config.get('Destination', {}).get('IP')
    if dest_ip:
        try:
            dest_ip_parts = [int(part) for part in dest_ip.strip().split('.')]
            if len(dest_ip_parts) == 4 and all(0 <= p <= 255 for p in dest_ip_parts):
                hex_dest_ip = ''.join(f'{p:02x}' for p in dest_ip_parts)
                cmd_dest_ip = f"00000A14{hex_dest_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_ip} (Destination IP {dest_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.IP value: '{dest_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.IP: '{dest_ip}', skipping." + Style.RESET_ALL)

    # --- Destination Port ---
    dest_port = config.get('Destination', {}).get('Port')
    if dest_port is not None:
        try:
            port_int = int(dest_port)
            if 0 <= port_int <= 65535:
                cmd_dest_port = f"00000A15{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_port} (Destination Port {dest_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.Port value: '{dest_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.Port: '{dest_port}', skipping." + Style.RESET_ALL)

    # --- EthernetMaster ---
    eth_master = config.get('EthernetMaster')
    if eth_master is not None:
        master_map = {'NO MASTER': '0', 'WCS': '1', 'PLC': '2'}
        master_digit = master_map.get(str(eth_master).upper(), '0')
        cmd_eth_master = f"00000A16{master_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_eth_master} (Ethernet Master: {eth_master})" + Style.RESET_ALL)
        send_can_command(sock, cmd_eth_master)
        time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = config.get('CANGateways', {})
    gateway_map = {'ENABLE': '1', 'DISABLE': '0'}
    gateway_cmds = [
        ('S2', '00000A18', 'Roller Clockwise'),
        ('S4', '00000A19', 'Roller Anticlockwise'),
        ('S1', '00000A1A', 'Belt Clockwise'),
        ('S3', '00000A1B', 'Belt Anticlockwise'),
        ('DivertXMotorControl', '00000A1C', 'Pop CAN'),
        ('Barcode1', '00000A1D', 'Barcode-1'),
        ('Barcode2', '00000A1E', 'Barcode-2'),
        ('Barcode3', '00000A1F', 'Barcode-3'),
        ('Barcode4', '00000A20', 'Barcode-4'),
    ]
    for key, opcode, desc in gateway_cmds:
        val = gateway_map.get(str(can_gateways.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Gateway {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- PopUpType ---
    pop_type_map = {'NINETY DEGREE': '1', 'DIVERTER LEFT': '2', 'DIVERTER RIGHT': '3', 'GATEWAY': '4'}
    pop_type_val = str(config.get('PopUpType', '')).strip()
    pop_type_digit = pop_type_map.get(pop_type_val.upper())
    if pop_type_digit:
        cmd_pop_type = f"00000A21{'000' + pop_type_digit}"
        print(Fore.BLUE + f"[CMD]  {cmd_pop_type} (PopUpType: {pop_type_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd_pop_type)
        time.sleep(0.2)
    elif pop_type_val:
        print(Fore.YELLOW + f"[!] Invalid PopUpType value: '{pop_type_val}', skipping." + Style.RESET_ALL)

    # --- Debug Mode ---
    debug_mode = config.get('Debug', {}).get('Mode')
    if debug_mode is not None:
        debug_mode_map = {'DISABLE': '0', 'UART': '1', 'ETHERNET': '3'}
        debug_digit = debug_mode_map.get(str(debug_mode).upper(), '0')
        cmd_debug_mode = f"00000A22{debug_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_debug_mode} (Debug Mode: {debug_mode})" + Style.RESET_ALL)
        send_can_command(sock, cmd_debug_mode)
        time.sleep(0.2)

    # --- Debug Device IP ---
    debug_ip = config.get('Debug', {}).get('DeviceIP')
    if debug_ip:
        try:
            debug_ip_parts = [int(part) for part in debug_ip.strip().split('.')]
            if len(debug_ip_parts) == 4 and all(0 <= p <= 255 for p in debug_ip_parts):
                hex_debug_ip = ''.join(f'{p:02x}' for p in debug_ip_parts)
                cmd_debug_ip = f"00000A23{hex_debug_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_ip} (Debug Device IP {debug_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DeviceIP value: '{debug_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DeviceIP: '{debug_ip}', skipping." + Style.RESET_ALL)

    # --- Debug Device Port ---
    debug_port = config.get('Debug', {}).get('DevicePort')
    if debug_port is not None:
        try:
            debug_port_int = int(debug_port)
            if 0 <= debug_port_int <= 65535:
                cmd_debug_port = f"00000A24{debug_port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_port} (Debug Device Port {debug_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DevicePort value: '{debug_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DevicePort: '{debug_port}', skipping." + Style.RESET_ALL)

    # --- ReverseCommand ---
    reverse_cmds = [
        ('S2', '00000A25', 'Roller Clockwise'),
        ('S4', '00000A26', 'Roller Anticlockwise'),
        ('S1', '00000A27', 'Belt Clockwise'),
        ('S3', '00000A28', 'Belt Anticlockwise'),
    ]
    reverse_map = {'ENABLE': '1', 'DISABLE': '0'}
    reverse_config = config.get('ReverseCommand', {})
    for key, opcode, desc in reverse_cmds:
        val = reverse_map.get(str(reverse_config.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Reverse {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.5)

    # --- SlugFreeDelayTime ---
    slug_delay_cmds = [
        ('S2', '00000A29', 'Roller Clockwise'),
        ('S4', '00000A2A', 'Roller Anticlockwise'),
        ('S1', '00000A2B', 'Belt Clockwise'),
        ('S3', '00000A2C', 'Belt Anticlockwise'),
    ]
    slug_delay_config = config.get('SlugFreeDelayTime', {})
    for key, opcode, desc in slug_delay_cmds:
        raw_val = str(slug_delay_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Slug Free Delay {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] SlugFreeDelayTime for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing SlugFreeDelayTime for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- ToteRetryTime ---
    tote_retry_raw = str(config.get('ToteRetryTime', '0 ms')).strip().lower()
    try:
        tote_retry_ms = int(tote_retry_raw.replace('ms', '').strip())
        if 0 <= tote_retry_ms <= 65535:
            cmd_tote_retry = f"00000A2D{tote_retry_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_tote_retry} (Tote Retry Time: {tote_retry_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_tote_retry)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ToteRetryTime out of range: '{tote_retry_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing ToteRetryTime: '{tote_retry_raw}', skipping." + Style.RESET_ALL)

    # --- ToteCentreTimeout ---
    tote_centre_cmds = [
        ('S2', '00000A2E', 'Roller Clockwise'),
        ('S4', '00000A2F', 'Roller Anticlockwise'),
        ('S1', '00000A30', 'Belt Clockwise'),
        ('S3', '00000A31', 'Belt Anticlockwise'),
    ]
    tote_centre_config = config.get('ToteCentreTimeout', {})
    for key, opcode, desc in tote_centre_cmds:
        raw_val = str(tote_centre_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Tote Centre Timeout {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] ToteCentreTimeout for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteCentreTimeout for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    plc_raw = str(config.get('PLCLoadPresenceFeedbackUpdateTime', '0 ms')).strip().lower()
    try:
        plc_ms = int(plc_raw.replace('ms', '').strip())
        if 0 <= plc_ms <= 65535:
            cmd_plc = f"00000A33{plc_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_plc} (PLC Load Presence Feedback Update Time: {plc_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_plc)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] PLCLoadPresenceFeedbackUpdateTime out of range: '{plc_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing PLCLoadPresenceFeedbackUpdateTime: '{plc_raw}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker IP ---
    mqtt_broker_ip = config.get('MQTTBroker', {}).get('IP')
    if mqtt_broker_ip:
        try:
            ip_parts = [int(part) for part in mqtt_broker_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mqtt_ip = f"00000A37{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_ip} (MQTT Broker IP {mqtt_broker_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.IP value: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.IP: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)

    # --- ToteTracking ---
    tote_tracking = config.get('ToteTracking', {}).get('Mode')
    if tote_tracking is not None:
        tracking_str_map = {'DISABLE': 0, 'CAN': 1, 'ETHERNET': 2}
        try:
            if isinstance(tote_tracking, str):
                tracking_mode = tracking_str_map.get(tote_tracking.upper(), 0)
            else:
                tracking_mode = int(tote_tracking)
            if 0 <= tracking_mode <= 2:
                mode_desc = {0: 'Disable', 1: 'CAN', 2: 'Ethernet'}.get(tracking_mode, 'Unknown')
                cmd_tote_tracking = f"00000A38{tracking_mode:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_tote_tracking} (Tote Tracking: {mode_desc})" + Style.RESET_ALL)
                send_can_command(sock, cmd_tote_tracking)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid ToteTracking.Mode value: '{tote_tracking}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteTracking.Mode: '{tote_tracking}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Port ---
    mqtt_broker_port = config.get('MQTTBroker', {}).get('Port')
    if mqtt_broker_port is not None:
        try:
            port_int = int(mqtt_broker_port)
            if 1 <= port_int <= 65535:
                cmd_mqtt_port = f"00000A39{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_port} (MQTT Broker Port {mqtt_broker_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.Port value: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.Port: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Request Topic ---
    mqtt_request_topic = config.get('MQTTBroker', {}).get('RequestTopic')
    if mqtt_request_topic:
        try:
            cmd_req_topic = f"00000A3A{mqtt_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_req_topic} (MQTT Request Topic: {mqtt_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_req_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Request Topic: '{mqtt_request_topic}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Response Topic ---
    mqtt_response_topic = config.get('MQTTBroker', {}).get('ResponseTopic')
    if mqtt_response_topic:
        try:
            cmd_resp_topic = f"00000A3B{mqtt_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_resp_topic} (MQTT Response Topic: {mqtt_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_resp_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Response Topic: '{mqtt_response_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Request Topic ---
    scada_request_topic = config.get('SCADATopics', {}).get('RequestTopic')
    if scada_request_topic:
        try:
            cmd_scada_req = f"00000A3C{scada_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_req} (SCADA Request Topic: {scada_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_req)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Request Topic: '{scada_request_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Response Topic ---
    scada_response_topic = config.get('SCADATopics', {}).get('ResponseTopic')
    if scada_response_topic:
        try:
            cmd_scada_resp = f"00000A3D{scada_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_resp} (SCADA Response Topic: {scada_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_resp)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Response Topic: '{scada_response_topic}', skipping." + Style.RESET_ALL)

    # --- AltOutDirection ---
    alt_out_dir = config.get('AltOutDirection', {})
    alt_out_cmds = [
        ('S1', '00000A3E'), ('S2', '00000A3F'), ('S3', '00000A40'), ('S4', '00000A41'),
    ]
    for key, opcode in alt_out_cmds:
        raw = str(alt_out_dir.get(key, '0')).strip()
        try:
            int_val = int(raw)
        except ValueError:
            print(Fore.YELLOW + f"[!] AltOutDirection {key} value '{raw}' is not a number, skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{int_val:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Alt Out Direction {key} -> S{int_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ForceDiversion Timeout ---
    force_div_timeout_raw = str(config.get('ForceDiversion', {}).get('Timeout', '0 ms')).strip().lower()
    try:
        fdt_ms = int(force_div_timeout_raw.replace('ms', '').strip())
        if 0 <= fdt_ms <= 65535:
            cmd_fdt = f"00000A42{fdt_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_fdt} (Force Diversion Timeout: {fdt_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_fdt)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ForceDiversion.Timeout out of range: '{fdt_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        pass

    # --- ForceDiversion Enable ---
    force_div_enable = config.get('ForceDiversion', {}).get('Enable')
    if force_div_enable is not None:
        fde_map = {'DISABLE': '0', 'ENABLE': '1'}
        fde_digit = fde_map.get(str(force_div_enable).upper(), '0')
        cmd_fde = f"00000A43{fde_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_fde} (Force Diversion Enable: {force_div_enable})" + Style.RESET_ALL)
        send_can_command(sock, cmd_fde)
        time.sleep(0.2)

    # --- Ethernet Log Port (0x34) ---
    eth_log_port = config.get('EthernetLogPort')
    if eth_log_port is not None:
        try:
            elp = int(eth_log_port)
            if 1 <= elp <= 65535:
                cmd_elp = f"00000A34{elp:04X}"
                print(Fore.BLUE + f"[CMD]  {cmd_elp} (Ethernet Log Port: {elp})" + Style.RESET_ALL)
                send_can_command(sock, cmd_elp)
                time.sleep(0.2)
        except Exception:
            pass

    # --- Input Ratio (0x44-0x47) ---
    input_ratio_cfg = config.get('InputRatio', {})
    for key, opcode in [('S1', '00000A44'), ('S2', '00000A45'), ('S3', '00000A46'), ('S4', '00000A47')]:
        val = input_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            iv = max(0, min(25, int(val)))
            cmd = f"{opcode}{iv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Input Ratio {key}: {iv})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer_cfg = config.get('InRatioTimer', {})
    for key, opcode in [('S1', '00000A48'), ('S2', '00000A49'), ('S3', '00000A4A'), ('S4', '00000A4B')]:
        val = inratio_timer_cfg.get(key)
        if val is None:
            continue
        try:
            tv = max(50, min(5000, int(str(val).lower().replace('ms', '').strip())))
            cmd = f"{opcode}{tv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (In-Ratio Timer {key}: {tv} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Device Type (0x4C-0x4F): 0=None 1=AT Card 2=RollX ---
    device_type_cfg = config.get('DeviceType', {})
    dtype_map = {'NONE': 0, 'AT CARD': 1, 'AT_CARD': 1, 'ROLLX': 2}
    for key, opcode in [('S1', '00000A4C'), ('S2', '00000A4D'), ('S3', '00000A4E'), ('S4', '00000A4F')]:
        val = device_type_cfg.get(key)
        if val is None:
            continue
        try:
            dv = dtype_map.get(str(val).upper().strip(), None)
            if dv is None:
                dv = max(0, min(2, int(val)))
            cmd = f"{opcode}{dv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Device Type {key}: {val})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Divert-X Tag Number (0x51): 4 ASCII DECIMAL digits ---
    divertx_tag = config.get('DivertXTag')
    if divertx_tag is not None:
        try:
            tag = max(1, min(9999, int(divertx_tag)))
            cmd_tag = f"00000A51{tag:04d}"
            print(Fore.BLUE + f"[CMD]  {cmd_tag} (Divert-X Tag Number: {tag})" + Style.RESET_ALL)
            send_can_command(sock, cmd_tag)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights, 0..MAX_OUTPUT_RATIO(25) ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio_cfg = config.get('OutputRatio', {})
    for key, opcode in [('S1', '00000A53'), ('S2', '00000A54'), ('S3', '00000A55'), ('S4', '00000A56')]:
        val = output_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            ov = max(0, min(25, int(val)))
            cmd = f"{opcode}{ov:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Output Ratio {key}: {ov})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- StoreParameter ---
    store_param = config.get('StoreParameter')
    if store_param is not None:
        store_digit = '1' if str(store_param).upper() in ('STORED', '1', 'ENABLE') else '0'
        cmd_store = f"00000A32{store_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_store} (Store Parameter: {store_param})" + Style.RESET_ALL)
        send_can_command(sock, cmd_store)
        time.sleep(0.2)

    return True


def apply_motor_config(sock, config):
    """Apply motor parameters (Roller/Belt/Lifter) from a config dict."""
    motor_type_id_map = {"Roller": 1, "Belt": 2, "Lifter": 3}

    # Motor param name → (cmd_code, is_4byte) mapping
    motor_param_cmd_map = {
        "MotorRPM":         (CMD_MOTOR_RPM,         True),
        "Acceleration":     (CMD_MOTOR_ACCELERATION, True),
        "Deceleration":     (CMD_MOTOR_DECELERATION, True),
        "StopTime":         (CMD_STOP_TIME,          True),
        "EmptyStopTime":    (CMD_EMPTY_STOP_TIME,    True),
        "MotorOvercurrent": (CMD_MOTOR_OC,           True),
        "MotorSuddenStop":  (CMD_MOTOR_SUDDEN_STOP,  False),
        "MotorUndervoltage":(CMD_MOTOR_UV,           False),
        "MotorOvervoltage": (CMD_MOTOR_OV,           False),
        "MotorTicks":       (CMD_MOTOR_TICKS,        True),
        "StoreParameters":  (CMD_STORE_PARAMS,       False),
    }

    conveyor_side = 5  # DivertX Motor side

    motor_params = None
    if config and isinstance(config, dict):
        motor_params = config.get('MotorParameters')
    if not motor_params:
        json_path = os.path.join(os.path.dirname(__file__), 'motor_parameters.json')
        try:
            with open(json_path, 'r') as f:
                file_data = json.load(f)
                motor_params = file_data.get('MotorParameters', {})
        except Exception as e:
            print(Fore.RED + f"[x] Failed to load motor_parameters.json: {e}" + Style.RESET_ALL)
            return False

    if not motor_params:
        print(Fore.RED + "[x] No motor parameters found to display." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Motor Parameters Configuration ===" + Style.RESET_ALL + "\n")

    def format_dict(d, indent=2):
        for key, value in d.items():
            if isinstance(value, dict):
                print(' ' * indent + Fore.YELLOW + f"{key}:" + Style.RESET_ALL)
                format_dict(value, indent + 2)
            else:
                print(' ' * indent + f"{key}: {value}")

    for motor_type_name, params in motor_params.items():
        print(Fore.GREEN + f"{motor_type_name}:" + Style.RESET_ALL)
        format_dict(params, indent=2)
        print()

    while True:
        user_input = input(Fore.CYAN + "Do you want to apply these motor parameters? (yes/no): " + Style.RESET_ALL).strip().lower()
        if user_input in ['y', 'yes']:
            break
        elif user_input in ['n', 'no']:
            print(Fore.YELLOW + "[!] Skipping motor parameter application." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending motor parameter commands..." + Style.RESET_ALL)

    for motor_type_name, params in motor_params.items():
        motor_type_id = motor_type_id_map.get(motor_type_name)
        if motor_type_id is None:
            print(Fore.YELLOW + f"[!] Unknown motor type '{motor_type_name}', skipping." + Style.RESET_ALL)
            continue

        print(Fore.YELLOW + f"\n[→] Applying {motor_type_name} motor parameters (type id={motor_type_id})..." + Style.RESET_ALL)

        # --- Store Parameter ENABLE for this motor type ---
        cmd_store_enable = generate_command_with_flexibility(conveyor_side, motor_type_id, 1, CMD_STORE_PARAMS, CMD_TYPE_SET_CONFIG)
        print(Fore.MAGENTA + f"  [CMD]  {cmd_store_enable} ({motor_type_name} Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
        send_can_command(sock, cmd_store_enable)
        time.sleep(0.3)

        for param_name, param_value in params.items():
            cmd_info = motor_param_cmd_map.get(param_name)
            if cmd_info is None:
                print(Fore.YELLOW + f"  [!] No command mapping for '{param_name}', skipping." + Style.RESET_ALL)
                continue

            cmd_code, is_4byte = cmd_info

            if isinstance(param_value, str) and 'Unknown' in param_value:
                print(Fore.YELLOW + f"  [!] Skipping '{param_name}' — value not available: {param_value}" + Style.RESET_ALL)
                continue

            try:
                int_val = int(param_value)
            except (ValueError, TypeError):
                print(Fore.YELLOW + f"  [!] Invalid value for '{param_name}': '{param_value}', skipping." + Style.RESET_ALL)
                continue

            command = generate_command_with_flexibility(conveyor_side, motor_type_id, int_val, cmd_code, CMD_TYPE_SET_CONFIG)
            print(Fore.BLUE + f"  [CMD]  {command} ({motor_type_name} {param_name}: {int_val})" + Style.RESET_ALL)
            send_can_command(sock, command)
            time.sleep(0.2)

    print(Fore.GREEN + "[✓] Motor parameters applied." + Style.RESET_ALL)
    return True


def download_config_to_file(sock):
    """Read DivertX config from the device (via check commands) and save to JSON."""
    config = {}

    def check_param(cmd_type):
        try:
            command = generate_command_with_flexibility(0, 0, None, cmd_type, CMD_TYPE_CHECK_POP_UP_CONFIG)
            send_can_command(sock, command)
            sock.settimeout(5)
            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
            response_data = json.loads(response)
            system_code = response_data.get("SYSTEM_CODE", "")
            if len(system_code) >= 8:
                return system_code[8:]
            return None
        except Exception as e:
            print(Fore.YELLOW + f"[!] Could not read cmd 0x{cmd_type:02X}: {e}" + Style.RESET_ALL)
            return None

    print(Fore.CYAN + "\n[→] Downloading DivertX configuration from device..." + Style.RESET_ALL)

    # --- InOut ---
    data = check_param(CMD_CAN_IN_OUT_CONFIG)
    if data:
        inout_map = {"0": "None", "1": "Out", "2": "In"}
        keys = ["S1", "S2", "S3", "S4"]
        config["InOut"] = {keys[i]: inout_map.get(data[i], "None") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_DEFAULT_OUT_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    data = check_param(CMD_WCS_RETRY_COUNTS_CONFIG)
    if data:
        try:
            config["EthernetRetryCount"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- ConveyorMode ---
    data = check_param(CMD_CONVEYOR_MODE_CONFIG)
    if data:
        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
        try:
            config["ConveyorMode"] = mode_map.get(str(int(data, 16)), "Singulated")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CAN_ID ---
    can_id = {}
    for cmd, key in [
        (CMD_S1_CAN_ID_CONFIG, "S1"), (CMD_S2_CAN_ID_CONFIG, "S2"),
        (CMD_S3_CAN_ID_CONFIG, "S3"), (CMD_S4_CAN_ID_CONFIG, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG, "DivertXMotorControl"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                can_id[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if can_id:
        config["CAN_ID"] = can_id

    # --- BarcodePorts ---
    barcode_ports = {}
    for cmd, key in [
        (CMD_BARCODE_1_PORT_CONFIG, "Barcode1"), (CMD_BARCODE_2_PORT_CONFIG, "Barcode2"),
        (CMD_BARCODE_3_PORT_CONFIG, "Barcode3"), (CMD_BARCODE_4_PORT_CONFIG, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                barcode_ports[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if barcode_ports:
        config["BarcodePorts"] = barcode_ports

    # --- ParallelTransfer ---
    data = check_param(CMD_PARALLEL_TRANSFER_CONFIG)
    if data:
        pt_map = {"0": "Disable", "1": "Enable"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ParallelTransfer"] = {keys[i]: pt_map.get(data[i], "Disable") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_REJECTION_FLOW_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteRejectionFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- DivertX IP / Subnet / Gateway ---
    divertx = {}
    for cmd, field in [
        (CMD_DIVERT_X_IP_CONFIG, "IP"),
        (CMD_DIVERT_X_SUBNET_CONFIG, "Subnet"),
        (CMD_DIVERT_X_GATEWAY_CONFIG, "Gateway"),
    ]:
        data = check_param(cmd)
        if data and len(data) >= 8:
            try:
                parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
                divertx[field] = ".".join(parts)
            except Exception:
                pass
        time.sleep(0.2)
    if divertx:
        config["DivertX"] = divertx

    # --- Destination IP / Port ---
    destination = {}
    data = check_param(CMD_DEST_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            destination["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEST_PORT_CONFIG)
    if data:
        try:
            destination["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if destination:
        config["Destination"] = destination

    # --- EthernetMaster ---
    data = check_param(CMD_ETH_MASTER_CONFIG)
    if data:
        master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
        try:
            config["EthernetMaster"] = master_map.get(str(int(data, 16)), "No Master")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = {}
    for cmd, key in [
        (CMD_S1_CAN_GATEWAY, "S1"), (CMD_S2_CAN_GATEWAY, "S2"),
        (CMD_S3_CAN_GATEWAY, "S3"), (CMD_S4_CAN_GATEWAY, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY, "DivertXMotorControl"),
        (CMD_BARCODE_1_GATEWAY, "Barcode1"), (CMD_BARCODE_2_GATEWAY, "Barcode2"),
        (CMD_BARCODE_3_GATEWAY, "Barcode3"), (CMD_BARCODE_4_GATEWAY, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                can_gateways[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                can_gateways[key] = "Disable"
        time.sleep(0.2)
    if can_gateways:
        config["CANGateways"] = can_gateways

    # --- PopUpType ---
    data = check_param(CMD_POP_TYPE_CONFIG)
    if data:
        popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
        try:
            config["PopUpType"] = popup_map.get(str(int(data, 16)), "")
        except Exception:
            pass
    time.sleep(0.2)

    # --- Debug ---
    debug = {}
    data = check_param(CMD_DEBUG_MODE_CONFIG)
    if data:
        debug_mode_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
        try:
            debug["Mode"] = debug_mode_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            debug["DeviceIP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_PORT_CONFIG)
    if data:
        try:
            debug["DevicePort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if debug:
        config["Debug"] = debug

    # --- ReverseCommand ---
    reverse_cmd = {}
    for cmd, key in [
        (CMD_S1_REVERSE_CMD, "S1"), (CMD_S2_REVERSE_CMD, "S2"),
        (CMD_S3_REVERSE_CMD, "S3"), (CMD_S4_REVERSE_CMD, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                reverse_cmd[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                reverse_cmd[key] = "Disable"
        time.sleep(0.2)
    if reverse_cmd:
        config["ReverseCommand"] = reverse_cmd

    # --- SlugFreeDelayTime ---
    slug_delay = {}
    for cmd, key in [
        (CMD_S1_SLUG_FREE_DELAY_TIME, "S1"), (CMD_S2_SLUG_FREE_DELAY_TIME, "S2"),
        (CMD_S3_SLUG_FREE_DELAY_TIME, "S3"), (CMD_S4_SLUG_FREE_DELAY_TIME, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                slug_delay[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if slug_delay:
        config["SlugFreeDelayTime"] = slug_delay

    # --- ToteRetryTime ---
    data = check_param(CMD_TOTE_RETRY_TIME)
    if data:
        try:
            config["ToteRetryTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- ToteCentreTimeout ---
    tote_centre = {}
    for cmd, key in [
        (CMD_S1_TOTE_CENTRE_TIMEOUT, "S1"), (CMD_S2_TOTE_CENTRE_TIMEOUT, "S2"),
        (CMD_S3_TOTE_CENTRE_TIMEOUT, "S3"), (CMD_S4_TOTE_CENTRE_TIMEOUT, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                tote_centre[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if tote_centre:
        config["ToteCentreTimeout"] = tote_centre

    # --- StoreParameter ---
    data = check_param(CMD_STORE_PARAMETER)
    if data:
        try:
            config["StoreParameter"] = "Stored" if int(data, 16) == 1 else "Not Stored"
        except Exception:
            pass
    time.sleep(0.2)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    data = check_param(CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME)
    if data:
        try:
            config["PLCLoadPresenceFeedbackUpdateTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- EthernetLogPort ---
    data = check_param(CMD_ETHERNET_LOG_PORT)
    if data:
        try:
            config["EthernetLogPort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- FirmwareVersion ---
    data = check_param(CMD_FW_VERSION_CONFIG)
    if data and len(data) >= 4:
        try:
            fw_val = int(data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            config["FirmwareVersion"] = f"{major}.{minor}"
        except Exception:
            pass
    time.sleep(0.2)

    # --- MQTTBroker ---
    mqtt_broker = {}
    data = check_param(CMD_SET_MQTT_BROKER_IP)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            mqtt_broker["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_MQTT_BROKER_PORT)
    if data:
        try:
            mqtt_broker["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_REQUEST_TOPIC)
    if data:
        mqtt_broker["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_RESPONSE_TOPIC)
    if data:
        mqtt_broker["ResponseTopic"] = data
    time.sleep(0.2)
    if mqtt_broker:
        config["MQTTBroker"] = mqtt_broker

    # --- SCADATopics ---
    scada = {}
    data = check_param(CMD_SET_SCADA_REQUEST_TOPIC)
    if data:
        scada["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_SCADA_RESPONSE_TOPIC)
    if data:
        scada["ResponseTopic"] = data
    time.sleep(0.2)
    if scada:
        config["SCADATopics"] = scada

    # --- ToteTracking ---
    data = check_param(CMD_ENABLE_TOTE_TRACKING)
    if data:
        tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
        try:
            config["ToteTracking"] = {"Mode": tracking_map.get(str(int(data, 16)), "Disable")}
        except Exception:
            pass
    time.sleep(0.2)

    # --- AltOutDirection ---
    alt_out = {}
    for cmd, key in [
        (CMD_S1_ALT_OUT_DIR_CONFIG, "S1"), (CMD_S2_ALT_OUT_DIR_CONFIG, "S2"),
        (CMD_S3_ALT_OUT_DIR_CONFIG, "S3"), (CMD_S4_ALT_OUT_DIR_CONFIG, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                alt_out[key] = str(int(data, 16))
            except Exception:
                alt_out[key] = "0"
        time.sleep(0.2)
    if alt_out:
        config["AltOutDirection"] = alt_out

    # --- ForceDiversion ---
    force_div = {}
    data = check_param(CMD_FORCE_DIV_TIMEOUT_CONFIG)
    if data:
        try:
            force_div["Timeout"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_FORCE_DIV_ENABLE_CONFIG)
    if data:
        enable_map = {"0": "Disable", "1": "Enable"}
        try:
            force_div["Enable"] = enable_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    if force_div:
        config["ForceDiversion"] = force_div

    # --- Input Ratio (0x44-0x47) ---
    input_ratio = {}
    for cmd, key in [(CMD_S1_INPUT_RATIO_CONFIG, "S1"), (CMD_S2_INPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_INPUT_RATIO_CONFIG, "S3"), (CMD_S4_INPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                input_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if input_ratio:
        config["InputRatio"] = input_ratio

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer = {}
    for cmd, key in [(CMD_S1_INRATIO_TIMER_CONFIG, "S1"), (CMD_S2_INRATIO_TIMER_CONFIG, "S2"),
                     (CMD_S3_INRATIO_TIMER_CONFIG, "S3"), (CMD_S4_INRATIO_TIMER_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                inratio_timer[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if inratio_timer:
        config["InRatioTimer"] = inratio_timer

    # --- Device Type (0x4C-0x4F + Pop-Up Ctrl 0x50) ---
    dtype_name = {0: "None", 1: "AT Card", 2: "RollX"}
    device_type = {}
    for cmd, key in [(CMD_S1_DEVICE_TYPE_CONFIG, "S1"), (CMD_S2_DEVICE_TYPE_CONFIG, "S2"),
                     (CMD_S3_DEVICE_TYPE_CONFIG, "S3"), (CMD_S4_DEVICE_TYPE_CONFIG, "S4"),
                     (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "PopUpControl")]:
        data = check_param(cmd)
        if data is not None:
            try:
                device_type[key] = dtype_name.get(int(data, 16), str(int(data, 16)))
            except Exception:
                pass
        time.sleep(0.2)
    if device_type:
        config["DeviceType"] = device_type

    # --- Divert-X Tag Number (0x51): read-back is DECIMAL (%04u) ---
    data = check_param(CMD_DIVERTX_TAG_CONFIG)
    if data is not None:
        try:
            config["DivertXTag"] = int(str(data).strip())
        except Exception:
            pass
    time.sleep(0.2)

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio = {}
    for cmd, key in [(CMD_S1_OUTPUT_RATIO_CONFIG, "S1"), (CMD_S2_OUTPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_OUTPUT_RATIO_CONFIG, "S3"), (CMD_S4_OUTPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                output_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if output_ratio:
        config["OutputRatio"] = output_ratio

    # ── Save to file via file dialog ──────────────────────────────────────────
    print(Fore.GREEN + "\n[✓] Configuration downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save DivertX Config JSON",
            defaultextension=".json",
            initialfile="divertx-config.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Configuration not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(config, f, indent=2)
        print(Fore.GREEN + f"[✓] DivertX config saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 16 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save config file: {e}" + Style.RESET_ALL)
        return False


def download_motor_config_to_file(sock):
    """Read Roller/Belt/Lifter motor params from the device and save to JSON."""
    motor_params = {}
    motor_types = {1: "Roller", 2: "Belt", 3: "Lifter"}
    conveyor_side = 5

    motor_check_cmds = [
        (CMD_MOTOR_RPM,         "MotorRPM"),
        (CMD_MOTOR_ACCELERATION,"Acceleration"),
        (CMD_MOTOR_DECELERATION,"Deceleration"),
        (CMD_STOP_TIME,         "StopTime"),
        (CMD_EMPTY_STOP_TIME,   "EmptyStopTime"),
        (CMD_MOTOR_OC,          "MotorOvercurrent"),
        (CMD_MOTOR_SUDDEN_STOP, "MotorSuddenStop"),
        (CMD_MOTOR_UV,          "MotorUndervoltage"),
        (CMD_MOTOR_OV,          "MotorOvervoltage"),
        (CMD_MOTOR_TICKS,       "MotorTicks"),
        (CMD_STORE_PARAMS,      "StoreParameters"),
    ]

    print(Fore.CYAN + "\n[->] Downloading Motor Parameters from device..." + Style.RESET_ALL)

    for motor_type_id, motor_type_name in motor_types.items():
        print(Fore.YELLOW + f"\n[?] Reading {motor_type_name} motor parameters..." + Style.RESET_ALL)
        params = {}

        for cmd_type, param_name in motor_check_cmds:
            try:
                command = generate_command_with_flexibility(conveyor_side, motor_type_id, None, cmd_type, CMD_TYPE_CHECK_CONFIG)
                send_can_command(sock, command)
                sock.settimeout(5)
                response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                try:
                    response_data = json.loads(response)
                    system_code = response_data.get("SYSTEM_CODE", "")
                    if len(system_code) >= 8:
                        additional_data = system_code[8:]
                        try:
                            value = int(additional_data, 16)
                            params[param_name] = value
                            print(Fore.GREEN + f"  [OK] {param_name}: {value}" + Style.RESET_ALL)
                        except Exception:
                            params[param_name] = f"Unknown command type in response: {cmd_type}"
                            print(Fore.YELLOW + f"  [!] {param_name}: parse error" + Style.RESET_ALL)
                    else:
                        params[param_name] = f"Unknown command type in response: {cmd_type}"
                        print(Fore.YELLOW + f"  [!] {param_name}: short response" + Style.RESET_ALL)
                except json.JSONDecodeError:
                    params[param_name] = f"Unknown command type in response: {cmd_type}"
                    print(Fore.YELLOW + f"  [!] {param_name}: JSON decode error" + Style.RESET_ALL)
            except Exception as e:
                params[param_name] = f"Unknown command type in response: {cmd_type}"
                print(Fore.YELLOW + f"  [!] {param_name}: {e}" + Style.RESET_ALL)
            time.sleep(0.2)

        motor_params[motor_type_name] = params

    result = {"MotorParameters": motor_params}

    print(Fore.GREEN + "\n[OK] Motor parameters downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save Motor Parameters JSON",
            defaultextension=".json",
            initialfile="motor_parameters.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Motor parameters not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(result, f, indent=2)
        print(Fore.GREEN + f"[OK] Motor parameters saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 17 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save motor parameters file: {e}" + Style.RESET_ALL)
        return False


def main():
    _banner()
    _edge("╭", "╮")
    _row("CONNECTION SETUP", _ACCENT + Style.BRIGHT)
    _edge("╰", "╯")
    print()
    ip = input(Fore.WHITE + "  Server IP    " + _MUTE + "›  " + Style.RESET_ALL).strip()
    while True:
        try:
            port = int(input(Fore.WHITE + "  Server Port  " + _MUTE + "›  " + Style.RESET_ALL).strip())
            break
        except ValueError:
            print(Fore.RED + "  [✗] Invalid port — must be a number." + Style.RESET_ALL)

    print(Fore.YELLOW + f"\n  [→] Connecting to {ip}:{port} ..." + Style.RESET_ALL)
    sock = connect_to_server(ip, port)
    if not sock:
        print(Fore.RED + "  [✗] Connection failed. Exiting." + Style.RESET_ALL)
        return
    _rule("─", Fore.CYAN)

    # ── Divert-X (Pop-Up) parameter handlers ──────────────────────────────
    cmd_handlers = {
        CMD_CAN_IN_OUT_CONFIG: get_in_out_params,
        CMD_TOTE_DEFAULT_OUT_CONFIG: get_tote_flow_params,
        CMD_WCS_RETRY_COUNTS_CONFIG: lambda: get_validated_input(
            "Enter ethernet retry count (0 : 5): ", valid_range=range(0, 6)),
        CMD_CONVEYOR_MODE_CONFIG: lambda: get_validated_input(
            "Enter conveyor mode (1: Singulated, 2: Slug, 3: Disable): ", valid_range=range(1, 4)),
        CMD_S1_CAN_ID_CONFIG: lambda: get_validated_input("Enter S1 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S2_CAN_ID_CONFIG: lambda: get_validated_input("Enter S2 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S3_CAN_ID_CONFIG: lambda: get_validated_input("Enter S3 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S4_CAN_ID_CONFIG: lambda: get_validated_input("Enter S4 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: lambda: get_validated_input(
            "Enter Divert-X Motor Control CAN ID (1 : 255) : ", valid_range=range(1, 255)),
        CMD_BARCODE_1_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 1 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_2_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 2 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_3_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 3 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_4_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 4 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_PARALLEL_TRANSFER_CONFIG: get_parallel_transfer_params,
        CMD_TOTE_REJECTION_FLOW_CONFIG: get_tote_flow_params,
        CMD_URL_CONFIG: lambda: input("Enter URL: ").strip(),
        CMD_DIVERT_X_IP_CONFIG: get_network_params,
        CMD_DIVERT_X_SUBNET_CONFIG: get_network_params,
        CMD_DIVERT_X_GATEWAY_CONFIG: get_network_params,
        CMD_DEST_IP_CONFIG: get_network_params,
        CMD_DEST_PORT_CONFIG: lambda: get_validated_input("Enter destination port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_ETH_MASTER_CONFIG: lambda: get_validated_input(
            "Enter ethernet master (0: No Master, 1: WCS, 2: PLC): ", valid_range=range(0, 3)),
        CMD_RESET_POP_UP: lambda: get_validated_input("Enter reset pop up (1: Reset): ", valid_range=[1]),
        CMD_S1_CAN_GATEWAY: lambda: get_validated_input("Enter S1 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_CAN_GATEWAY: lambda: get_validated_input("Enter S2 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_CAN_GATEWAY: lambda: get_validated_input("Enter S3 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_CAN_GATEWAY: lambda: get_validated_input("Enter S4 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: lambda: get_validated_input(
            "Enter Divert-X Motor Control Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_1_GATEWAY: lambda: get_validated_input("Enter Barcode 1 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_2_GATEWAY: lambda: get_validated_input("Enter Barcode 2 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_3_GATEWAY: lambda: get_validated_input("Enter Barcode 3 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_4_GATEWAY: lambda: get_validated_input("Enter Barcode 4 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_POP_TYPE_CONFIG: lambda: get_validated_input(
            "Enter Pop Up Type (1: Ninety Degree, 2: Diverter Left, 3: Diverter Right, 4: Gateway): ",
            valid_range=range(0, 5)),
        CMD_DEBUG_MODE_CONFIG: lambda: get_validated_input(
            "Enter Debug Mode (0: Disable, 1: UART, 3: Ethernet): ", valid_range=[0, 1, 3]),
        CMD_DEBUG_DEVICE_IP_CONFIG: get_network_params,
        CMD_DEBUG_DEVICE_PORT_CONFIG: lambda: get_validated_input("Enter Debug Device Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_S1_REVERSE_CMD: lambda: get_validated_input("Enter S1 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_REVERSE_CMD: lambda: get_validated_input("Enter S2 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_REVERSE_CMD: lambda: get_validated_input("Enter S3 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_REVERSE_CMD: lambda: get_validated_input("Enter S4 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S1_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S1 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S2 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S3 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S4 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_TOTE_RETRY_TIME: lambda: get_validated_input("Enter Tote Retry Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S1_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S1 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S2 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S3 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S4 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_STORE_PARAMETER: lambda: get_validated_input("Enter Store Parameter (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: lambda: get_validated_input(
            "Enter PLC Load Presence Feedback Update Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_SET_MQTT_BROKER_IP: get_network_params,
        CMD_SET_MQTT_BROKER_PORT: lambda: get_validated_input("Enter MQTT Broker Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_REQUEST_TOPIC: lambda: input("Enter MQTT Request Topic: ").strip(),
        CMD_SET_RESPONSE_TOPIC: lambda: input("Enter MQTT Response Topic: ").strip(),
        CMD_ENABLE_TOTE_TRACKING: lambda: get_validated_input(
            "Enter Tote Tracking Mode (0: Disable, 1: CAN, 2: Ethernet): ", valid_range=range(0, 3)),
        CMD_ETHERNET_LOG_PORT: lambda: get_validated_input("Enter Ethernet Log Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_SCADA_REQUEST_TOPIC: lambda: input("Enter MQTT SCADA Request Topic: ").strip(),
        CMD_SET_SCADA_RESPONSE_TOPIC: lambda: input("Enter MQTT SCADA Response Topic: ").strip(),
        CMD_S1_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S1 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S2_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S2 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S3_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S3 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S4_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S4 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_FORCE_DIV_TIMEOUT_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Timeout (0 : 65535) ms: ", valid_range=range(0, 65536)),
        CMD_FORCE_DIV_ENABLE_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Enable (0: Disable, 1: Enable): ", valid_range=[0, 1]),
        CMD_S1_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S1_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S1 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S2_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S2 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S3_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S3 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S4_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S4 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S1_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S1 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S2_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S2 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S3_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S3 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S4_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S4 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_DIVERTX_TAG_CONFIG: lambda: f"{get_validated_input('Enter Divert-X Tag Number (1 : 9999): ', valid_range=range(1, 10000)):04d}",
        # NEW in v7: Output-ratio wheel weights (Default_Output_Ratio mode) — 0..MAX_OUTPUT_RATIO
        CMD_S1_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
    }

    cmd_descriptions = {
        CMD_CAN_IN_OUT_CONFIG: "In/Out",
        CMD_TOTE_DEFAULT_OUT_CONFIG: "Tote Flow",
        CMD_WCS_RETRY_COUNTS_CONFIG: "Ethernet Retry Count",
        CMD_CONVEYOR_MODE_CONFIG: "Conveyor Mode",
        CMD_S1_CAN_ID_CONFIG: "S1 CAN ID",
        CMD_S2_CAN_ID_CONFIG: "S2 CAN ID",
        CMD_S3_CAN_ID_CONFIG: "S3 CAN ID",
        CMD_S4_CAN_ID_CONFIG: "S4 CAN ID",
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: "Divert-X Motor Control CAN ID",
        CMD_BARCODE_1_PORT_CONFIG: "Barcode 1 Port",
        CMD_BARCODE_2_PORT_CONFIG: "Barcode 2 Port",
        CMD_BARCODE_3_PORT_CONFIG: "Barcode 3 Port",
        CMD_BARCODE_4_PORT_CONFIG: "Barcode 4 Port",
        CMD_PARALLEL_TRANSFER_CONFIG: "Parallel Transfer",
        CMD_TOTE_REJECTION_FLOW_CONFIG: "Tote Rejection Flow",
        CMD_URL_CONFIG: "URL",
        CMD_DIVERT_X_IP_CONFIG: "Divert-X IP",
        CMD_DIVERT_X_SUBNET_CONFIG: "Divert-X Subnet",
        CMD_DIVERT_X_GATEWAY_CONFIG: "Divert-X Gateway",
        CMD_DEST_IP_CONFIG: "Destination IP",
        CMD_DEST_PORT_CONFIG: "Destination Port",
        CMD_ETH_MASTER_CONFIG: "Ethernet Master",
        CMD_RESET_POP_UP: "Reset Pop-Up",
        CMD_S1_CAN_GATEWAY: "S1 CAN Gateway",
        CMD_S2_CAN_GATEWAY: "S2 CAN Gateway",
        CMD_S3_CAN_GATEWAY: "S3 CAN Gateway",
        CMD_S4_CAN_GATEWAY: "S4 CAN Gateway",
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: "Divert-X Motor Control Gateway",
        CMD_BARCODE_1_GATEWAY: "Barcode 1 Gateway",
        CMD_BARCODE_2_GATEWAY: "Barcode 2 Gateway",
        CMD_BARCODE_3_GATEWAY: "Barcode 3 Gateway",
        CMD_BARCODE_4_GATEWAY: "Barcode 4 Gateway",
        CMD_POP_TYPE_CONFIG: "Pop-Up Type",
        CMD_DEBUG_MODE_CONFIG: "Debug Mode",
        CMD_DEBUG_DEVICE_IP_CONFIG: "Debug Device IP",
        CMD_DEBUG_DEVICE_PORT_CONFIG: "Debug Device Port",
        CMD_S1_REVERSE_CMD: "S1 Reverse Command",
        CMD_S2_REVERSE_CMD: "S2 Reverse Command",
        CMD_S3_REVERSE_CMD: "S3 Reverse Command",
        CMD_S4_REVERSE_CMD: "S4 Reverse Command",
        CMD_S1_SLUG_FREE_DELAY_TIME: "S1 Slug Free Delay Time",
        CMD_S2_SLUG_FREE_DELAY_TIME: "S2 Slug Free Delay Time",
        CMD_S3_SLUG_FREE_DELAY_TIME: "S3 Slug Free Delay Time",
        CMD_S4_SLUG_FREE_DELAY_TIME: "S4 Slug Free Delay Time",
        CMD_TOTE_RETRY_TIME: "Tote Retry Time",
        CMD_S1_TOTE_CENTRE_TIMEOUT: "S1 Tote Centre Timeout",
        CMD_S2_TOTE_CENTRE_TIMEOUT: "S2 Tote Centre Timeout",
        CMD_S3_TOTE_CENTRE_TIMEOUT: "S3 Tote Centre Timeout",
        CMD_S4_TOTE_CENTRE_TIMEOUT: "S4 Tote Centre Timeout",
        CMD_STORE_PARAMETER: "Store Parameter",
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: "PLC Load Presence Feedback Update Time",
        CMD_SET_MQTT_BROKER_IP: "Set MQTT Broker IP",
        CMD_SET_MQTT_BROKER_PORT: "Set MQTT Broker Port",
        CMD_SET_REQUEST_TOPIC: "Set Request Topic",
        CMD_SET_RESPONSE_TOPIC: "Set Response Topic",
        CMD_ENABLE_TOTE_TRACKING: "Enable Tote Tracking",
        CMD_ETHERNET_LOG_PORT: "Ethernet Log Port",
        CMD_SET_SCADA_REQUEST_TOPIC: "Set SCADA Request Topic",
        CMD_SET_SCADA_RESPONSE_TOPIC: "Set SCADA Response Topic",
        CMD_S1_ALT_OUT_DIR_CONFIG: "S1 Alt Out Direction",
        CMD_S2_ALT_OUT_DIR_CONFIG: "S2 Alt Out Direction",
        CMD_S3_ALT_OUT_DIR_CONFIG: "S3 Alt Out Direction",
        CMD_S4_ALT_OUT_DIR_CONFIG: "S4 Alt Out Direction",
        CMD_FORCE_DIV_TIMEOUT_CONFIG: "Force Diversion Timeout",
        CMD_FORCE_DIV_ENABLE_CONFIG: "Force Diversion Enable",
        CMD_S1_INPUT_RATIO_CONFIG: "S1 Input Ratio",
        CMD_S2_INPUT_RATIO_CONFIG: "S2 Input Ratio",
        CMD_S3_INPUT_RATIO_CONFIG: "S3 Input Ratio",
        CMD_S4_INPUT_RATIO_CONFIG: "S4 Input Ratio",
        CMD_S1_INRATIO_TIMER_CONFIG: "S1 In-Ratio Timer",
        CMD_S2_INRATIO_TIMER_CONFIG: "S2 In-Ratio Timer",
        CMD_S3_INRATIO_TIMER_CONFIG: "S3 In-Ratio Timer",
        CMD_S4_INRATIO_TIMER_CONFIG: "S4 In-Ratio Timer",
        CMD_S1_DEVICE_TYPE_CONFIG: "S1 Device Type",
        CMD_S2_DEVICE_TYPE_CONFIG: "S2 Device Type",
        CMD_S3_DEVICE_TYPE_CONFIG: "S3 Device Type",
        CMD_S4_DEVICE_TYPE_CONFIG: "S4 Device Type",
        CMD_DIVERTX_TAG_CONFIG: "Divert-X Tag Number",
        # NEW in v7:
        CMD_S1_OUTPUT_RATIO_CONFIG: "S1 Output Ratio",
        CMD_S2_OUTPUT_RATIO_CONFIG: "S2 Output Ratio",
        CMD_S3_OUTPUT_RATIO_CONFIG: "S3 Output Ratio",
        CMD_S4_OUTPUT_RATIO_CONFIG: "S4 Output Ratio",
    }

    # ── Motor parameter handlers / descriptions ──────────────────────────
    motor_param_handlers = {
        CMD_MOTOR_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_MOTOR_ACCELERATION: lambda: get_validated_input("Enter Acceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DECELERATION: lambda: get_validated_input("Enter Deceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_STOP_TIME: lambda: get_validated_input("Enter Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_MOTOR_OC: lambda: get_validated_input("Enter Overcurrent Threshold (1000–15000): ", range(1000, 15001)),
        CMD_MOTOR_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_MOTOR_UV: lambda: get_validated_input("Enter Undervoltage Threshold (3–22): ", range(3, 23)),
        CMD_MOTOR_OV: lambda: get_validated_input("Enter Overvoltage Threshold (22-30): ", range(22, 31)),
        CMD_MOTOR_TICKS: lambda: get_validated_input("Enter Ticks (0–65500): ", range(0, 65501)),
        CMD_STORE_PARAMS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
    }

    motor_param_descriptions = {
        CMD_MOTOR_RPM: "Motor RPM",
        CMD_MOTOR_ACCELERATION: "Acceleration",
        CMD_MOTOR_DECELERATION: "Deceleration",
        CMD_STOP_TIME: "Stop Time",
        CMD_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_RESET_DEVICE: "Reset Device",
        CMD_MOTOR_OC: "Motor Overcurrent",
        CMD_MOTOR_SUDDEN_STOP: "Motor Sudden Stop",
        CMD_MOTOR_UV: "Motor Undervoltage",
        CMD_MOTOR_OV: "Motor Overvoltage",
        CMD_MOTOR_TICKS: "Motor Ticks",
        CMD_STORE_PARAMS: "Store Parameters",
    }

    # ── Conveyor-card parameter handlers / descriptions ─────────────────
    conveyor_param_descriptions = {
        CMD_SET_RPM: "Motor RPM", CMD_SET_ACCELERATION: "Acceleration",
        CMD_SET_DECELERATION: "Deceleration", CMD_SET_MOTOR_DIRECTION: "Motor Direction",
        CMD_SET_TOTAL_CARDS: "Total Cards", CMD_SET_CONVEYOR_MODE: "Conveyor Mode",
        CMD_SET_STOP_TIME: "Stop Time", CMD_SET_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_SET_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_SET_UNIQUE_ID: "Unique ID", CMD_SET_ADDRESSING_MODE: "Addressing Mode",
        CMD_RESET_DEVICE: "Reset Device", CMD_SET_MOTOR_ON_TH: "Motor On Threshold",
        CMD_SET_DEBUG_MODE: "Debug Mode", CMD_SET_SUDDEN_STOP: "Sudden Stop",
        CMD_SET_LOW_VOLTAGE_TH: "Low Voltage Threshold", CMD_SET_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_SET_CRATE_JAM_TIME: "Crate Jam Time", CMD_SET_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_SET_MERGER_MODE: "Merger Mode", CMD_SET_GRAVITY_MODE: "Gravity Mode",
        CMD_SET_CAN_RETRY_TIME: "CAN Retry Time", CMD_SET_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_SET_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_SET_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_SET_CURRENT_PRINT: "Current Print", CMD_SET_VOLTAGE_PRINT: "Voltage Print",
        CMD_SET_RPM_PRINT: "RPM Print", CMD_SET_CROSSOVER_MODE: "Crossover Mode",
        CMD_SET_REVERSE_MODE: "Reverse Mode", CMD_SET_SENSOR_MODE: "Sensor Mode",
        CMD_SET_STORE_PARAMETERS: "Store Parameters", CMD_SET_LOG_LEVEL: "Log Level",
        CMD_SET_MODBUS_MODE: "Modbus Mode", CMD_SET_BAUDRATE: "Baudrate",
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_SET_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_SET_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_SET_RESET_SIGNAL_MODE: "Reset Signal Mode",
    }

    conveyor_param_descriptions_check = {
        CMD_CHECK_RPM: "Motor RPM", CMD_CHECK_ACCELERATION: "Acceleration",
        CMD_CHECK_DECELERATION: "Deceleration", CMD_CHECK_MOTOR_DIRECTION: "Motor Direction",
        CMD_CHECK_TOTAL_CARDS: "Total Cards", CMD_CHECK_CONVEYOR_MODE: "Conveyor Mode",
        CMD_CHECK_STOP_TIME: "Stop Time", CMD_CHECK_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_CHECK_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_CHECK_MOTOR_ON_TH: "Motor On Threshold",
        CMD_CHECK_DEBUG_MODE: "Debug Mode", CMD_CHECK_SUDDEN_STOP: "Sudden Stop",
        CMD_CHECK_LOW_VOLTAGE_TH: "Low Voltage Threshold",
        CMD_CHECK_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_CHECK_CRATE_JAM_TIME: "Crate Jam Time",
        CMD_CHECK_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_CHECK_MERGER_MODE: "Merger Mode", CMD_CHECK_GRAVITY_MODE: "Gravity Mode",
        CMD_CHECK_CAN_RETRY_TIME: "CAN Retry Time",
        CMD_CHECK_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_CHECK_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_CHECK_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_CHECK_CROSSOVER_MODE: "Crossover Mode",
        CMD_CHECK_REVERSE_MODE: "Reverse Mode", CMD_CHECK_SENSOR_MODE: "Sensor Mode",
        CMD_CHECK_STORE_PARAMETERS: "Store Parameters",
        CMD_CHECK_FIRMWARE_VERSION: "Firmware Version",
        CMD_CHECK_LOG_LEVEL: "Log Level", CMD_CHECK_MODBUS_MODE: "Modbus Mode",
        CMD_CHECK_BAUDRATE: "Baudrate",
        CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_CHECK_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_CHECK_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_CHECK_RESET_SIGNAL_MODE: "Reset Signal Mode"
    }

    conveyor_param_handlers = {
        CMD_SET_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_SET_ACCELERATION: lambda: get_validated_input("Enter Acceleration (250–10000): ", range(250, 10001)),
        CMD_SET_DECELERATION: lambda: get_validated_input("Enter Deceleration (250–10000): ", range(250, 10001)),
        CMD_SET_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_SET_STOP_TIME: lambda: get_validated_input("Enter Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_ERROR_DESTINATION_ADDRESS: lambda: get_validated_input("Enter Error Destination Address (0–255): ", range(0, 256)),
        CMD_SET_UNIQUE_ID: lambda: get_validated_input("Enter Unique ID (0–255): ", range(0, 256)),
        CMD_SET_ADDRESSING_MODE: lambda: get_validated_input("Enter Addressing Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_SET_TOTAL_CARDS: lambda: get_validated_input("Enter Total Cards (0–255): ", range(0, 256)),
        CMD_SET_CONVEYOR_MODE: lambda: get_validated_input("Enter Conveyor Mode (1: Singulated, 2: Slug, 3: Disable): ", range(1, 4)),
        CMD_SET_MOTOR_ON_TH: lambda: get_validated_input("Enter Motor On Threshold (0–10000): ", range(0, 10001)),
        CMD_SET_DEBUG_MODE: lambda: get_validated_input("Enter Debug Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOW_VOLTAGE_TH: lambda: get_validated_input("Enter Low Voltage Threshold (3–22): ", range(3, 23)),
        CMD_SET_HIGH_VOLTAGE_TH: lambda: get_validated_input("Enter High Voltage Threshold (22-30): ", range(22, 31)),
        CMD_SET_CRATE_JAM_TIME: lambda: get_validated_input("Enter Crate Jam Time (0–60000): ", range(0, 60001)),
        CMD_SET_MOTOR_TICKS_TH: lambda: get_validated_input("Enter Motor Ticks Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_MERGER_MODE: lambda: get_validated_input("Enter Merger Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_GRAVITY_MODE: lambda: get_validated_input("Enter Gravity Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CAN_RETRY_TIME: lambda: get_validated_input("Enter CAN Retry Time (0–65535): ", range(0, 65536)),
        CMD_SET_SLUG_CRATE_JAM_TICKS: lambda: get_validated_input("Enter Slug Crate Jam Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_SLUG_NEAR_BOX_TICKS: lambda: get_validated_input("Enter Slug Near Box Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_BOX_PASS_TIME_TH: lambda: get_validated_input("Enter Box Pass Time Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_CURRENT_PRINT: lambda: get_validated_input("Enter Current Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_VOLTAGE_PRINT: lambda: get_validated_input("Enter Voltage Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_RPM_PRINT: lambda: get_validated_input("Enter RPM Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CROSSOVER_MODE: lambda: get_validated_input("Enter Crossover Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_REVERSE_MODE: lambda: get_validated_input("Enter Reverse Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SENSOR_MODE: lambda: get_validated_input("Enter Sensor Mode (0: Dark, 1: Light): ", [0, 1]),
        CMD_SET_STORE_PARAMETERS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOG_LEVEL: lambda: get_validated_input("Enter Log Level (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_MODBUS_MODE: lambda: get_validated_input("Enter Modbus Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_BAUDRATE: lambda: get_validated_input("Enter Baudrate (0: 9600, 1: 115200): ", [0, 1]),
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: lambda: get_validated_input("Enter PLC Motor Control Stop Time (0–65535): ", range(0, 65536)),
        CMD_SET_DELAY_SLUG_FREE_TIME: lambda: get_validated_input("Enter Delay Slug Free Time (0–65535): ", range(0, 65536)),
        CMD_SET_ERROR_SIGNAL_MODE: lambda: get_validated_input("Enter Error Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
        CMD_SET_RESET_SIGNAL_MODE: lambda: get_validated_input("Enter Reset Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
    }

    try:
        while True:
            _print_menu(connected_to=f"{ip}:{port}")

            try:
                selection = int(input(Fore.CYAN + Style.BRIGHT + "\n  ❯  Select option  " + Fore.WHITE + Style.DIM + "›  " + Style.RESET_ALL))

                # File-driven configuration
                if selection == SELECTION_CONFIGURE_WITH_FILE:
                    config = load_configuration_file()
                    if config:
                        print(Fore.BLUE + "[✓] Configuration loaded successfully!" + Style.RESET_ALL)
                        print(Fore.YELLOW + "\n[!] Applying configuration to the device..." + Style.RESET_ALL)
                        if apply_config(sock, config):
                            print(Fore.GREEN + "[✓] Configuration applied successfully!" + Style.RESET_ALL)
                            time.sleep(0.2)
                            print(Fore.MAGENTA + "[SYS]  Resetting..." + Style.RESET_ALL)
                            send_can_command(sock, '00000a170001')
                        else:
                            print(Fore.RED + "[x] Failed to apply configuration" + Style.RESET_ALL)
                    continue
            except ValueError:
                print(Fore.RED + "  [✗] Invalid selection — enter a number." + Style.RESET_ALL)
                continue

            if selection == SELECTION_SET_SINGLE_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                print(Fore.GREEN + "1. In/Out" + Style.RESET_ALL)
                print(Fore.GREEN + "2. Tote Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "3. Ethernet Retry Count" + Style.RESET_ALL)
                print(Fore.GREEN + "4. Conveyor Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "5. S1 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "6. S2 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "7. S3 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "8. S4 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "9. Divert-X Motor Control CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "10. Barcode 1 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "11. Barcode 2 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "12. Barcode 3 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "13. Barcode 4 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "14. Parallel Transfer" + Style.RESET_ALL)
                print(Fore.GREEN + "15. Tote Rejection Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "16. URL" + Style.RESET_ALL)
                print(Fore.GREEN + "17. Divert-X IP" + Style.RESET_ALL)
                print(Fore.GREEN + "18. Divert-X Subnet" + Style.RESET_ALL)
                print(Fore.GREEN + "19. Divert-X Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "20. Destination IP" + Style.RESET_ALL)
                print(Fore.GREEN + "21. Destination Port" + Style.RESET_ALL)
                print(Fore.GREEN + "22. Ethernet Master" + Style.RESET_ALL)
                print(Fore.GREEN + "23. Reset Pop Up" + Style.RESET_ALL)
                print(Fore.GREEN + "24. S1 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "25. S2 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "26. S3 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "27. S4 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "28. Divert-X Motor Control Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "29. Barcode 1 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "30. Barcode 2 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "31. Barcode 3 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "32. Barcode 4 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "33. Pop Up Type" + Style.RESET_ALL)
                print(Fore.GREEN + "34. Debug Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "35. Debug Device IP" + Style.RESET_ALL)
                print(Fore.GREEN + "36. Debug Device Port" + Style.RESET_ALL)
                print(Fore.GREEN + "37. S1 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "38. S2 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "39. S3 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "40. S4 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "41. S1 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "42. S2 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "43. S3 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "44. S4 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "45. Tote Retry Time" + Style.RESET_ALL)
                print(Fore.GREEN + "46. S1 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "47. S2 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "48. S3 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "49. S4 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "50. Store Parameter" + Style.RESET_ALL)
                print(Fore.GREEN + "51. PLC Load Presence Feedback Update Time" + Style.RESET_ALL)
                print(Fore.GREEN + "52. Ethernet Log Port" + Style.RESET_ALL)
                print(Fore.GREEN + "55. Set MQTT Broker IP" + Style.RESET_ALL)
                print(Fore.GREEN + "57. Set MQTT Broker Port" + Style.RESET_ALL)
                print(Fore.GREEN + "58. Set MQTT Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "59. Set MQTT Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "60. Set SCADA Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "61. Set SCADA Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "62. S1 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "63. S2 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "64. S3 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "65. S4 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "66. Force Diversion Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "67. Force Diversion Enable" + Style.RESET_ALL)
                print(Fore.GREEN + "56. Enable Tote Tracking" + Style.RESET_ALL)
                print(Fore.GREEN + "68. S1 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "69. S2 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "70. S3 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "71. S4 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "72. S1 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "73. S2 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "74. S3 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "75. S4 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "76. S1 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "77. S2 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "78. S3 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "79. S4 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "81. Divert-X Tag Number" + Style.RESET_ALL)
                # NEW in v7 — Output-ratio wheel (Default_Output_Ratio mode)
                print(Fore.GREEN + "83. S1 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "84. S2 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "85. S3 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "86. S4 Output Ratio" + Style.RESET_ALL)

                cmd_type = int(input(Fore.CYAN + "Enter Config Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                param_list = None

                if cmd_type in cmd_handlers:
                    param_list = cmd_handlers[cmd_type]()
                else:
                    print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                    continue

                if param_list is not None:
                    command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                    if cmd_type == 50:
                        print(Fore.BLUE + f"[CMD] Sending Store Parameter command: {command}" + Style.RESET_ALL)
                    send_can_command(sock, command)
                else:
                    print(Fore.RED + "[x] Invalid parameters. Command not sent." + Style.RESET_ALL)

            elif selection == SELECTION_SET_ALL_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all parameters..." + Style.RESET_ALL)
                for cmd_type, handler in cmd_handlers.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        try:
                            description = cmd_descriptions.get(cmd_type, f"Unknown Command Type {cmd_type:02X}")
                            skip = input(Fore.CYAN + f"\n[?] Do you want to configure {description}? (y/n): " + Style.RESET_ALL).strip().lower()
                            if skip == 'n' or skip == 'no':
                                print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                                continue
                            print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                            param_list = handler()
                            if param_list is not None:
                                command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_SINGLE_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Commands:" + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                    if cmd_type not in cmd_handlers or cmd_type == CMD_RESET_POP_UP:
                        print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                        continue
                    command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        _device_ip = response_data.get("IP", "Unknown IP")
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The server might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_ALL_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all parameters..." + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    try:
                        if cmd_type != CMD_RESET_POP_UP:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                _device_ip = response_data.get("IP", "Unknown IP")
                                system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                # --- check-only params (read-only) ---
                for cmd_type, description in [(CMD_FW_VERSION_CONFIG, "Firmware Version"),
                                             (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "Pop-Up Control Device Type")]:
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("All parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Health Check..." + Style.RESET_ALL)
                cmd_health_check_descriptions = {CMD_CHECK_DIVERT_X_ERROR: "Divert-X Error"}
                for cmd_type, description in cmd_health_check_descriptions.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            _device_ip = response_data.get("IP", "Unknown IP")
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("Health check complete")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type}. {description}" + Style.RESET_ALL)
                try:
                    conveyor_side = 5
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in motor_param_handlers:
                        print(Fore.RED + "[x] Invalid motor command type." + Style.RESET_ALL)
                        continue
                    param = motor_param_handlers[cmd_type]()
                    if param is not None:
                        command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                        send_can_command(sock, command)
                    else:
                        print(Fore.RED + "[x] Invalid input. Command not sent." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all motor parameters..." + Style.RESET_ALL)
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        user_input = input(Fore.CYAN + f"\n[?] Do you want to configure '{description}'? (y/n): " + Style.RESET_ALL).strip().lower()
                        if user_input in ['n', 'no']:
                            print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                            continue
                        print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                        try:
                            param = motor_param_handlers[cmd_type]()
                            if param is not None:
                                command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Available Motor Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Motor Check Command: " + Style.RESET_ALL))
                    if cmd_type != CMD_RESET_DEVICE:
                        if cmd_type not in motor_param_descriptions:
                            print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                            continue
                        command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Checking all motor parameters..." + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        try:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                system_code = response_data.get("SYSTEM_CODE", "Unknown")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON for {description}" + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All motor parameters checked")
                _pause()

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions.items():
                    print(Fore.GREEN + f"{int(cmd_type):02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    param = conveyor_param_handlers[cmd_type]()
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                    command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                    send_can_command(sock, command)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                for cmd_type, description in conveyor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE and cmd_type != CMD_UNIQUE_ADDRESS and cmd_type != CMD_ADDRESSING_MODE:
                        try:
                            print(Fore.GREEN + f"[?] Setting {description}..." + Style.RESET_ALL)
                            param = conveyor_param_handlers[cmd_type]()
                            command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                            send_can_command(sock, command)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Available Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Check Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions_check:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All conveyor card parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Motor Health Check..." + Style.RESET_ALL)
                try:
                    command = generate_command_with_flexibility(5, 0, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Motor health check complete")
                _pause()

            elif selection == SELECTION_CONVEYOR_CARD_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Conveyor Card Health Check..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4): ", range(1, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                try:
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Conveyor card health check complete")
                _pause()

            elif selection == SELECTION_EXIT:
                _rule("─", Fore.CYAN)
                print(Fore.GREEN + "  [✓] Session ended. Goodbye." + Style.RESET_ALL)
                _rule("─", Fore.CYAN)
                break

            elif selection == SELECTION_CONFIGURE_MOTOR_WITH_FILE:
                print(Fore.YELLOW + "\n[?] Select Motor Parameters Configuration File..." + Style.RESET_ALL)
                config = load_configuration_file()
                if not config:
                    print(Fore.RED + "[x] No configuration loaded or file invalid. Aborting." + Style.RESET_ALL)
                    continue
                if 'MotorParameters' not in config or not config['MotorParameters']:
                    print(Fore.RED + "[x] 'MotorParameters' key not found or empty in the selected configuration file. Cannot proceed." + Style.RESET_ALL)
                    continue
                print(Fore.GREEN + "[✓] Applying Motor Parameters from selected config file..." + Style.RESET_ALL)
                apply_motor_config(sock, config)

            elif selection == SELECTION_DOWNLOAD_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading DivertX configuration from device to JSON file..." + Style.RESET_ALL)
                download_config_to_file(sock)
                _pause()

            elif selection == SELECTION_DOWNLOAD_MOTOR_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading Motor Parameters from device to JSON file..." + Style.RESET_ALL)
                download_motor_config_to_file(sock)
                _pause()

            else:
                print(Fore.RED + "[x] Unknown option. Try again." + Style.RESET_ALL)

    except KeyboardInterrupt:
        print(Fore.RED + "\n  [✗] Interrupted by user." + Style.RESET_ALL)
    finally:
        sock.close()
        print(Fore.GREEN + "  [✓] Connection closed." + Style.RESET_ALL)
        _rule("─", Fore.CYAN)


if __name__ == "__main__":
    main()import socket
import json
import os
from tkinter import Tk, filedialog
from colorama import Fore, Back, Style, init
import time

# Initialize colorama
init(autoreset=False)

# ── Visual layer ─────────────────────────────────────────────────────────────
import re as _re
import shutil as _shutil

def _term_width():
    try:
        return _shutil.get_terminal_size((80, 24)).columns
    except Exception:
        return 80

_W     = max(62, min(78, _term_width()))     # total card width (incl. borders)
_INNER = _W - 2                              # printable width between borders

# Palette
_ACCENT = Fore.CYAN
_MUTE   = Fore.WHITE + Style.DIM
_OK     = Fore.GREEN
_WARN   = Fore.YELLOW
_BAD    = Fore.RED

_ANSI = _re.compile(r"\x1b\[[0-9;]*m")
def _vis(s):
    """Visible width of a string, ignoring ANSI colour codes."""
    return len(_ANSI.sub("", s))

def _clear():
    os.system("cls" if os.name == "nt" else "clear")

def _rule(char="─", color=Fore.CYAN):
    print(color + char * _W + Style.RESET_ALL)

# ── framed-card primitives ───────────────────────────────────────────────────
def _edge(left, right, color=_ACCENT):
    print(color + left + "─" * _INNER + right + Style.RESET_ALL)

def _sep(color=_ACCENT):
    print(color + "├" + "─" * _INNER + "┤" + Style.RESET_ALL)

def _row(text="", color=Fore.WHITE, indent=3):
    body = " " * indent + text
    pad  = max(0, _INNER - _vis(body))
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + body + " " * pad + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_center(text="", color=Fore.WHITE):
    left  = max(0, (_INNER - _vis(text)) // 2)
    right = max(0, _INNER - _vis(text) - left)
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + " " * left + text + " " * right + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_split(left_text, right_text, lcolor=Fore.WHITE, rcolor=Fore.WHITE, indent=3):
    gap = max(1, _INNER - indent - _vis(left_text) - _vis(right_text) - 2)
    print(_ACCENT + "│" + Style.RESET_ALL
          + lcolor + " " * indent + left_text + Style.RESET_ALL
          + " " * gap
          + rcolor + right_text + Style.RESET_ALL
          + "  " + _ACCENT + "│" + Style.RESET_ALL)

def _done(msg="Operation complete"):
    """Tidy success line (used outside the framed menu)."""
    print()
    print(_OK + Style.BRIGHT + "  ✓  " + msg + Style.RESET_ALL)

def _pause(msg="Press Enter to return to the menu"):
    """Wait for the user before the screen is cleared and the menu redrawn."""
    print()
    print(_MUTE + "  ↵  " + msg + " …" + Style.RESET_ALL)
    input()

_LOGO = [
    "██████╗ ██╗██╗   ██╗███████╗██████╗ ████████╗   ██╗  ██╗",
    "██╔══██╗██║██║   ██║██╔════╝██╔══██╗╚══██╔══╝   ╚██╗██╔╝",
    "██║  ██║██║██║   ██║█████╗  ██████╔╝   ██║        ╚███╔╝ ",
    "██║  ██║██║╚██╗ ██╔╝██╔══╝  ██╔══██╗   ██║        ██╔██╗ ",
    "██████╔╝██║ ╚████╔╝ ███████╗██║  ██║   ██║       ██╔╝ ██╗",
    "╚═════╝ ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═╝   ╚═╝       ╚═╝  ╚═╝",
]

def _banner():
    _clear()
    _edge("╭", "╮")
    _row_center("")
    if _vis(_LOGO[0]) <= _INNER:
        for ln in _LOGO:
            _row_center(ln, _ACCENT + Style.BRIGHT)
    else:
        _row_center("D I V E R T · X", _ACCENT + Style.BRIGHT)
    _row_center("")
    _row_split("Divert-X Configuration Tool", "v7", _MUTE, _WARN + Style.BRIGHT)
    _row_center("")
    _edge("╰", "╯")

def _section(label, color=_WARN):
    _row("")
    _row(label.upper(), color + Style.BRIGHT, indent=3)

def _print_menu(connected_to=""):
    _banner()
    _edge("╭", "╮")
    if connected_to:
        _row_split("●  Connected", connected_to, _OK + Style.BRIGHT, Fore.WHITE)
    else:
        _row_split("○  Not connected", "—", _BAD + Style.BRIGHT, _MUTE)
    _sep()
    groups = [
        ("Divert-X", _OK, [
            (1, "Set Parameter — Single"),
            (2, "Set Parameters — All"),
            (3, "Check Parameter — Single"),
            (4, "Check Parameters — All"),
            (5, "Health Check"),
        ]),
        ("Divert-X Motor", _ACCENT, [
            (6,  "Set Motor Parameter — Single"),
            (7,  "Set Motor Parameters — All"),
            (8,  "Check Motor Parameter — Single"),
            (9,  "Check Motor Parameters — All"),
            (10, "Motor Health Check"),
        ]),
        ("Conveyor Card", Fore.MAGENTA, [
            (11, "Set Parameter — Single"),
            (12, "Set Parameters — All"),
            (13, "Check Parameter — Single"),
            (14, "Check Parameters — All"),
            (15, "Health Check"),
        ]),
        ("File Operations", _WARN, [
            (16, "Configure Divert-X from Config File"),
            (17, "Configure Motor Parameters from Config File"),
            (18, "Download Divert-X Config  →  JSON"),
            (19, "Download Motor Config  →  JSON"),
        ]),
    ]
    for title, color, items in groups:
        _section(title, color)
        for k, v in items:
            _row(f"{k:>2}  ·  {v}", color, indent=5)
    _sep()
    _row(f"{20:>2}  ·  Exit", _BAD + Style.BRIGHT, indent=5)
    _edge("╰", "╯")

# === Constants ===
SELECTIONS = {
    1: "Divert-X: Set Parameter - Single",
    2: "Divert-X: Set Parameters - All",
    3: "Divert-X: Check Parameter - Single",
    4: "Divert-X: Check Parameters - All",
    5: "Divert-X: Health Check",
    6: "Divert-X: Set Motor Parameter - Single",
    7: "Divert-X: Set Motor Parameters - All",
    8: "Divert-X: Check Motor Parameter - Single",
    9: "Divert-X: Check Motor Parameters - All",
    10: "Divert-X: Motor Health Check",
    11: "Conveyor Card: Set Parameter - Single",
    12: "Conveyor Card: Set Parameters - All",
    13: "Conveyor Card: Check Parameter - Single",
    14: "Conveyor Card: Check Parameters - All",
    15: "Conveyor Card: Health Check",
    16: "Configure Divert-X using Config File",
    17: "Configure Motor Parameters using Config File",
    18: "Download DivertX Config to JSON File",
    19: "Download Motor Config to JSON File",
    20: "Exit"
}

SELECTION_SET_SINGLE_PARAM      = 1
SELECTION_SET_ALL_PARAM         = 2
SELECTION_CHECK_SINGLE_PARAM    = 3
SELECTION_CHECK_ALL_PARAM       = 4
SELECTION_SET_DIVERT_X_HEALTH_CHECK = 5
SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE   = 6
SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL      = 7
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE = 8
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL    = 9
SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK   = 10
SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE   = 11
SELECTION_SET_CONVEYOR_CARD_PARAM_ALL      = 12
SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE = 13
SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL    = 14
SELECTION_CONVEYOR_CARD_HEALTH_CHECK = 15
SELECTION_CONFIGURE_WITH_FILE = 16
SELECTION_CONFIGURE_MOTOR_WITH_FILE = 17
SELECTION_DOWNLOAD_CONFIG           = 18
SELECTION_DOWNLOAD_MOTOR_CONFIG     = 19
SELECTION_EXIT                  = 20

CMD_TYPE_CHECK_CONFIG	        = 0x04
CMD_TYPE_SET_CONFIG		        = 0x08
CMD_TYPE_POP_UP_MOTOR_CONTROL	= 0x09
CMD_TYPE_SET_POP_UP_CONFIG		= 0x0A
CMD_TYPE_CHECK_POP_UP_CONFIG	= 0x0B
CMD_TYPE_HEALTH_CHECK			= 0x0C
CMD_TYPE_OUTPUT_PIN_CHECK		= 0x0D

CMD_TYPE_CHECK_PARAM_RESPONSE	= 0x81

CMD_CAN_IN_OUT_CONFIG                       = 0x01
CMD_TOTE_DEFAULT_OUT_CONFIG                 = 0x02
CMD_WCS_RETRY_COUNTS_CONFIG                 = 0x03
CMD_CONVEYOR_MODE_CONFIG                    = 0x04
CMD_S1_CAN_ID_CONFIG                        = 0x05
CMD_S2_CAN_ID_CONFIG                        = 0x06
CMD_S3_CAN_ID_CONFIG                        = 0x07
CMD_S4_CAN_ID_CONFIG                        = 0x08
CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG    = 0x09
CMD_BARCODE_1_PORT_CONFIG                   = 0x0A
CMD_BARCODE_2_PORT_CONFIG                   = 0x0B
CMD_BARCODE_3_PORT_CONFIG                   = 0x0C
CMD_BARCODE_4_PORT_CONFIG                   = 0x0D
CMD_PARALLEL_TRANSFER_CONFIG                = 0x0E
CMD_TOTE_REJECTION_FLOW_CONFIG              = 0x0F
CMD_URL_CONFIG                              = 0x10
CMD_DIVERT_X_IP_CONFIG                      = 0x11
CMD_DIVERT_X_SUBNET_CONFIG                  = 0x12
CMD_DIVERT_X_GATEWAY_CONFIG                 = 0x13
CMD_DEST_IP_CONFIG                          = 0x14
CMD_DEST_PORT_CONFIG                        = 0x15
CMD_ETH_MASTER_CONFIG                       = 0x16
CMD_RESET_POP_UP                            = 0x17
CMD_S1_CAN_GATEWAY                          = 0x18
CMD_S2_CAN_GATEWAY                          = 0x19
CMD_S3_CAN_GATEWAY                          = 0x1A
CMD_S4_CAN_GATEWAY                          = 0x1B
CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY          = 0x1C
CMD_BARCODE_1_GATEWAY                       = 0x1D
CMD_BARCODE_2_GATEWAY                       = 0x1E
CMD_BARCODE_3_GATEWAY                       = 0x1F
CMD_BARCODE_4_GATEWAY                       = 0x20
CMD_POP_TYPE_CONFIG                         = 0x21
CMD_DEBUG_MODE_CONFIG                       = 0x22
CMD_DEBUG_DEVICE_IP_CONFIG                  = 0x23
CMD_DEBUG_DEVICE_PORT_CONFIG                = 0x24
CMD_S1_REVERSE_CMD                          = 0x25
CMD_S2_REVERSE_CMD                          = 0x26
CMD_S3_REVERSE_CMD                          = 0x27
CMD_S4_REVERSE_CMD                          = 0x28
CMD_S1_SLUG_FREE_DELAY_TIME                 = 0x29
CMD_S2_SLUG_FREE_DELAY_TIME                 = 0x2A
CMD_S3_SLUG_FREE_DELAY_TIME                 = 0x2B
CMD_S4_SLUG_FREE_DELAY_TIME                 = 0x2C
CMD_TOTE_RETRY_TIME                         = 0x2D
CMD_S1_TOTE_CENTRE_TIMEOUT                  = 0x2E
CMD_S2_TOTE_CENTRE_TIMEOUT                  = 0x2F
CMD_S3_TOTE_CENTRE_TIMEOUT                  = 0x30
CMD_S4_TOTE_CENTRE_TIMEOUT                  = 0x31
CMD_STORE_PARAMETER                         = 0x32
CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME  = 0x33
CMD_ETHERNET_LOG_PORT                       = 0x34
CMD_FW_VERSION_CONFIG                       = 0x35
# 0x36 reserved / unused
CMD_SET_MQTT_BROKER_IP                      = 0x37
CMD_ENABLE_TOTE_TRACKING                    = 0x38
CMD_SET_MQTT_BROKER_PORT                    = 0x39
CMD_SET_REQUEST_TOPIC                       = 0x3A
CMD_SET_RESPONSE_TOPIC                      = 0x3B
CMD_SET_SCADA_REQUEST_TOPIC                 = 0x3C
CMD_SET_SCADA_RESPONSE_TOPIC                = 0x3D
CMD_S1_ALT_OUT_DIR_CONFIG                   = 0x3E
CMD_S2_ALT_OUT_DIR_CONFIG                   = 0x3F
CMD_S3_ALT_OUT_DIR_CONFIG                   = 0x40
CMD_S4_ALT_OUT_DIR_CONFIG                   = 0x41
CMD_FORCE_DIV_TIMEOUT_CONFIG                = 0x42
CMD_FORCE_DIV_ENABLE_CONFIG                 = 0x43
CMD_S1_INPUT_RATIO_CONFIG                   = 0x44
CMD_S2_INPUT_RATIO_CONFIG                   = 0x45
CMD_S3_INPUT_RATIO_CONFIG                   = 0x46
CMD_S4_INPUT_RATIO_CONFIG                   = 0x47
CMD_S1_INRATIO_TIMER_CONFIG                 = 0x48
CMD_S2_INRATIO_TIMER_CONFIG                 = 0x49
CMD_S3_INRATIO_TIMER_CONFIG                 = 0x4A
CMD_S4_INRATIO_TIMER_CONFIG                 = 0x4B
CMD_S1_DEVICE_TYPE_CONFIG                   = 0x4C
CMD_S2_DEVICE_TYPE_CONFIG                   = 0x4D
CMD_S3_DEVICE_TYPE_CONFIG                   = 0x4E
CMD_S4_DEVICE_TYPE_CONFIG                   = 0x4F
CMD_POP_CTRL_DEVICE_TYPE_CONFIG             = 0x50   # check only (Pop-Up Ctrl is always AT Card)
CMD_DIVERTX_TAG_CONFIG                      = 0x51   # WES tag (4 ASCII decimal digits, 1-9999)
# --- Output-ratio wheel (Default_Output_Ratio mode) — new in v7 ------------
CMD_S1_OUTPUT_RATIO_CONFIG                  = 0x53   # per-port wheel weight, 0..25
CMD_S2_OUTPUT_RATIO_CONFIG                  = 0x54
CMD_S3_OUTPUT_RATIO_CONFIG                  = 0x55
CMD_S4_OUTPUT_RATIO_CONFIG                  = 0x56

RESP_TYPE_POP_CHECK_RESPONSE	= 0x8A
RESP_TYPE_HEALTH_CHECK			= 0x8B
RESP_TYPE_POP_UP_ERROR_GENERATION	= 0x8C
RESP_POP_UP_ANY_ERROR			= 0x01
RESP_POP_UP_CRATE_JAM_ERROR		= 0x02
CMD_SET_BOOT_MODE				= 0x65
CMD_CHECK_DIVERT_X_ERROR        = 0x01


# === Tri-Motor Variables ===
CMD_MOTOR_RPM					= 0x01
CMD_MOTOR_ACCELERATION			= 0x02
CMD_MOTOR_DECELERATION			= 0x03
CMD_MOTOR_DIRECTION				= 0x04
CMD_TOTAL_CARDS					= 0x05
CMD_CONVEYOR_MODE				= 0x06
CMD_STOP_TIME					= 0x07
CMD_EMPTY_STOP_TIME				= 0x08
CMD_ERROR_DESTINATION_ADDRESS	= 0x09
CMD_UNIQUE_ADDRESS				= 0x0A
CMD_ADDRESSING_MODE				= 0x0B
CMD_RESET_DEVICE				= 0x0C
CMD_MOTOR_OC					= 0x0D
CMD_DEBUG_MODE					= 0x0F
CMD_MOTOR_SUDDEN_STOP			= 0x10
CMD_MOTOR_UV					= 0x11
CMD_MOTOR_OV					= 0x12
CMD_CRATE_JAM_TIME				= 0x13
CMD_MOTOR_TICKS					= 0x14
CMD_MERGE_MODE					= 0x15
CMD_GRAVITY_MODE				= 0x16
CMD_RETRY_TIME					= 0x17
CMD_SLUG_CRATE_JAM_TICKS		= 0x18
CMD_SLUG_NEAR_BOX_TICKS			= 0x19
CMD_BOX_PASS_TIME_THRESHOLD		= 0x1A
CMD_CURRENT_PRINT				= 0x1B
CMD_VOLTAGE_PRINT				= 0x1C
CMD_RPM_PRINT					= 0x1D
CMD_CROSSOVER_MODE				= 0x1E
CMD_REVERSE_MODE				= 0x1F
CMD_SENSOR_MODE					= 0x20
CMD_STORE_PARAMS				= 0x21
CMD_LOG							= 0x22
CMD_MODBUS_MODE					= 0x23
CMD_FW_VERSION					= 0x24

# === Command Types Conveyor Card===
CMD_SET_RPM                         = 0x01
CMD_SET_ACCELERATION                = 0x02
CMD_SET_DECELERATION                = 0x03
CMD_SET_MOTOR_DIRECTION             = 0x04
CMD_SET_TOTAL_CARDS                 = 0x05
CMD_SET_CONVEYOR_MODE               = 0x06
CMD_SET_STOP_TIME                   = 0x07
CMD_SET_EMPTY_STOP_TIME             = 0x08
CMD_SET_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_SET_UNIQUE_ID                   = 0x0A
CMD_SET_ADDRESSING_MODE             = 0x0B
CMD_RESET_DEVICE                    = 0x0C
CMD_SET_MOTOR_ON_TH                 = 0x0D
CMD_SET_MOTOR_OFF_TH                = 0x0E
CMD_SET_DEBUG_MODE                  = 0x0F
CMD_SET_SUDDEN_STOP                 = 0x10
CMD_SET_LOW_VOLTAGE_TH              = 0x11
CMD_SET_HIGH_VOLTAGE_TH             = 0x12
CMD_SET_CRATE_JAM_TIME              = 0x13
CMD_SET_MOTOR_TICKS_TH              = 0x14
CMD_SET_MERGER_MODE                 = 0x15
CMD_SET_GRAVITY_MODE                = 0x16
CMD_SET_CAN_RETRY_TIME              = 0x17
CMD_SET_SLUG_CRATE_JAM_TICKS        = 0x18
CMD_SET_SLUG_NEAR_BOX_TICKS         = 0x19
CMD_SET_BOX_PASS_TIME_TH            = 0x1A
CMD_SET_CURRENT_PRINT               = 0x1B
CMD_SET_VOLTAGE_PRINT               = 0x1C
CMD_SET_RPM_PRINT                   = 0x1D
CMD_SET_CROSSOVER_MODE              = 0x1E
CMD_SET_REVERSE_MODE                = 0x1F
CMD_SET_SENSOR_MODE                 = 0x20
CMD_SET_STORE_PARAMETERS            = 0x21
CMD_SET_LOG_LEVEL                   = 0x22
CMD_SET_MODBUS_MODE                 = 0x23
CMD_SET_BAUDRATE                    = 0x24
CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME = 0x25
CMD_SET_DELAY_SLUG_FREE_TIME        = 0x26
CMD_SET_ERROR_SIGNAL_MODE           = 0x27
CMD_SET_RESET_SIGNAL_MODE           = 0x28
CMD_CAN_ADDRESS_COUNTER             = 0x29

CMD_CHECK_RPM                         = 0x01
CMD_CHECK_ACCELERATION                = 0x02
CMD_CHECK_DECELERATION                = 0x03
CMD_CHECK_MOTOR_DIRECTION             = 0x04
CMD_CHECK_TOTAL_CARDS                 = 0x05
CMD_CHECK_CONVEYOR_MODE               = 0x06
CMD_CHECK_STOP_TIME                   = 0x07
CMD_CHECK_EMPTY_STOP_TIME             = 0x08
CMD_CHECK_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_CHECK_MOTOR_ON_TH                 = 0x0A
CMD_CHECK_MOTOR_OFF_TH                = 0x0B
CMD_CHECK_DEBUG_MODE                  = 0x0C
CMD_CHECK_SUDDEN_STOP                 = 0x0D
CMD_CHECK_LOW_VOLTAGE_TH              = 0x0E
CMD_CHECK_HIGH_VOLTAGE_TH             = 0x0F
CMD_CHECK_CRATE_JAM_TIME              = 0x10
CMD_CHECK_MOTOR_TICKS_TH              = 0x11
CMD_CHECK_MERGER_MODE                 = 0x12
CMD_CHECK_GRAVITY_MODE                = 0x13
CMD_CHECK_CAN_RETRY_TIME              = 0x14
CMD_CHECK_SLUG_CRATE_JAM_TICKS        = 0x15
CMD_CHECK_SLUG_NEAR_BOX_TICKS         = 0x16
CMD_CHECK_BOX_PASS_TIME_TH            = 0x17
CMD_CHECK_CROSSOVER_MODE              = 0x18
CMD_CHECK_REVERSE_MODE                = 0x19
CMD_CHECK_SENSOR_MODE                 = 0x1A
CMD_CHECK_STORE_PARAMETERS            = 0x1B
CMD_CHECK_FIRMWARE_VERSION            = 0x1C
CMD_CHECK_LOG_LEVEL                   = 0x1E
CMD_CHECK_MODBUS_MODE                 = 0x1F
CMD_CHECK_BAUDRATE                    = 0x20
CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME = 0x21
CMD_CHECK_DELAY_SLUG_FREE_TIME        = 0x22
CMD_CHECK_ERROR_SIGNAL_MODE           = 0x23
CMD_CHECK_RESET_SIGNAL_MODE           = 0x24

# === Functions ===

def connect_to_server(ip, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((ip, port))
        print(Fore.GREEN + f"  [✓] Connected to {ip}:{port}" + Style.RESET_ALL)
        return sock
    except Exception as e:
        print(Fore.RED + f"  [✗] Connection error: {e}" + Style.RESET_ALL)
        return None

def send_can_command(sock, command):
    try:
        json_data = json.dumps({"SYSTEM_CODE": command})
        sock.sendall(json_data.encode("utf-8") + b'\n')
    except Exception as e:
        print(Fore.RED + f"[x] Sending error: {e}" + Style.RESET_ALL)

def display_msg_in_out_config(selection_type):
    messages = {
        SELECTION_SET_SINGLE_PARAM: "Set In/Out",
        SELECTION_CHECK_SINGLE_PARAM: "Check In/Out"
    }
    return messages.get(selection_type, "Unknown selection")

def get_validated_input(prompt, valid_range=None, input_type=int):
    while True:
        try:
            value = input_type(input(prompt).strip())
            if valid_range and value not in valid_range:
                print(f"[x] Invalid input! Must be one of {valid_range}.")
                continue
            return value
        except ValueError:
            print("[x] Invalid input! Must be a valid value.")

def get_in_out_params():
    try:
        print("\n[?] Enter In/Out values for S1 to S4 (0: None, 1: Out, 2: In)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_tote_flow_params():
    """
    Prompts the user to enter tote flow values for S1 to S4 and validates the input.
    Firmware Tote_Flow_Default_Config enum (typedefs.h):
        0 = WCS, 1 = Straight, 2 = Left, 3 = Right, 4 = I/O, 5 = Output Ratio.

    Returns:
        list: A list of integers representing the tote flow values for S1 to S4.
        None: If the input is invalid.
    """
    try:
        print("\n[?] Enter tote flow values for S1 to S4")
        print("    (0: WCS, 1: Straight, 2: Left, 3: Right, 4: I/O, 5: Output Ratio)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2, 3, 4, 5]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_network_params():
    try:
        ip_address = input("Enter: ").strip()
        ip_parts = ip_address.split(".")
        if len(ip_parts) == 4:
            ip_parts = [int(part) for part in ip_parts]
            if all(0 <= part <= 255 for part in ip_parts):
                return ip_parts
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None
    except ValueError:
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None

def get_ethernet_retry_time_param():
    try:
        print("\n[?] Enter value for ethernet retry count:")
        retry_time = int(input("Enter ethernet retry count: ").strip())
        return retry_time
    except ValueError:
        print("[x] Invalid input! Must be a valid integer.")
        return None

def get_parallel_transfer_params():
    try:
        print("\n[?] Enter parallel transfer values for S1 to S4 (0: Disable, 1: Enable)")
        params = []
        for i in range(4):
            while True:
                try:
                    value = int(input(f"S{i+1}: ").strip())
                    if value in [0, 1]:
                        params.append(value)
                        break
                    else:
                        print("[x] Invalid input! Must be 0 (Disable) or 1 (Enable).")
                except ValueError:
                    print("[x] Invalid input! Must be an integer.")
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type):
    prefix = f"{conveyor_side:02X}{card_id:02X}{decesion_type:02X}{cmd_type:02X}"

    if (decesion_type == CMD_TYPE_CHECK_POP_UP_CONFIG) or (decesion_type == CMD_TYPE_CHECK_CONFIG) or (decesion_type == CMD_TYPE_HEALTH_CHECK):
        return prefix
    else:
        try:
            if isinstance(param, list):
                if not param:
                    print("[x] Error: Parameter list is empty.")
                    return None
                param = [int(val) for val in param]
                special_cmd_types = {
                    CMD_CAN_IN_OUT_CONFIG,
                    CMD_TOTE_DEFAULT_OUT_CONFIG,
                    CMD_PARALLEL_TRANSFER_CONFIG,
                    CMD_TOTE_REJECTION_FLOW_CONFIG,
                }
                if cmd_type in special_cmd_types:
                    return f"{prefix}{''.join(f'{val:01X}' for val in param)}"
                else:
                    return f"{prefix}{''.join(f'{val:02X}' for val in param)}"
            elif isinstance(param, str):
                return f"{prefix}{param}"
            else:
                param = int(param)
                if (decesion_type == CMD_TYPE_SET_CONFIG and (conveyor_side >=1 and conveyor_side <= 4)):
                    special_cmd_types = {
                        CMD_SET_MOTOR_DIRECTION, CMD_SET_TOTAL_CARDS, CMD_SET_CONVEYOR_MODE,
                        CMD_SET_ERROR_DESTINATION_ADDRESS, CMD_SET_UNIQUE_ID, CMD_SET_ADDRESSING_MODE,
                        CMD_RESET_DEVICE, CMD_SET_MERGER_MODE, CMD_SET_GRAVITY_MODE,
                        CMD_SET_SLUG_NEAR_BOX_TICKS, CMD_SET_CURRENT_PRINT, CMD_SET_VOLTAGE_PRINT,
                        CMD_SET_RPM_PRINT, CMD_SET_CROSSOVER_MODE, CMD_SET_REVERSE_MODE,
                        CMD_SET_SENSOR_MODE, CMD_SET_STORE_PARAMETERS, CMD_SET_LOG_LEVEL,
                        CMD_SET_MODBUS_MODE, CMD_SET_BAUDRATE, CMD_SET_ERROR_SIGNAL_MODE,
                        CMD_SET_RESET_SIGNAL_MODE, CMD_CAN_ADDRESS_COUNTER,
                    }
                    if cmd_type in special_cmd_types:
                        return f"{prefix}{param:02X}"
                    else:
                        return f"{prefix}{param:04X}"
                else:
                    return f"{prefix}{param:04X}"
        except ValueError:
            print("[x] Error: param contains non-integer or invalid values.")
            return None

def parse_system_code(system_code):
    if len(system_code) < 12:
        print("[x] SYSTEM_CODE is too short to parse.")
        return

    prefix = system_code[0:4]
    conveyor_side = int(system_code[0:2], 16)
    response_type = system_code[4:6].upper()
    command_type = str(int(system_code[6:8].upper(), 16))
    additional_data = system_code[8:]

    if response_type == f"{RESP_TYPE_POP_CHECK_RESPONSE:02X}":
        command_types = {
            "1": "In/Out", "2": "Tote Flow", "3": "Ethernet Retry Count", "4": "Conveyor Mode",
            "5": "S1 CAN ID", "6": "S2 CAN ID", "7": "S3 CAN ID", "8": "S4 CAN ID",
            "9": "Divert-X Motor Control CAN ID",
            "10": "Barcode 1 Port", "11": "Barcode 2 Port", "12": "Barcode 3 Port", "13": "Barcode 4 Port",
            "14": "Parallel Transfer", "15": "Tote Rejection Flow", "16": "URL",
            "17": "Divert-X IP", "18": "Divert-X Subnet", "19": "Divert-X Gateway",
            "20": "Destination IP", "21": "Destination Port", "22": "Ethernet Master",
            "23": "Reset Pop-Up",
            "24": "S1 CAN Gateway", "25": "S2 CAN Gateway", "26": "S3 CAN Gateway", "27": "S4 CAN Gateway",
            "28": "Divert-X Motor Control Gateway",
            "29": "Barcode 1 Gateway", "30": "Barcode 2 Gateway", "31": "Barcode 3 Gateway", "32": "Barcode 4 Gateway",
            "33": "Pop-Up Type", "34": "Debug Mode", "35": "Debug Device IP", "36": "Debug Device Port",
            "37": "S1 Reverse Command", "38": "S2 Reverse Command", "39": "S3 Reverse Command", "40": "S4 Reverse Command",
            "41": "S1 Slug Free Delay Time", "42": "S2 Slug Free Delay Time",
            "43": "S3 Slug Free Delay Time", "44": "S4 Slug Free Delay Time",
            "45": "Tote Retry Time",
            "46": "S1 Tote Centre Timeout", "47": "S2 Tote Centre Timeout",
            "48": "S3 Tote Centre Timeout", "49": "S4 Tote Centre Timeout",
            "50": "Store Parameter", "51": "PLC Load Presence Feedback Update Time",
            "55": "Set MQTT Broker IP", "56": "Enable Tote Tracking", "57": "Set MQTT Broker Port",
            "58": "Set Request Topic", "59": "Set Response Topic",
            "52": "Ethernet Log Port", "53": "Firmware Version",
            "60": "SCADA Request Topic", "61": "SCADA Response Topic",
            "62": "S1 Alt Out Direction", "63": "S2 Alt Out Direction",
            "64": "S3 Alt Out Direction", "65": "S4 Alt Out Direction",
            "66": "Force Diversion Timeout", "67": "Force Diversion Enable",
            "68": "S1 Input Ratio", "69": "S2 Input Ratio", "70": "S3 Input Ratio", "71": "S4 Input Ratio",
            "72": "S1 In-Ratio Timer", "73": "S2 In-Ratio Timer", "74": "S3 In-Ratio Timer", "75": "S4 In-Ratio Timer",
            "76": "S1 Device Type", "77": "S2 Device Type", "78": "S3 Device Type", "79": "S4 Device Type",
            "80": "Pop-Up Control Device Type",
            "81": "Divert-X Tag Number",
            # 0x53-0x56 = 83..86 — Output-ratio wheel (Default_Output_Ratio mode)
            "83": "S1 Output Ratio", "84": "S2 Output Ratio",
            "85": "S3 Output Ratio", "86": "S4 Output Ratio",
        }

        if command_type == "1":  # In/Out
            config_map = {"0": "None", "1": "Out", "2": "In"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {config_map.get(char, 'Unknown')}")
        elif command_type == "2":  # Tote Flow  — includes 5 = Output Ratio
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "3":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "4":
            mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["5", "6", "7", "8", "9"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["10", "11", "12", "13"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "14":
            transfer_map = {"0": "Disable", "1": "Enable"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {transfer_map.get(char, 'Unknown')}")
        elif command_type == "15":  # Tote Rejection Flow
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "16":
            url_clean = "".join(ch for ch in additional_data if 32 <= ord(ch) < 127)
            print(f"URL: {url_clean if url_clean else '(not set)'}")
        elif command_type in ["17", "18", "19", "20", "35"]:
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "21":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "22":
            master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
            print(f"{command_types.get(command_type, 'Unknown')}: {master_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["24", "25", "26", "27"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["28", "29", "30", "31", "32"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type == "33":
            popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
            print(f"{command_types.get(command_type, 'Unknown')}: {popup_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "34":
            debug_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {debug_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "36":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["37", "38", "39", "40"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["41", "42", "43", "44"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "45":
            print(f"Tote Retry Time: {int(additional_data, 16)} ms")
        elif command_type in ["46", "47", "48", "49"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "50":
            print(f"{command_types.get(command_type, 'Unknown')}: {'Stored' if additional_data == '01' else 'Not Stored'}")
        elif command_type == "51":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "55":
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "56":
            tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {tracking_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "57":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "58":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "59":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "52":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "53":
            fw_val = int(additional_data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            fw_char = ""
            if len(additional_data) >= 8:
                try:
                    fw_char = " - " + bytes.fromhex(additional_data[4:8]).decode('ascii', errors='ignore').rstrip('\x00')
                except Exception:
                    pass
            print(f"{command_types.get(command_type, 'Unknown')}: {major}.{minor:02d}{fw_char}")
        elif command_type == "60":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "61":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["62", "63", "64", "65"]:
            dir_map = {"0": "None", "1": "S1", "2": "S2", "3": "S3", "4": "S4"}
            idx = int(command_type) - 61
            raw_val = int(additional_data, 16)
            print(f"{command_types.get(command_type, 'Unknown')} S{idx}: {dir_map.get(str(raw_val), str(raw_val))}")
        elif command_type == "66":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "67":
            enable_map = {"0": "Disable", "1": "Enable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {enable_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["68", "69", "70", "71"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["72", "73", "74", "75"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type in ["76", "77", "78", "79", "80"]:
            device_map = {"0": "None", "1": "AT Card", "2": "RollX"}
            print(f"{command_types.get(command_type, 'Unknown')}: {device_map.get(str(int(additional_data, 16)), str(int(additional_data, 16)))}")
        elif command_type == "81":
            try:
                print(f"{command_types.get(command_type, 'Unknown')}: {int(str(additional_data).strip())}")
            except Exception:
                print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["83", "84", "85", "86"]:  # S1-S4 Output Ratio (0..MAX_OUTPUT_RATIO)
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        else:
            print(f"[x] Unknown command type: {command_type}")
    elif response_type == f"{CMD_TYPE_CHECK_PARAM_RESPONSE:02X}":
        if (conveyor_side == 5):
            command_types = {
                str(CMD_MOTOR_RPM): "Motor RPM",
                str(CMD_MOTOR_ACCELERATION): "Acceleration",
                str(CMD_MOTOR_DECELERATION): "Deceleration",
                str(CMD_STOP_TIME): "Stop Time",
                str(CMD_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_MOTOR_OC): "Motor Overcurrent",
                str(CMD_MOTOR_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_MOTOR_UV): "Motor Undervoltage",
                str(CMD_MOTOR_OV): "Motor Overvoltage",
                str(CMD_MOTOR_TICKS): "Motor Ticks",
                str(CMD_STORE_PARAMS): "Store Parameters",
            }
            if command_type in command_types:
                print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
        else:
            command_types = {
                str(CMD_CHECK_RPM): "Motor RPM", str(CMD_CHECK_ACCELERATION): "Acceleration",
                str(CMD_CHECK_DECELERATION): "Deceleration", str(CMD_CHECK_MOTOR_DIRECTION): "Motor Direction",
                str(CMD_CHECK_TOTAL_CARDS): "Total Cards", str(CMD_CHECK_CONVEYOR_MODE): "Conveyor Mode",
                str(CMD_CHECK_STOP_TIME): "Stop Time", str(CMD_CHECK_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS): "Error Destination Address",
                str(CMD_CHECK_MOTOR_ON_TH): "Motor Overcurrent",
                str(CMD_CHECK_DEBUG_MODE): "Debug Mode", str(CMD_CHECK_MERGER_MODE): "Merger Mode",
                str(CMD_CHECK_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_CHECK_LOW_VOLTAGE_TH): "Motor Undervoltage",
                str(CMD_CHECK_HIGH_VOLTAGE_TH): "Motor Overvoltage",
                str(CMD_CHECK_CRATE_JAM_TIME): "Crate Jam Time",
                str(CMD_CHECK_SENSOR_MODE): "Sensor Mode",
                str(CMD_CHECK_STORE_PARAMETERS): "Store Parameters",
                str(CMD_CHECK_FIRMWARE_VERSION): "Firmware Version",
                str(CMD_CHECK_GRAVITY_MODE): "Gravity Mode",
                str(CMD_CHECK_CAN_RETRY_TIME): "Retry Time",
                str(CMD_CHECK_SLUG_CRATE_JAM_TICKS): "Slug Crate Jam Ticks",
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS): "Slug Near Box Ticks",
                str(CMD_CHECK_BOX_PASS_TIME_TH): "Box Pass Time Threshold",
                str(CMD_CHECK_CROSSOVER_MODE): "Crossover Mode",
                str(CMD_CHECK_MOTOR_TICKS_TH): "Motor Ticks",
                str(CMD_CHECK_LOG_LEVEL): "Log Level",
                str(CMD_CHECK_MODBUS_MODE): "Modbus Mode",
                str(CMD_CHECK_BAUDRATE): "Baudrate",
                str(CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME): "PLC Motor Control Stop Time",
                str(CMD_CHECK_DELAY_SLUG_FREE_TIME): "Delay Slug Free Time",
                str(CMD_CHECK_ERROR_SIGNAL_MODE): "Error Signal Mode",
                str(CMD_CHECK_RESET_SIGNAL_MODE): "Reset Signal Mode",
            }
            special_cmd_types = {
                str(CMD_CHECK_MOTOR_DIRECTION), str(CMD_CHECK_TOTAL_CARDS), str(CMD_CHECK_CONVEYOR_MODE),
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS), str(CMD_CHECK_SUDDEN_STOP),
                str(CMD_CHECK_MERGER_MODE), str(CMD_CHECK_GRAVITY_MODE),
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS), str(CMD_CHECK_DEBUG_MODE),
                str(CMD_CHECK_SENSOR_MODE), str(CMD_CHECK_STORE_PARAMETERS),
                str(CMD_CHECK_LOG_LEVEL), str(CMD_CHECK_MODBUS_MODE),
                str(CMD_CHECK_BAUDRATE), str(CMD_CHECK_ERROR_SIGNAL_MODE),
                str(CMD_CHECK_RESET_SIGNAL_MODE), str(CMD_CHECK_LOW_VOLTAGE_TH),
                str(CMD_CHECK_HIGH_VOLTAGE_TH), str(CMD_CHECK_CROSSOVER_MODE),
            }
            if command_type in command_types:
                if command_type in special_cmd_types:
                    if command_type == str(CMD_CHECK_MOTOR_DIRECTION):
                        direction_map = {"0": "Clockwise", "1": "Anti-Clockwise"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {direction_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_CONVEYOR_MODE):
                        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_MERGER_MODE):
                        merger_map = {"0": "Disable", "1": "Enable", "2": "Zippy Mode"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {merger_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_GRAVITY_MODE):
                        gravity_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {gravity_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_SENSOR_MODE):
                        sensor_map = {"0": "Dark", "1": "Light"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {sensor_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif (command_type == str(CMD_CHECK_STORE_PARAMETERS) or command_type == str(CMD_CHECK_LOG_LEVEL) or command_type == str(CMD_CHECK_MODBUS_MODE) or command_type == str(CMD_CHECK_DEBUG_MODE) or command_type == str(CMD_CHECK_SUDDEN_STOP) or command_type == str(CMD_CHECK_CROSSOVER_MODE)):
                        store_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {store_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_BAUDRATE):
                        baudrate_map = {"0": "9600", "1": "115200"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {baudrate_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_ERROR_SIGNAL_MODE):
                        error_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {error_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_RESET_SIGNAL_MODE):
                        reset_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {reset_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    else:
                        print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data[0:2], 16)}")
                else:
                    if (command_type == str(CMD_CHECK_FIRMWARE_VERSION)):
                        firmware_version = int(additional_data[0:2], 16)
                        fw_char = ""
                        if len(additional_data) >= 6:
                            try:
                                fw_char = " - " + bytes.fromhex(additional_data[2:6]).decode('ascii', errors='ignore').rstrip('\x00')
                            except Exception:
                                pass
                        print(f"{command_types.get(command_type, 'Unknown')}: {((firmware_version & 0xFF00)>> 8)}.{(firmware_version & 0x00FF)}{fw_char}")
                    else:
                        print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
    elif response_type == f"{RESP_TYPE_HEALTH_CHECK:02X}":
        health_check_map = {
            "0": "Healthy", "1": "Start Up Tote Error", "2": "Crate Jam Error",
            "3": "Tri Motor Error", "4": "Tote Misaligned Error",
            "5": "Extra Direction Error", "6": "CAN Heartbeat Error",
            "7": "No Direction Error",
        }
        print(f" Divert-X Health Check: {health_check_map.get(str(int(additional_data[0:5], 16)), 'Unknown')}")
    else:
        print(f"[x] Unknown response type: {response_type}")

def get_conveyor_side():
    valid_conveyor_side = [1, 2, 3, 4, 5]
    while True:
        try:
            conveyor_side = int(input(Fore.CYAN + "Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4, 5: Divert-X Motors): " + Style.RESET_ALL))
            if conveyor_side in valid_conveyor_side:
                return conveyor_side
            else:
                print(Fore.RED + f"[x] Invalid conveyor_side! Must be one of {valid_conveyor_side}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def get_motor_type():
    valid_motor_types = [1, 2, 3]
    while True:
        try:
            motor_type = int(input(Fore.CYAN + "Enter Motor Type (1: Roller, 2: Belt, 3: Lifter): " + Style.RESET_ALL))
            if motor_type in valid_motor_types:
                return motor_type
            else:
                print(Fore.RED + f"[x] Invalid motor type! Must be one of {valid_motor_types}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def load_configuration_file():
    """Open file dialog to select and load a configuration file."""
    try:
        root = Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        file_path = None
        try:
            file_path = filedialog.askopenfilename(
                title="Select Configuration File",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
        finally:
            root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected." + Style.RESET_ALL)
            return None
        try:
            with open(file_path, 'r') as f:
                config = json.load(f)
            print(Fore.BLUE + f"[✓] Configuration file '{os.path.basename(file_path)}' loaded successfully!" + Style.RESET_ALL)
            return config
        except json.JSONDecodeError:
            print(Fore.RED + f"[x] Error: Invalid JSON in file '{os.path.basename(file_path)}'" + Style.RESET_ALL)
            return None
        except Exception as e:
            print(Fore.RED + f"[x] Error reading file: {str(e)}" + Style.RESET_ALL)
            return None
    except Exception as e:
        print(Fore.RED + f"[x] Error: {str(e)}" + Style.RESET_ALL)
        return None

def format_config_value(value, indent=2):
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = []
        for k, v in value.items():
            if isinstance(v, dict):
                formatted_value = format_config_value(v, indent + 2)
                lines.append(f"{k}:{formatted_value}")
            else:
                lines.append(f"{k}: {v}")
        return '\n' + ' ' * indent + ('\n' + ' ' * indent).join(lines)
    return str(value)

def to_hex_str(val, length=4):
    return format(val, '0{}X'.format(length)).upper()

def apply_config(sock, config):
    """
    Apply configuration from a dictionary to the device.
    """
    if not config:
        print(Fore.RED + "[x] No configuration provided to apply." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Configuration ===" + Style.RESET_ALL + "\n")

    sections = [
        ('In/Out Configuration', [('InOut', '')]),
        ('Tote Flow', [('ToteFlow', '')]),
        ('Network Settings', [
            ('EthernetRetryCount', ''),
            ('DivertX', 'DivertX'),
            ('Destination', 'Destination'),
            ('EthernetMaster', '')
        ]),
        ('Conveyor Settings', [
            ('ConveyorMode', ''),
            ('PopUpType', ''),
            ('StoreParameter', '')
        ]),
        ('CAN Configuration', [
            ('CAN_ID', 'CAN IDs'),
            ('CANGateways', 'Gateways')
        ]),
        ('Barcode Settings', [('BarcodePorts', 'Ports')]),
        ('Transfer Settings', [
            ('ParallelTransfer', 'Parallel Transfer'),
            ('ToteRejectionFlow', 'Tote Rejection Flow')
        ]),
        ('Timing Settings', [
            ('SlugFreeDelayTime', 'Slug Free Delay Time'),
            ('ToteRetryTime', 'Tote Retry Time'),
            ('ToteCentreTimeout', 'Tote Centre Timeout'),
            ('PLCLoadPresenceFeedbackUpdateTime', 'PLC Load Presence Feedback Update Time')
        ]),
        ('Debug Settings', [('Debug', '')]),
        ('Reverse Commands', [('ReverseCommand', '')]),
        ('Multi-Lane / Device', [
            ('InputRatio', 'Input Ratio'),
            ('InRatioTimer', 'In-Ratio Timer (ms)'),
            ('OutputRatio', 'Output Ratio (Default_Output_Ratio wheel weight)'),
            ('DeviceType', 'Device Type'),
            ('DivertXTag', ''),
            ('EthernetLogPort', '')
        ])
    ]

    for section_name, section_items in sections:
        print(Fore.YELLOW + section_name + ":" + Style.RESET_ALL)
        section_has_content = False
        for key, display_name in section_items:
            if key in config:
                value = config[key]
                if value is not None:
                    section_has_content = True
                    if isinstance(value, dict):
                        if display_name:
                            print(f"  {display_name}:")
                            indent = '    '
                        else:
                            indent = '  '
                        for k, v in value.items():
                            print(f"{indent}{k}: {v}")
                    else:
                        print(f"  {key}: {value}")
        if section_has_content:
            print()

    if 'URLCheck' in config and 'Error' in config['URLCheck']:
        print(Fore.RED + "Note: URL Check Error - " + str(config['URLCheck']['Error']) + Style.RESET_ALL + "\n")

    while True:
        confirm = input(Fore.CYAN + "Do you want to apply this configuration? (yes/no): " + Style.RESET_ALL).strip().lower()
        if confirm in ['y', 'yes']:
            break
        elif confirm in ['n', 'no']:
            print(Fore.YELLOW + "[!] Configuration application cancelled." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending configuration commands..." + Style.RESET_ALL)

    # --- Store Parameter ENABLE (unlock EEPROM writes) ---
    cmd_store_enable = "00000A320001"
    print(Fore.MAGENTA + f"[CMD]  {cmd_store_enable} (Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
    send_can_command(sock, cmd_store_enable)
    time.sleep(0.3)

    # --- InOut ---
    inout_map = {'NONE': '0', 'OUT': '1', 'IN': '2'}
    inout = config.get('InOut', {})
    s1 = inout_map.get(str(inout.get('S1', 'None')).upper(), '0')
    s2 = inout_map.get(str(inout.get('S2', 'None')).upper(), '0')
    s3 = inout_map.get(str(inout.get('S3', 'None')).upper(), '0')
    s4 = inout_map.get(str(inout.get('S4', 'None')).upper(), '0')
    cmd_inout = f"00000A01{s1}{s2}{s3}{s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_inout} (InOut S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_inout)
    time.sleep(0.2)

    # --- ToteFlow (accepts 5 = Output Ratio) ---
    tote_flow_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    tote_flow = config.get('ToteFlow', {})
    tf_s1 = tote_flow_map.get(str(tote_flow.get('S1', 'WCS')).upper(), '0')
    tf_s2 = tote_flow_map.get(str(tote_flow.get('S2', 'WCS')).upper(), '0')
    tf_s3 = tote_flow_map.get(str(tote_flow.get('S3', 'WCS')).upper(), '0')
    tf_s4 = tote_flow_map.get(str(tote_flow.get('S4', 'WCS')).upper(), '0')
    cmd_tote_flow = f"00000A02{tf_s1}{tf_s2}{tf_s3}{tf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_tote_flow} (Tote Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_tote_flow)
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    eth_retry_count = int(config.get('EthernetRetryCount', 1))
    if not (1 <= eth_retry_count <= 255):
        print(Fore.YELLOW + f"[!] Invalid EthernetRetryCount '{eth_retry_count}', defaulting to 1." + Style.RESET_ALL)
        eth_retry_count = 1
    cmd_eth_retry = f"00000A03{eth_retry_count:04X}"
    print(Fore.BLUE + f"[CMD]  {cmd_eth_retry} (Ethernet Retry Count)" + Style.RESET_ALL)
    send_can_command(sock, cmd_eth_retry)
    time.sleep(0.2)

    # --- ConveyorMode ---
    conveyor_mode_map = {'SINGULATED': '1', 'SLUG': '2', 'DISABLE': '3'}
    conveyor_mode_value = str(config.get('ConveyorMode', 'Singulated')).upper()
    conveyor_mode_digit = conveyor_mode_map.get(conveyor_mode_value, '1')
    cmd_conveyor_mode = f"00000A04{conveyor_mode_digit.zfill(4)}"
    print(Fore.BLUE + f"[CMD]  {cmd_conveyor_mode} (Conveyor Mode: {conveyor_mode_value})" + Style.RESET_ALL)
    send_can_command(sock, cmd_conveyor_mode)
    time.sleep(0.2)

    # --- CAN IDs ---
    can_id_config = config.get('CAN_ID', {})
    can_id_cmds = [
        ('S1', '00000A05', 'Belt Clockwise'),
        ('S2', '00000A06', 'Roller Clockwise'),
        ('S3', '00000A07', 'Belt Anticlockwise'),
        ('S4', '00000A08', 'Roller Anticlockwise'),
        ('DivertXMotorControl', '00000A09', 'Motor Control'),
    ]
    for key, opcode, desc in can_id_cmds:
        can_id = int(can_id_config.get(key, 0))
        if not (1 <= can_id <= 255):
            print(Fore.YELLOW + f"[!] Invalid CAN ID for {desc} ({key}): '{can_id}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{can_id:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- BarcodePorts ---
    barcode_ports = config.get('BarcodePorts', {})
    barcode_cmds = [
        ('Barcode1', '00000A0A', 'Barcode Scanner 1'),
        ('Barcode2', '00000A0B', 'Barcode Scanner 2'),
        ('Barcode3', '00000A0C', 'Barcode Scanner 3'),
        ('Barcode4', '00000A0D', 'Barcode Scanner 4'),
    ]
    for key, opcode, desc in barcode_cmds:
        port_val = barcode_ports.get(key)
        if port_val is None:
            print(Fore.YELLOW + f"[!] No port value for {desc} ({key}), skipping." + Style.RESET_ALL)
            continue
        try:
            port_digit = int(port_val)
        except Exception:
            print(Fore.YELLOW + f"[!] Invalid port value for {desc} ({key}): '{port_val}', skipping." + Style.RESET_ALL)
            continue
        if not (1 <= port_digit <= 4):
            print(Fore.YELLOW + f"[!] Port value for {desc} ({key}) out of range: '{port_digit}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{port_digit:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ParallelTransfer ---
    parallel_transfer = config.get('ParallelTransfer', {})
    pt_map = {'ENABLE': '1', 'DISABLE': '0'}
    pt_s1 = pt_map.get(str(parallel_transfer.get('S1', 'Disable')).upper(), '0')
    pt_s2 = pt_map.get(str(parallel_transfer.get('S2', 'Disable')).upper(), '0')
    pt_s3 = pt_map.get(str(parallel_transfer.get('S3', 'Disable')).upper(), '0')
    pt_s4 = pt_map.get(str(parallel_transfer.get('S4', 'Disable')).upper(), '0')
    cmd_parallel_transfer = f"00000A0E{pt_s1}{pt_s2}{pt_s3}{pt_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_parallel_transfer} (Parallel Transfer S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_parallel_transfer)
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts 5 = Output Ratio same as ToteFlow) ---
    tote_rejection_flow = config.get('ToteRejectionFlow', {})
    trf_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    trf_s1 = trf_map.get(str(tote_rejection_flow.get('S1', 'WCS')).upper(), '0')
    trf_s2 = trf_map.get(str(tote_rejection_flow.get('S2', 'WCS')).upper(), '0')
    trf_s3 = trf_map.get(str(tote_rejection_flow.get('S3', 'WCS')).upper(), '0')
    trf_s4 = trf_map.get(str(tote_rejection_flow.get('S4', 'WCS')).upper(), '0')
    cmd_trf = f"00000A0F{trf_s1}{trf_s2}{trf_s3}{trf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_trf} (Tote Rejection Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_trf)
    time.sleep(0.2)

    # --- DivertX IP ---
    mb_ip = config.get('DivertX', {}).get('IP')
    if mb_ip:
        try:
            ip_parts = [int(part) for part in mb_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mbip = f"00000A11{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mbip} (DivertX IP {mb_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mbip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.IP value: '{mb_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.IP: '{mb_ip}', skipping." + Style.RESET_ALL)

    # --- DivertX Subnet ---
    subnet_mask = config.get('DivertX', {}).get('Subnet')
    if subnet_mask:
        try:
            subnet_parts = [int(part) for part in subnet_mask.strip().split('.')]
            if len(subnet_parts) == 4 and all(0 <= p <= 255 for p in subnet_parts):
                hex_subnet = ''.join(f'{p:02x}' for p in subnet_parts)
                cmd_subnet = f"00000A12{hex_subnet}"
                print(Fore.BLUE + f"[CMD]  {cmd_subnet} (Subnet Mask {subnet_mask})" + Style.RESET_ALL)
                send_can_command(sock, cmd_subnet)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Subnet value: '{subnet_mask}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Subnet: '{subnet_mask}', skipping." + Style.RESET_ALL)

    # --- DivertX Gateway ---
    gateway = config.get('DivertX', {}).get('Gateway')
    if gateway:
        try:
            gateway_parts = [int(part) for part in gateway.strip().split('.')]
            if len(gateway_parts) == 4 and all(0 <= p <= 255 for p in gateway_parts):
                hex_gateway = ''.join(f'{p:02x}' for p in gateway_parts)
                cmd_gateway = f"00000A13{hex_gateway}"
                print(Fore.BLUE + f"[CMD]  {cmd_gateway} (Gateway {gateway})" + Style.RESET_ALL)
                send_can_command(sock, cmd_gateway)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Gateway value: '{gateway}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Gateway: '{gateway}', skipping." + Style.RESET_ALL)

    # --- Destination IP ---
    dest_ip = config.get('Destination', {}).get('IP')
    if dest_ip:
        try:
            dest_ip_parts = [int(part) for part in dest_ip.strip().split('.')]
            if len(dest_ip_parts) == 4 and all(0 <= p <= 255 for p in dest_ip_parts):
                hex_dest_ip = ''.join(f'{p:02x}' for p in dest_ip_parts)
                cmd_dest_ip = f"00000A14{hex_dest_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_ip} (Destination IP {dest_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.IP value: '{dest_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.IP: '{dest_ip}', skipping." + Style.RESET_ALL)

    # --- Destination Port ---
    dest_port = config.get('Destination', {}).get('Port')
    if dest_port is not None:
        try:
            port_int = int(dest_port)
            if 0 <= port_int <= 65535:
                cmd_dest_port = f"00000A15{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_port} (Destination Port {dest_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.Port value: '{dest_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.Port: '{dest_port}', skipping." + Style.RESET_ALL)

    # --- EthernetMaster ---
    eth_master = config.get('EthernetMaster')
    if eth_master is not None:
        master_map = {'NO MASTER': '0', 'WCS': '1', 'PLC': '2'}
        master_digit = master_map.get(str(eth_master).upper(), '0')
        cmd_eth_master = f"00000A16{master_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_eth_master} (Ethernet Master: {eth_master})" + Style.RESET_ALL)
        send_can_command(sock, cmd_eth_master)
        time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = config.get('CANGateways', {})
    gateway_map = {'ENABLE': '1', 'DISABLE': '0'}
    gateway_cmds = [
        ('S2', '00000A18', 'Roller Clockwise'),
        ('S4', '00000A19', 'Roller Anticlockwise'),
        ('S1', '00000A1A', 'Belt Clockwise'),
        ('S3', '00000A1B', 'Belt Anticlockwise'),
        ('DivertXMotorControl', '00000A1C', 'Pop CAN'),
        ('Barcode1', '00000A1D', 'Barcode-1'),
        ('Barcode2', '00000A1E', 'Barcode-2'),
        ('Barcode3', '00000A1F', 'Barcode-3'),
        ('Barcode4', '00000A20', 'Barcode-4'),
    ]
    for key, opcode, desc in gateway_cmds:
        val = gateway_map.get(str(can_gateways.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Gateway {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- PopUpType ---
    pop_type_map = {'NINETY DEGREE': '1', 'DIVERTER LEFT': '2', 'DIVERTER RIGHT': '3', 'GATEWAY': '4'}
    pop_type_val = str(config.get('PopUpType', '')).strip()
    pop_type_digit = pop_type_map.get(pop_type_val.upper())
    if pop_type_digit:
        cmd_pop_type = f"00000A21{'000' + pop_type_digit}"
        print(Fore.BLUE + f"[CMD]  {cmd_pop_type} (PopUpType: {pop_type_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd_pop_type)
        time.sleep(0.2)
    elif pop_type_val:
        print(Fore.YELLOW + f"[!] Invalid PopUpType value: '{pop_type_val}', skipping." + Style.RESET_ALL)

    # --- Debug Mode ---
    debug_mode = config.get('Debug', {}).get('Mode')
    if debug_mode is not None:
        debug_mode_map = {'DISABLE': '0', 'UART': '1', 'ETHERNET': '3'}
        debug_digit = debug_mode_map.get(str(debug_mode).upper(), '0')
        cmd_debug_mode = f"00000A22{debug_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_debug_mode} (Debug Mode: {debug_mode})" + Style.RESET_ALL)
        send_can_command(sock, cmd_debug_mode)
        time.sleep(0.2)

    # --- Debug Device IP ---
    debug_ip = config.get('Debug', {}).get('DeviceIP')
    if debug_ip:
        try:
            debug_ip_parts = [int(part) for part in debug_ip.strip().split('.')]
            if len(debug_ip_parts) == 4 and all(0 <= p <= 255 for p in debug_ip_parts):
                hex_debug_ip = ''.join(f'{p:02x}' for p in debug_ip_parts)
                cmd_debug_ip = f"00000A23{hex_debug_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_ip} (Debug Device IP {debug_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DeviceIP value: '{debug_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DeviceIP: '{debug_ip}', skipping." + Style.RESET_ALL)

    # --- Debug Device Port ---
    debug_port = config.get('Debug', {}).get('DevicePort')
    if debug_port is not None:
        try:
            debug_port_int = int(debug_port)
            if 0 <= debug_port_int <= 65535:
                cmd_debug_port = f"00000A24{debug_port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_port} (Debug Device Port {debug_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DevicePort value: '{debug_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DevicePort: '{debug_port}', skipping." + Style.RESET_ALL)

    # --- ReverseCommand ---
    reverse_cmds = [
        ('S2', '00000A25', 'Roller Clockwise'),
        ('S4', '00000A26', 'Roller Anticlockwise'),
        ('S1', '00000A27', 'Belt Clockwise'),
        ('S3', '00000A28', 'Belt Anticlockwise'),
    ]
    reverse_map = {'ENABLE': '1', 'DISABLE': '0'}
    reverse_config = config.get('ReverseCommand', {})
    for key, opcode, desc in reverse_cmds:
        val = reverse_map.get(str(reverse_config.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Reverse {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.5)

    # --- SlugFreeDelayTime ---
    slug_delay_cmds = [
        ('S2', '00000A29', 'Roller Clockwise'),
        ('S4', '00000A2A', 'Roller Anticlockwise'),
        ('S1', '00000A2B', 'Belt Clockwise'),
        ('S3', '00000A2C', 'Belt Anticlockwise'),
    ]
    slug_delay_config = config.get('SlugFreeDelayTime', {})
    for key, opcode, desc in slug_delay_cmds:
        raw_val = str(slug_delay_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Slug Free Delay {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] SlugFreeDelayTime for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing SlugFreeDelayTime for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- ToteRetryTime ---
    tote_retry_raw = str(config.get('ToteRetryTime', '0 ms')).strip().lower()
    try:
        tote_retry_ms = int(tote_retry_raw.replace('ms', '').strip())
        if 0 <= tote_retry_ms <= 65535:
            cmd_tote_retry = f"00000A2D{tote_retry_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_tote_retry} (Tote Retry Time: {tote_retry_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_tote_retry)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ToteRetryTime out of range: '{tote_retry_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing ToteRetryTime: '{tote_retry_raw}', skipping." + Style.RESET_ALL)

    # --- ToteCentreTimeout ---
    tote_centre_cmds = [
        ('S2', '00000A2E', 'Roller Clockwise'),
        ('S4', '00000A2F', 'Roller Anticlockwise'),
        ('S1', '00000A30', 'Belt Clockwise'),
        ('S3', '00000A31', 'Belt Anticlockwise'),
    ]
    tote_centre_config = config.get('ToteCentreTimeout', {})
    for key, opcode, desc in tote_centre_cmds:
        raw_val = str(tote_centre_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Tote Centre Timeout {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] ToteCentreTimeout for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteCentreTimeout for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    plc_raw = str(config.get('PLCLoadPresenceFeedbackUpdateTime', '0 ms')).strip().lower()
    try:
        plc_ms = int(plc_raw.replace('ms', '').strip())
        if 0 <= plc_ms <= 65535:
            cmd_plc = f"00000A33{plc_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_plc} (PLC Load Presence Feedback Update Time: {plc_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_plc)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] PLCLoadPresenceFeedbackUpdateTime out of range: '{plc_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing PLCLoadPresenceFeedbackUpdateTime: '{plc_raw}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker IP ---
    mqtt_broker_ip = config.get('MQTTBroker', {}).get('IP')
    if mqtt_broker_ip:
        try:
            ip_parts = [int(part) for part in mqtt_broker_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mqtt_ip = f"00000A37{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_ip} (MQTT Broker IP {mqtt_broker_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.IP value: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.IP: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)

    # --- ToteTracking ---
    tote_tracking = config.get('ToteTracking', {}).get('Mode')
    if tote_tracking is not None:
        tracking_str_map = {'DISABLE': 0, 'CAN': 1, 'ETHERNET': 2}
        try:
            if isinstance(tote_tracking, str):
                tracking_mode = tracking_str_map.get(tote_tracking.upper(), 0)
            else:
                tracking_mode = int(tote_tracking)
            if 0 <= tracking_mode <= 2:
                mode_desc = {0: 'Disable', 1: 'CAN', 2: 'Ethernet'}.get(tracking_mode, 'Unknown')
                cmd_tote_tracking = f"00000A38{tracking_mode:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_tote_tracking} (Tote Tracking: {mode_desc})" + Style.RESET_ALL)
                send_can_command(sock, cmd_tote_tracking)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid ToteTracking.Mode value: '{tote_tracking}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteTracking.Mode: '{tote_tracking}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Port ---
    mqtt_broker_port = config.get('MQTTBroker', {}).get('Port')
    if mqtt_broker_port is not None:
        try:
            port_int = int(mqtt_broker_port)
            if 1 <= port_int <= 65535:
                cmd_mqtt_port = f"00000A39{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_port} (MQTT Broker Port {mqtt_broker_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.Port value: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.Port: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Request Topic ---
    mqtt_request_topic = config.get('MQTTBroker', {}).get('RequestTopic')
    if mqtt_request_topic:
        try:
            cmd_req_topic = f"00000A3A{mqtt_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_req_topic} (MQTT Request Topic: {mqtt_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_req_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Request Topic: '{mqtt_request_topic}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Response Topic ---
    mqtt_response_topic = config.get('MQTTBroker', {}).get('ResponseTopic')
    if mqtt_response_topic:
        try:
            cmd_resp_topic = f"00000A3B{mqtt_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_resp_topic} (MQTT Response Topic: {mqtt_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_resp_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Response Topic: '{mqtt_response_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Request Topic ---
    scada_request_topic = config.get('SCADATopics', {}).get('RequestTopic')
    if scada_request_topic:
        try:
            cmd_scada_req = f"00000A3C{scada_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_req} (SCADA Request Topic: {scada_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_req)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Request Topic: '{scada_request_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Response Topic ---
    scada_response_topic = config.get('SCADATopics', {}).get('ResponseTopic')
    if scada_response_topic:
        try:
            cmd_scada_resp = f"00000A3D{scada_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_resp} (SCADA Response Topic: {scada_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_resp)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Response Topic: '{scada_response_topic}', skipping." + Style.RESET_ALL)

    # --- AltOutDirection ---
    alt_out_dir = config.get('AltOutDirection', {})
    alt_out_cmds = [
        ('S1', '00000A3E'), ('S2', '00000A3F'), ('S3', '00000A40'), ('S4', '00000A41'),
    ]
    for key, opcode in alt_out_cmds:
        raw = str(alt_out_dir.get(key, '0')).strip()
        try:
            int_val = int(raw)
        except ValueError:
            print(Fore.YELLOW + f"[!] AltOutDirection {key} value '{raw}' is not a number, skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{int_val:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Alt Out Direction {key} -> S{int_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ForceDiversion Timeout ---
    force_div_timeout_raw = str(config.get('ForceDiversion', {}).get('Timeout', '0 ms')).strip().lower()
    try:
        fdt_ms = int(force_div_timeout_raw.replace('ms', '').strip())
        if 0 <= fdt_ms <= 65535:
            cmd_fdt = f"00000A42{fdt_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_fdt} (Force Diversion Timeout: {fdt_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_fdt)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ForceDiversion.Timeout out of range: '{fdt_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        pass

    # --- ForceDiversion Enable ---
    force_div_enable = config.get('ForceDiversion', {}).get('Enable')
    if force_div_enable is not None:
        fde_map = {'DISABLE': '0', 'ENABLE': '1'}
        fde_digit = fde_map.get(str(force_div_enable).upper(), '0')
        cmd_fde = f"00000A43{fde_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_fde} (Force Diversion Enable: {force_div_enable})" + Style.RESET_ALL)
        send_can_command(sock, cmd_fde)
        time.sleep(0.2)

    # --- Ethernet Log Port (0x34) ---
    eth_log_port = config.get('EthernetLogPort')
    if eth_log_port is not None:
        try:
            elp = int(eth_log_port)
            if 1 <= elp <= 65535:
                cmd_elp = f"00000A34{elp:04X}"
                print(Fore.BLUE + f"[CMD]  {cmd_elp} (Ethernet Log Port: {elp})" + Style.RESET_ALL)
                send_can_command(sock, cmd_elp)
                time.sleep(0.2)
        except Exception:
            pass

    # --- Input Ratio (0x44-0x47) ---
    input_ratio_cfg = config.get('InputRatio', {})
    for key, opcode in [('S1', '00000A44'), ('S2', '00000A45'), ('S3', '00000A46'), ('S4', '00000A47')]:
        val = input_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            iv = max(0, min(25, int(val)))
            cmd = f"{opcode}{iv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Input Ratio {key}: {iv})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer_cfg = config.get('InRatioTimer', {})
    for key, opcode in [('S1', '00000A48'), ('S2', '00000A49'), ('S3', '00000A4A'), ('S4', '00000A4B')]:
        val = inratio_timer_cfg.get(key)
        if val is None:
            continue
        try:
            tv = max(50, min(5000, int(str(val).lower().replace('ms', '').strip())))
            cmd = f"{opcode}{tv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (In-Ratio Timer {key}: {tv} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Device Type (0x4C-0x4F): 0=None 1=AT Card 2=RollX ---
    device_type_cfg = config.get('DeviceType', {})
    dtype_map = {'NONE': 0, 'AT CARD': 1, 'AT_CARD': 1, 'ROLLX': 2}
    for key, opcode in [('S1', '00000A4C'), ('S2', '00000A4D'), ('S3', '00000A4E'), ('S4', '00000A4F')]:
        val = device_type_cfg.get(key)
        if val is None:
            continue
        try:
            dv = dtype_map.get(str(val).upper().strip(), None)
            if dv is None:
                dv = max(0, min(2, int(val)))
            cmd = f"{opcode}{dv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Device Type {key}: {val})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Divert-X Tag Number (0x51): 4 ASCII DECIMAL digits ---
    divertx_tag = config.get('DivertXTag')
    if divertx_tag is not None:
        try:
            tag = max(1, min(9999, int(divertx_tag)))
            cmd_tag = f"00000A51{tag:04d}"
            print(Fore.BLUE + f"[CMD]  {cmd_tag} (Divert-X Tag Number: {tag})" + Style.RESET_ALL)
            send_can_command(sock, cmd_tag)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights, 0..MAX_OUTPUT_RATIO(25) ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio_cfg = config.get('OutputRatio', {})
    for key, opcode in [('S1', '00000A53'), ('S2', '00000A54'), ('S3', '00000A55'), ('S4', '00000A56')]:
        val = output_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            ov = max(0, min(25, int(val)))
            cmd = f"{opcode}{ov:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Output Ratio {key}: {ov})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- StoreParameter ---
    store_param = config.get('StoreParameter')
    if store_param is not None:
        store_digit = '1' if str(store_param).upper() in ('STORED', '1', 'ENABLE') else '0'
        cmd_store = f"00000A32{store_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_store} (Store Parameter: {store_param})" + Style.RESET_ALL)
        send_can_command(sock, cmd_store)
        time.sleep(0.2)

    return True


def apply_motor_config(sock, config):
    """Apply motor parameters (Roller/Belt/Lifter) from a config dict."""
    motor_type_id_map = {"Roller": 1, "Belt": 2, "Lifter": 3}

    # Motor param name → (cmd_code, is_4byte) mapping
    motor_param_cmd_map = {
        "MotorRPM":         (CMD_MOTOR_RPM,         True),
        "Acceleration":     (CMD_MOTOR_ACCELERATION, True),
        "Deceleration":     (CMD_MOTOR_DECELERATION, True),
        "StopTime":         (CMD_STOP_TIME,          True),
        "EmptyStopTime":    (CMD_EMPTY_STOP_TIME,    True),
        "MotorOvercurrent": (CMD_MOTOR_OC,           True),
        "MotorSuddenStop":  (CMD_MOTOR_SUDDEN_STOP,  False),
        "MotorUndervoltage":(CMD_MOTOR_UV,           False),
        "MotorOvervoltage": (CMD_MOTOR_OV,           False),
        "MotorTicks":       (CMD_MOTOR_TICKS,        True),
        "StoreParameters":  (CMD_STORE_PARAMS,       False),
    }

    conveyor_side = 5  # DivertX Motor side

    motor_params = None
    if config and isinstance(config, dict):
        motor_params = config.get('MotorParameters')
    if not motor_params:
        json_path = os.path.join(os.path.dirname(__file__), 'motor_parameters.json')
        try:
            with open(json_path, 'r') as f:
                file_data = json.load(f)
                motor_params = file_data.get('MotorParameters', {})
        except Exception as e:
            print(Fore.RED + f"[x] Failed to load motor_parameters.json: {e}" + Style.RESET_ALL)
            return False

    if not motor_params:
        print(Fore.RED + "[x] No motor parameters found to display." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Motor Parameters Configuration ===" + Style.RESET_ALL + "\n")

    def format_dict(d, indent=2):
        for key, value in d.items():
            if isinstance(value, dict):
                print(' ' * indent + Fore.YELLOW + f"{key}:" + Style.RESET_ALL)
                format_dict(value, indent + 2)
            else:
                print(' ' * indent + f"{key}: {value}")

    for motor_type_name, params in motor_params.items():
        print(Fore.GREEN + f"{motor_type_name}:" + Style.RESET_ALL)
        format_dict(params, indent=2)
        print()

    while True:
        user_input = input(Fore.CYAN + "Do you want to apply these motor parameters? (yes/no): " + Style.RESET_ALL).strip().lower()
        if user_input in ['y', 'yes']:
            break
        elif user_input in ['n', 'no']:
            print(Fore.YELLOW + "[!] Skipping motor parameter application." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending motor parameter commands..." + Style.RESET_ALL)

    for motor_type_name, params in motor_params.items():
        motor_type_id = motor_type_id_map.get(motor_type_name)
        if motor_type_id is None:
            print(Fore.YELLOW + f"[!] Unknown motor type '{motor_type_name}', skipping." + Style.RESET_ALL)
            continue

        print(Fore.YELLOW + f"\n[→] Applying {motor_type_name} motor parameters (type id={motor_type_id})..." + Style.RESET_ALL)

        # --- Store Parameter ENABLE for this motor type ---
        cmd_store_enable = generate_command_with_flexibility(conveyor_side, motor_type_id, 1, CMD_STORE_PARAMS, CMD_TYPE_SET_CONFIG)
        print(Fore.MAGENTA + f"  [CMD]  {cmd_store_enable} ({motor_type_name} Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
        send_can_command(sock, cmd_store_enable)
        time.sleep(0.3)

        for param_name, param_value in params.items():
            cmd_info = motor_param_cmd_map.get(param_name)
            if cmd_info is None:
                print(Fore.YELLOW + f"  [!] No command mapping for '{param_name}', skipping." + Style.RESET_ALL)
                continue

            cmd_code, is_4byte = cmd_info

            if isinstance(param_value, str) and 'Unknown' in param_value:
                print(Fore.YELLOW + f"  [!] Skipping '{param_name}' — value not available: {param_value}" + Style.RESET_ALL)
                continue

            try:
                int_val = int(param_value)
            except (ValueError, TypeError):
                print(Fore.YELLOW + f"  [!] Invalid value for '{param_name}': '{param_value}', skipping." + Style.RESET_ALL)
                continue

            command = generate_command_with_flexibility(conveyor_side, motor_type_id, int_val, cmd_code, CMD_TYPE_SET_CONFIG)
            print(Fore.BLUE + f"  [CMD]  {command} ({motor_type_name} {param_name}: {int_val})" + Style.RESET_ALL)
            send_can_command(sock, command)
            time.sleep(0.2)

    print(Fore.GREEN + "[✓] Motor parameters applied." + Style.RESET_ALL)
    return True


def download_config_to_file(sock):
    """Read DivertX config from the device (via check commands) and save to JSON."""
    config = {}

    def check_param(cmd_type):
        try:
            command = generate_command_with_flexibility(0, 0, None, cmd_type, CMD_TYPE_CHECK_POP_UP_CONFIG)
            send_can_command(sock, command)
            sock.settimeout(5)
            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
            response_data = json.loads(response)
            system_code = response_data.get("SYSTEM_CODE", "")
            if len(system_code) >= 8:
                return system_code[8:]
            return None
        except Exception as e:
            print(Fore.YELLOW + f"[!] Could not read cmd 0x{cmd_type:02X}: {e}" + Style.RESET_ALL)
            return None

    print(Fore.CYAN + "\n[→] Downloading DivertX configuration from device..." + Style.RESET_ALL)

    # --- InOut ---
    data = check_param(CMD_CAN_IN_OUT_CONFIG)
    if data:
        inout_map = {"0": "None", "1": "Out", "2": "In"}
        keys = ["S1", "S2", "S3", "S4"]
        config["InOut"] = {keys[i]: inout_map.get(data[i], "None") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_DEFAULT_OUT_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    data = check_param(CMD_WCS_RETRY_COUNTS_CONFIG)
    if data:
        try:
            config["EthernetRetryCount"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- ConveyorMode ---
    data = check_param(CMD_CONVEYOR_MODE_CONFIG)
    if data:
        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
        try:
            config["ConveyorMode"] = mode_map.get(str(int(data, 16)), "Singulated")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CAN_ID ---
    can_id = {}
    for cmd, key in [
        (CMD_S1_CAN_ID_CONFIG, "S1"), (CMD_S2_CAN_ID_CONFIG, "S2"),
        (CMD_S3_CAN_ID_CONFIG, "S3"), (CMD_S4_CAN_ID_CONFIG, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG, "DivertXMotorControl"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                can_id[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if can_id:
        config["CAN_ID"] = can_id

    # --- BarcodePorts ---
    barcode_ports = {}
    for cmd, key in [
        (CMD_BARCODE_1_PORT_CONFIG, "Barcode1"), (CMD_BARCODE_2_PORT_CONFIG, "Barcode2"),
        (CMD_BARCODE_3_PORT_CONFIG, "Barcode3"), (CMD_BARCODE_4_PORT_CONFIG, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                barcode_ports[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if barcode_ports:
        config["BarcodePorts"] = barcode_ports

    # --- ParallelTransfer ---
    data = check_param(CMD_PARALLEL_TRANSFER_CONFIG)
    if data:
        pt_map = {"0": "Disable", "1": "Enable"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ParallelTransfer"] = {keys[i]: pt_map.get(data[i], "Disable") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_REJECTION_FLOW_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteRejectionFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- DivertX IP / Subnet / Gateway ---
    divertx = {}
    for cmd, field in [
        (CMD_DIVERT_X_IP_CONFIG, "IP"),
        (CMD_DIVERT_X_SUBNET_CONFIG, "Subnet"),
        (CMD_DIVERT_X_GATEWAY_CONFIG, "Gateway"),
    ]:
        data = check_param(cmd)
        if data and len(data) >= 8:
            try:
                parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
                divertx[field] = ".".join(parts)
            except Exception:
                pass
        time.sleep(0.2)
    if divertx:
        config["DivertX"] = divertx

    # --- Destination IP / Port ---
    destination = {}
    data = check_param(CMD_DEST_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            destination["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEST_PORT_CONFIG)
    if data:
        try:
            destination["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if destination:
        config["Destination"] = destination

    # --- EthernetMaster ---
    data = check_param(CMD_ETH_MASTER_CONFIG)
    if data:
        master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
        try:
            config["EthernetMaster"] = master_map.get(str(int(data, 16)), "No Master")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = {}
    for cmd, key in [
        (CMD_S1_CAN_GATEWAY, "S1"), (CMD_S2_CAN_GATEWAY, "S2"),
        (CMD_S3_CAN_GATEWAY, "S3"), (CMD_S4_CAN_GATEWAY, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY, "DivertXMotorControl"),
        (CMD_BARCODE_1_GATEWAY, "Barcode1"), (CMD_BARCODE_2_GATEWAY, "Barcode2"),
        (CMD_BARCODE_3_GATEWAY, "Barcode3"), (CMD_BARCODE_4_GATEWAY, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                can_gateways[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                can_gateways[key] = "Disable"
        time.sleep(0.2)
    if can_gateways:
        config["CANGateways"] = can_gateways

    # --- PopUpType ---
    data = check_param(CMD_POP_TYPE_CONFIG)
    if data:
        popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
        try:
            config["PopUpType"] = popup_map.get(str(int(data, 16)), "")
        except Exception:
            pass
    time.sleep(0.2)

    # --- Debug ---
    debug = {}
    data = check_param(CMD_DEBUG_MODE_CONFIG)
    if data:
        debug_mode_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
        try:
            debug["Mode"] = debug_mode_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            debug["DeviceIP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_PORT_CONFIG)
    if data:
        try:
            debug["DevicePort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if debug:
        config["Debug"] = debug

    # --- ReverseCommand ---
    reverse_cmd = {}
    for cmd, key in [
        (CMD_S1_REVERSE_CMD, "S1"), (CMD_S2_REVERSE_CMD, "S2"),
        (CMD_S3_REVERSE_CMD, "S3"), (CMD_S4_REVERSE_CMD, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                reverse_cmd[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                reverse_cmd[key] = "Disable"
        time.sleep(0.2)
    if reverse_cmd:
        config["ReverseCommand"] = reverse_cmd

    # --- SlugFreeDelayTime ---
    slug_delay = {}
    for cmd, key in [
        (CMD_S1_SLUG_FREE_DELAY_TIME, "S1"), (CMD_S2_SLUG_FREE_DELAY_TIME, "S2"),
        (CMD_S3_SLUG_FREE_DELAY_TIME, "S3"), (CMD_S4_SLUG_FREE_DELAY_TIME, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                slug_delay[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if slug_delay:
        config["SlugFreeDelayTime"] = slug_delay

    # --- ToteRetryTime ---
    data = check_param(CMD_TOTE_RETRY_TIME)
    if data:
        try:
            config["ToteRetryTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- ToteCentreTimeout ---
    tote_centre = {}
    for cmd, key in [
        (CMD_S1_TOTE_CENTRE_TIMEOUT, "S1"), (CMD_S2_TOTE_CENTRE_TIMEOUT, "S2"),
        (CMD_S3_TOTE_CENTRE_TIMEOUT, "S3"), (CMD_S4_TOTE_CENTRE_TIMEOUT, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                tote_centre[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if tote_centre:
        config["ToteCentreTimeout"] = tote_centre

    # --- StoreParameter ---
    data = check_param(CMD_STORE_PARAMETER)
    if data:
        try:
            config["StoreParameter"] = "Stored" if int(data, 16) == 1 else "Not Stored"
        except Exception:
            pass
    time.sleep(0.2)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    data = check_param(CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME)
    if data:
        try:
            config["PLCLoadPresenceFeedbackUpdateTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- EthernetLogPort ---
    data = check_param(CMD_ETHERNET_LOG_PORT)
    if data:
        try:
            config["EthernetLogPort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- FirmwareVersion ---
    data = check_param(CMD_FW_VERSION_CONFIG)
    if data and len(data) >= 4:
        try:
            fw_val = int(data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            config["FirmwareVersion"] = f"{major}.{minor}"
        except Exception:
            pass
    time.sleep(0.2)

    # --- MQTTBroker ---
    mqtt_broker = {}
    data = check_param(CMD_SET_MQTT_BROKER_IP)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            mqtt_broker["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_MQTT_BROKER_PORT)
    if data:
        try:
            mqtt_broker["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_REQUEST_TOPIC)
    if data:
        mqtt_broker["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_RESPONSE_TOPIC)
    if data:
        mqtt_broker["ResponseTopic"] = data
    time.sleep(0.2)
    if mqtt_broker:
        config["MQTTBroker"] = mqtt_broker

    # --- SCADATopics ---
    scada = {}
    data = check_param(CMD_SET_SCADA_REQUEST_TOPIC)
    if data:
        scada["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_SCADA_RESPONSE_TOPIC)
    if data:
        scada["ResponseTopic"] = data
    time.sleep(0.2)
    if scada:
        config["SCADATopics"] = scada

    # --- ToteTracking ---
    data = check_param(CMD_ENABLE_TOTE_TRACKING)
    if data:
        tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
        try:
            config["ToteTracking"] = {"Mode": tracking_map.get(str(int(data, 16)), "Disable")}
        except Exception:
            pass
    time.sleep(0.2)

    # --- AltOutDirection ---
    alt_out = {}
    for cmd, key in [
        (CMD_S1_ALT_OUT_DIR_CONFIG, "S1"), (CMD_S2_ALT_OUT_DIR_CONFIG, "S2"),
        (CMD_S3_ALT_OUT_DIR_CONFIG, "S3"), (CMD_S4_ALT_OUT_DIR_CONFIG, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                alt_out[key] = str(int(data, 16))
            except Exception:
                alt_out[key] = "0"
        time.sleep(0.2)
    if alt_out:
        config["AltOutDirection"] = alt_out

    # --- ForceDiversion ---
    force_div = {}
    data = check_param(CMD_FORCE_DIV_TIMEOUT_CONFIG)
    if data:
        try:
            force_div["Timeout"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_FORCE_DIV_ENABLE_CONFIG)
    if data:
        enable_map = {"0": "Disable", "1": "Enable"}
        try:
            force_div["Enable"] = enable_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    if force_div:
        config["ForceDiversion"] = force_div

    # --- Input Ratio (0x44-0x47) ---
    input_ratio = {}
    for cmd, key in [(CMD_S1_INPUT_RATIO_CONFIG, "S1"), (CMD_S2_INPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_INPUT_RATIO_CONFIG, "S3"), (CMD_S4_INPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                input_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if input_ratio:
        config["InputRatio"] = input_ratio

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer = {}
    for cmd, key in [(CMD_S1_INRATIO_TIMER_CONFIG, "S1"), (CMD_S2_INRATIO_TIMER_CONFIG, "S2"),
                     (CMD_S3_INRATIO_TIMER_CONFIG, "S3"), (CMD_S4_INRATIO_TIMER_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                inratio_timer[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if inratio_timer:
        config["InRatioTimer"] = inratio_timer

    # --- Device Type (0x4C-0x4F + Pop-Up Ctrl 0x50) ---
    dtype_name = {0: "None", 1: "AT Card", 2: "RollX"}
    device_type = {}
    for cmd, key in [(CMD_S1_DEVICE_TYPE_CONFIG, "S1"), (CMD_S2_DEVICE_TYPE_CONFIG, "S2"),
                     (CMD_S3_DEVICE_TYPE_CONFIG, "S3"), (CMD_S4_DEVICE_TYPE_CONFIG, "S4"),
                     (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "PopUpControl")]:
        data = check_param(cmd)
        if data is not None:
            try:
                device_type[key] = dtype_name.get(int(data, 16), str(int(data, 16)))
            except Exception:
                pass
        time.sleep(0.2)
    if device_type:
        config["DeviceType"] = device_type

    # --- Divert-X Tag Number (0x51): read-back is DECIMAL (%04u) ---
    data = check_param(CMD_DIVERTX_TAG_CONFIG)
    if data is not None:
        try:
            config["DivertXTag"] = int(str(data).strip())
        except Exception:
            pass
    time.sleep(0.2)

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio = {}
    for cmd, key in [(CMD_S1_OUTPUT_RATIO_CONFIG, "S1"), (CMD_S2_OUTPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_OUTPUT_RATIO_CONFIG, "S3"), (CMD_S4_OUTPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                output_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if output_ratio:
        config["OutputRatio"] = output_ratio

    # ── Save to file via file dialog ──────────────────────────────────────────
    print(Fore.GREEN + "\n[✓] Configuration downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save DivertX Config JSON",
            defaultextension=".json",
            initialfile="divertx-config.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Configuration not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(config, f, indent=2)
        print(Fore.GREEN + f"[✓] DivertX config saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 16 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save config file: {e}" + Style.RESET_ALL)
        return False


def download_motor_config_to_file(sock):
    """Read Roller/Belt/Lifter motor params from the device and save to JSON."""
    motor_params = {}
    motor_types = {1: "Roller", 2: "Belt", 3: "Lifter"}
    conveyor_side = 5

    motor_check_cmds = [
        (CMD_MOTOR_RPM,         "MotorRPM"),
        (CMD_MOTOR_ACCELERATION,"Acceleration"),
        (CMD_MOTOR_DECELERATION,"Deceleration"),
        (CMD_STOP_TIME,         "StopTime"),
        (CMD_EMPTY_STOP_TIME,   "EmptyStopTime"),
        (CMD_MOTOR_OC,          "MotorOvercurrent"),
        (CMD_MOTOR_SUDDEN_STOP, "MotorSuddenStop"),
        (CMD_MOTOR_UV,          "MotorUndervoltage"),
        (CMD_MOTOR_OV,          "MotorOvervoltage"),
        (CMD_MOTOR_TICKS,       "MotorTicks"),
        (CMD_STORE_PARAMS,      "StoreParameters"),
    ]

    print(Fore.CYAN + "\n[->] Downloading Motor Parameters from device..." + Style.RESET_ALL)

    for motor_type_id, motor_type_name in motor_types.items():
        print(Fore.YELLOW + f"\n[?] Reading {motor_type_name} motor parameters..." + Style.RESET_ALL)
        params = {}

        for cmd_type, param_name in motor_check_cmds:
            try:
                command = generate_command_with_flexibility(conveyor_side, motor_type_id, None, cmd_type, CMD_TYPE_CHECK_CONFIG)
                send_can_command(sock, command)
                sock.settimeout(5)
                response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                try:
                    response_data = json.loads(response)
                    system_code = response_data.get("SYSTEM_CODE", "")
                    if len(system_code) >= 8:
                        additional_data = system_code[8:]
                        try:
                            value = int(additional_data, 16)
                            params[param_name] = value
                            print(Fore.GREEN + f"  [OK] {param_name}: {value}" + Style.RESET_ALL)
                        except Exception:
                            params[param_name] = f"Unknown command type in response: {cmd_type}"
                            print(Fore.YELLOW + f"  [!] {param_name}: parse error" + Style.RESET_ALL)
                    else:
                        params[param_name] = f"Unknown command type in response: {cmd_type}"
                        print(Fore.YELLOW + f"  [!] {param_name}: short response" + Style.RESET_ALL)
                except json.JSONDecodeError:
                    params[param_name] = f"Unknown command type in response: {cmd_type}"
                    print(Fore.YELLOW + f"  [!] {param_name}: JSON decode error" + Style.RESET_ALL)
            except Exception as e:
                params[param_name] = f"Unknown command type in response: {cmd_type}"
                print(Fore.YELLOW + f"  [!] {param_name}: {e}" + Style.RESET_ALL)
            time.sleep(0.2)

        motor_params[motor_type_name] = params

    result = {"MotorParameters": motor_params}

    print(Fore.GREEN + "\n[OK] Motor parameters downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save Motor Parameters JSON",
            defaultextension=".json",
            initialfile="motor_parameters.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Motor parameters not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(result, f, indent=2)
        print(Fore.GREEN + f"[OK] Motor parameters saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 17 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save motor parameters file: {e}" + Style.RESET_ALL)
        return False


def main():
    _banner()
    _edge("╭", "╮")
    _row("CONNECTION SETUP", _ACCENT + Style.BRIGHT)
    _edge("╰", "╯")
    print()
    ip = input(Fore.WHITE + "  Server IP    " + _MUTE + "›  " + Style.RESET_ALL).strip()
    while True:
        try:
            port = int(input(Fore.WHITE + "  Server Port  " + _MUTE + "›  " + Style.RESET_ALL).strip())
            break
        except ValueError:
            print(Fore.RED + "  [✗] Invalid port — must be a number." + Style.RESET_ALL)

    print(Fore.YELLOW + f"\n  [→] Connecting to {ip}:{port} ..." + Style.RESET_ALL)
    sock = connect_to_server(ip, port)
    if not sock:
        print(Fore.RED + "  [✗] Connection failed. Exiting." + Style.RESET_ALL)
        return
    _rule("─", Fore.CYAN)

    # ── Divert-X (Pop-Up) parameter handlers ──────────────────────────────
    cmd_handlers = {
        CMD_CAN_IN_OUT_CONFIG: get_in_out_params,
        CMD_TOTE_DEFAULT_OUT_CONFIG: get_tote_flow_params,
        CMD_WCS_RETRY_COUNTS_CONFIG: lambda: get_validated_input(
            "Enter ethernet retry count (0 : 5): ", valid_range=range(0, 6)),
        CMD_CONVEYOR_MODE_CONFIG: lambda: get_validated_input(
            "Enter conveyor mode (1: Singulated, 2: Slug, 3: Disable): ", valid_range=range(1, 4)),
        CMD_S1_CAN_ID_CONFIG: lambda: get_validated_input("Enter S1 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S2_CAN_ID_CONFIG: lambda: get_validated_input("Enter S2 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S3_CAN_ID_CONFIG: lambda: get_validated_input("Enter S3 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S4_CAN_ID_CONFIG: lambda: get_validated_input("Enter S4 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: lambda: get_validated_input(
            "Enter Divert-X Motor Control CAN ID (1 : 255) : ", valid_range=range(1, 255)),
        CMD_BARCODE_1_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 1 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_2_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 2 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_3_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 3 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_4_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 4 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_PARALLEL_TRANSFER_CONFIG: get_parallel_transfer_params,
        CMD_TOTE_REJECTION_FLOW_CONFIG: get_tote_flow_params,
        CMD_URL_CONFIG: lambda: input("Enter URL: ").strip(),
        CMD_DIVERT_X_IP_CONFIG: get_network_params,
        CMD_DIVERT_X_SUBNET_CONFIG: get_network_params,
        CMD_DIVERT_X_GATEWAY_CONFIG: get_network_params,
        CMD_DEST_IP_CONFIG: get_network_params,
        CMD_DEST_PORT_CONFIG: lambda: get_validated_input("Enter destination port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_ETH_MASTER_CONFIG: lambda: get_validated_input(
            "Enter ethernet master (0: No Master, 1: WCS, 2: PLC): ", valid_range=range(0, 3)),
        CMD_RESET_POP_UP: lambda: get_validated_input("Enter reset pop up (1: Reset): ", valid_range=[1]),
        CMD_S1_CAN_GATEWAY: lambda: get_validated_input("Enter S1 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_CAN_GATEWAY: lambda: get_validated_input("Enter S2 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_CAN_GATEWAY: lambda: get_validated_input("Enter S3 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_CAN_GATEWAY: lambda: get_validated_input("Enter S4 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: lambda: get_validated_input(
            "Enter Divert-X Motor Control Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_1_GATEWAY: lambda: get_validated_input("Enter Barcode 1 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_2_GATEWAY: lambda: get_validated_input("Enter Barcode 2 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_3_GATEWAY: lambda: get_validated_input("Enter Barcode 3 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_4_GATEWAY: lambda: get_validated_input("Enter Barcode 4 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_POP_TYPE_CONFIG: lambda: get_validated_input(
            "Enter Pop Up Type (1: Ninety Degree, 2: Diverter Left, 3: Diverter Right, 4: Gateway): ",
            valid_range=range(0, 5)),
        CMD_DEBUG_MODE_CONFIG: lambda: get_validated_input(
            "Enter Debug Mode (0: Disable, 1: UART, 3: Ethernet): ", valid_range=[0, 1, 3]),
        CMD_DEBUG_DEVICE_IP_CONFIG: get_network_params,
        CMD_DEBUG_DEVICE_PORT_CONFIG: lambda: get_validated_input("Enter Debug Device Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_S1_REVERSE_CMD: lambda: get_validated_input("Enter S1 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_REVERSE_CMD: lambda: get_validated_input("Enter S2 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_REVERSE_CMD: lambda: get_validated_input("Enter S3 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_REVERSE_CMD: lambda: get_validated_input("Enter S4 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S1_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S1 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S2 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S3 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S4 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_TOTE_RETRY_TIME: lambda: get_validated_input("Enter Tote Retry Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S1_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S1 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S2 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S3 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S4 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_STORE_PARAMETER: lambda: get_validated_input("Enter Store Parameter (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: lambda: get_validated_input(
            "Enter PLC Load Presence Feedback Update Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_SET_MQTT_BROKER_IP: get_network_params,
        CMD_SET_MQTT_BROKER_PORT: lambda: get_validated_input("Enter MQTT Broker Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_REQUEST_TOPIC: lambda: input("Enter MQTT Request Topic: ").strip(),
        CMD_SET_RESPONSE_TOPIC: lambda: input("Enter MQTT Response Topic: ").strip(),
        CMD_ENABLE_TOTE_TRACKING: lambda: get_validated_input(
            "Enter Tote Tracking Mode (0: Disable, 1: CAN, 2: Ethernet): ", valid_range=range(0, 3)),
        CMD_ETHERNET_LOG_PORT: lambda: get_validated_input("Enter Ethernet Log Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_SCADA_REQUEST_TOPIC: lambda: input("Enter MQTT SCADA Request Topic: ").strip(),
        CMD_SET_SCADA_RESPONSE_TOPIC: lambda: input("Enter MQTT SCADA Response Topic: ").strip(),
        CMD_S1_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S1 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S2_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S2 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S3_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S3 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S4_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S4 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_FORCE_DIV_TIMEOUT_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Timeout (0 : 65535) ms: ", valid_range=range(0, 65536)),
        CMD_FORCE_DIV_ENABLE_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Enable (0: Disable, 1: Enable): ", valid_range=[0, 1]),
        CMD_S1_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S1_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S1 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S2_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S2 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S3_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S3 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S4_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S4 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S1_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S1 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S2_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S2 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S3_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S3 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S4_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S4 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_DIVERTX_TAG_CONFIG: lambda: f"{get_validated_input('Enter Divert-X Tag Number (1 : 9999): ', valid_range=range(1, 10000)):04d}",
        # NEW in v7: Output-ratio wheel weights (Default_Output_Ratio mode) — 0..MAX_OUTPUT_RATIO
        CMD_S1_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
    }

    cmd_descriptions = {
        CMD_CAN_IN_OUT_CONFIG: "In/Out",
        CMD_TOTE_DEFAULT_OUT_CONFIG: "Tote Flow",
        CMD_WCS_RETRY_COUNTS_CONFIG: "Ethernet Retry Count",
        CMD_CONVEYOR_MODE_CONFIG: "Conveyor Mode",
        CMD_S1_CAN_ID_CONFIG: "S1 CAN ID",
        CMD_S2_CAN_ID_CONFIG: "S2 CAN ID",
        CMD_S3_CAN_ID_CONFIG: "S3 CAN ID",
        CMD_S4_CAN_ID_CONFIG: "S4 CAN ID",
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: "Divert-X Motor Control CAN ID",
        CMD_BARCODE_1_PORT_CONFIG: "Barcode 1 Port",
        CMD_BARCODE_2_PORT_CONFIG: "Barcode 2 Port",
        CMD_BARCODE_3_PORT_CONFIG: "Barcode 3 Port",
        CMD_BARCODE_4_PORT_CONFIG: "Barcode 4 Port",
        CMD_PARALLEL_TRANSFER_CONFIG: "Parallel Transfer",
        CMD_TOTE_REJECTION_FLOW_CONFIG: "Tote Rejection Flow",
        CMD_URL_CONFIG: "URL",
        CMD_DIVERT_X_IP_CONFIG: "Divert-X IP",
        CMD_DIVERT_X_SUBNET_CONFIG: "Divert-X Subnet",
        CMD_DIVERT_X_GATEWAY_CONFIG: "Divert-X Gateway",
        CMD_DEST_IP_CONFIG: "Destination IP",
        CMD_DEST_PORT_CONFIG: "Destination Port",
        CMD_ETH_MASTER_CONFIG: "Ethernet Master",
        CMD_RESET_POP_UP: "Reset Pop-Up",
        CMD_S1_CAN_GATEWAY: "S1 CAN Gateway",
        CMD_S2_CAN_GATEWAY: "S2 CAN Gateway",
        CMD_S3_CAN_GATEWAY: "S3 CAN Gateway",
        CMD_S4_CAN_GATEWAY: "S4 CAN Gateway",
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: "Divert-X Motor Control Gateway",
        CMD_BARCODE_1_GATEWAY: "Barcode 1 Gateway",
        CMD_BARCODE_2_GATEWAY: "Barcode 2 Gateway",
        CMD_BARCODE_3_GATEWAY: "Barcode 3 Gateway",
        CMD_BARCODE_4_GATEWAY: "Barcode 4 Gateway",
        CMD_POP_TYPE_CONFIG: "Pop-Up Type",
        CMD_DEBUG_MODE_CONFIG: "Debug Mode",
        CMD_DEBUG_DEVICE_IP_CONFIG: "Debug Device IP",
        CMD_DEBUG_DEVICE_PORT_CONFIG: "Debug Device Port",
        CMD_S1_REVERSE_CMD: "S1 Reverse Command",
        CMD_S2_REVERSE_CMD: "S2 Reverse Command",
        CMD_S3_REVERSE_CMD: "S3 Reverse Command",
        CMD_S4_REVERSE_CMD: "S4 Reverse Command",
        CMD_S1_SLUG_FREE_DELAY_TIME: "S1 Slug Free Delay Time",
        CMD_S2_SLUG_FREE_DELAY_TIME: "S2 Slug Free Delay Time",
        CMD_S3_SLUG_FREE_DELAY_TIME: "S3 Slug Free Delay Time",
        CMD_S4_SLUG_FREE_DELAY_TIME: "S4 Slug Free Delay Time",
        CMD_TOTE_RETRY_TIME: "Tote Retry Time",
        CMD_S1_TOTE_CENTRE_TIMEOUT: "S1 Tote Centre Timeout",
        CMD_S2_TOTE_CENTRE_TIMEOUT: "S2 Tote Centre Timeout",
        CMD_S3_TOTE_CENTRE_TIMEOUT: "S3 Tote Centre Timeout",
        CMD_S4_TOTE_CENTRE_TIMEOUT: "S4 Tote Centre Timeout",
        CMD_STORE_PARAMETER: "Store Parameter",
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: "PLC Load Presence Feedback Update Time",
        CMD_SET_MQTT_BROKER_IP: "Set MQTT Broker IP",
        CMD_SET_MQTT_BROKER_PORT: "Set MQTT Broker Port",
        CMD_SET_REQUEST_TOPIC: "Set Request Topic",
        CMD_SET_RESPONSE_TOPIC: "Set Response Topic",
        CMD_ENABLE_TOTE_TRACKING: "Enable Tote Tracking",
        CMD_ETHERNET_LOG_PORT: "Ethernet Log Port",
        CMD_SET_SCADA_REQUEST_TOPIC: "Set SCADA Request Topic",
        CMD_SET_SCADA_RESPONSE_TOPIC: "Set SCADA Response Topic",
        CMD_S1_ALT_OUT_DIR_CONFIG: "S1 Alt Out Direction",
        CMD_S2_ALT_OUT_DIR_CONFIG: "S2 Alt Out Direction",
        CMD_S3_ALT_OUT_DIR_CONFIG: "S3 Alt Out Direction",
        CMD_S4_ALT_OUT_DIR_CONFIG: "S4 Alt Out Direction",
        CMD_FORCE_DIV_TIMEOUT_CONFIG: "Force Diversion Timeout",
        CMD_FORCE_DIV_ENABLE_CONFIG: "Force Diversion Enable",
        CMD_S1_INPUT_RATIO_CONFIG: "S1 Input Ratio",
        CMD_S2_INPUT_RATIO_CONFIG: "S2 Input Ratio",
        CMD_S3_INPUT_RATIO_CONFIG: "S3 Input Ratio",
        CMD_S4_INPUT_RATIO_CONFIG: "S4 Input Ratio",
        CMD_S1_INRATIO_TIMER_CONFIG: "S1 In-Ratio Timer",
        CMD_S2_INRATIO_TIMER_CONFIG: "S2 In-Ratio Timer",
        CMD_S3_INRATIO_TIMER_CONFIG: "S3 In-Ratio Timer",
        CMD_S4_INRATIO_TIMER_CONFIG: "S4 In-Ratio Timer",
        CMD_S1_DEVICE_TYPE_CONFIG: "S1 Device Type",
        CMD_S2_DEVICE_TYPE_CONFIG: "S2 Device Type",
        CMD_S3_DEVICE_TYPE_CONFIG: "S3 Device Type",
        CMD_S4_DEVICE_TYPE_CONFIG: "S4 Device Type",
        CMD_DIVERTX_TAG_CONFIG: "Divert-X Tag Number",
        # NEW in v7:
        CMD_S1_OUTPUT_RATIO_CONFIG: "S1 Output Ratio",
        CMD_S2_OUTPUT_RATIO_CONFIG: "S2 Output Ratio",
        CMD_S3_OUTPUT_RATIO_CONFIG: "S3 Output Ratio",
        CMD_S4_OUTPUT_RATIO_CONFIG: "S4 Output Ratio",
    }

    # ── Motor parameter handlers / descriptions ──────────────────────────
    motor_param_handlers = {
        CMD_MOTOR_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_MOTOR_ACCELERATION: lambda: get_validated_input("Enter Acceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DECELERATION: lambda: get_validated_input("Enter Deceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_STOP_TIME: lambda: get_validated_input("Enter Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_MOTOR_OC: lambda: get_validated_input("Enter Overcurrent Threshold (1000–15000): ", range(1000, 15001)),
        CMD_MOTOR_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_MOTOR_UV: lambda: get_validated_input("Enter Undervoltage Threshold (3–22): ", range(3, 23)),
        CMD_MOTOR_OV: lambda: get_validated_input("Enter Overvoltage Threshold (22-30): ", range(22, 31)),
        CMD_MOTOR_TICKS: lambda: get_validated_input("Enter Ticks (0–65500): ", range(0, 65501)),
        CMD_STORE_PARAMS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
    }

    motor_param_descriptions = {
        CMD_MOTOR_RPM: "Motor RPM",
        CMD_MOTOR_ACCELERATION: "Acceleration",
        CMD_MOTOR_DECELERATION: "Deceleration",
        CMD_STOP_TIME: "Stop Time",
        CMD_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_RESET_DEVICE: "Reset Device",
        CMD_MOTOR_OC: "Motor Overcurrent",
        CMD_MOTOR_SUDDEN_STOP: "Motor Sudden Stop",
        CMD_MOTOR_UV: "Motor Undervoltage",
        CMD_MOTOR_OV: "Motor Overvoltage",
        CMD_MOTOR_TICKS: "Motor Ticks",
        CMD_STORE_PARAMS: "Store Parameters",
    }

    # ── Conveyor-card parameter handlers / descriptions ─────────────────
    conveyor_param_descriptions = {
        CMD_SET_RPM: "Motor RPM", CMD_SET_ACCELERATION: "Acceleration",
        CMD_SET_DECELERATION: "Deceleration", CMD_SET_MOTOR_DIRECTION: "Motor Direction",
        CMD_SET_TOTAL_CARDS: "Total Cards", CMD_SET_CONVEYOR_MODE: "Conveyor Mode",
        CMD_SET_STOP_TIME: "Stop Time", CMD_SET_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_SET_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_SET_UNIQUE_ID: "Unique ID", CMD_SET_ADDRESSING_MODE: "Addressing Mode",
        CMD_RESET_DEVICE: "Reset Device", CMD_SET_MOTOR_ON_TH: "Motor On Threshold",
        CMD_SET_DEBUG_MODE: "Debug Mode", CMD_SET_SUDDEN_STOP: "Sudden Stop",
        CMD_SET_LOW_VOLTAGE_TH: "Low Voltage Threshold", CMD_SET_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_SET_CRATE_JAM_TIME: "Crate Jam Time", CMD_SET_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_SET_MERGER_MODE: "Merger Mode", CMD_SET_GRAVITY_MODE: "Gravity Mode",
        CMD_SET_CAN_RETRY_TIME: "CAN Retry Time", CMD_SET_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_SET_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_SET_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_SET_CURRENT_PRINT: "Current Print", CMD_SET_VOLTAGE_PRINT: "Voltage Print",
        CMD_SET_RPM_PRINT: "RPM Print", CMD_SET_CROSSOVER_MODE: "Crossover Mode",
        CMD_SET_REVERSE_MODE: "Reverse Mode", CMD_SET_SENSOR_MODE: "Sensor Mode",
        CMD_SET_STORE_PARAMETERS: "Store Parameters", CMD_SET_LOG_LEVEL: "Log Level",
        CMD_SET_MODBUS_MODE: "Modbus Mode", CMD_SET_BAUDRATE: "Baudrate",
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_SET_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_SET_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_SET_RESET_SIGNAL_MODE: "Reset Signal Mode",
    }

    conveyor_param_descriptions_check = {
        CMD_CHECK_RPM: "Motor RPM", CMD_CHECK_ACCELERATION: "Acceleration",
        CMD_CHECK_DECELERATION: "Deceleration", CMD_CHECK_MOTOR_DIRECTION: "Motor Direction",
        CMD_CHECK_TOTAL_CARDS: "Total Cards", CMD_CHECK_CONVEYOR_MODE: "Conveyor Mode",
        CMD_CHECK_STOP_TIME: "Stop Time", CMD_CHECK_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_CHECK_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_CHECK_MOTOR_ON_TH: "Motor On Threshold",
        CMD_CHECK_DEBUG_MODE: "Debug Mode", CMD_CHECK_SUDDEN_STOP: "Sudden Stop",
        CMD_CHECK_LOW_VOLTAGE_TH: "Low Voltage Threshold",
        CMD_CHECK_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_CHECK_CRATE_JAM_TIME: "Crate Jam Time",
        CMD_CHECK_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_CHECK_MERGER_MODE: "Merger Mode", CMD_CHECK_GRAVITY_MODE: "Gravity Mode",
        CMD_CHECK_CAN_RETRY_TIME: "CAN Retry Time",
        CMD_CHECK_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_CHECK_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_CHECK_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_CHECK_CROSSOVER_MODE: "Crossover Mode",
        CMD_CHECK_REVERSE_MODE: "Reverse Mode", CMD_CHECK_SENSOR_MODE: "Sensor Mode",
        CMD_CHECK_STORE_PARAMETERS: "Store Parameters",
        CMD_CHECK_FIRMWARE_VERSION: "Firmware Version",
        CMD_CHECK_LOG_LEVEL: "Log Level", CMD_CHECK_MODBUS_MODE: "Modbus Mode",
        CMD_CHECK_BAUDRATE: "Baudrate",
        CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_CHECK_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_CHECK_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_CHECK_RESET_SIGNAL_MODE: "Reset Signal Mode"
    }

    conveyor_param_handlers = {
        CMD_SET_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_SET_ACCELERATION: lambda: get_validated_input("Enter Acceleration (250–10000): ", range(250, 10001)),
        CMD_SET_DECELERATION: lambda: get_validated_input("Enter Deceleration (250–10000): ", range(250, 10001)),
        CMD_SET_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_SET_STOP_TIME: lambda: get_validated_input("Enter Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_ERROR_DESTINATION_ADDRESS: lambda: get_validated_input("Enter Error Destination Address (0–255): ", range(0, 256)),
        CMD_SET_UNIQUE_ID: lambda: get_validated_input("Enter Unique ID (0–255): ", range(0, 256)),
        CMD_SET_ADDRESSING_MODE: lambda: get_validated_input("Enter Addressing Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_SET_TOTAL_CARDS: lambda: get_validated_input("Enter Total Cards (0–255): ", range(0, 256)),
        CMD_SET_CONVEYOR_MODE: lambda: get_validated_input("Enter Conveyor Mode (1: Singulated, 2: Slug, 3: Disable): ", range(1, 4)),
        CMD_SET_MOTOR_ON_TH: lambda: get_validated_input("Enter Motor On Threshold (0–10000): ", range(0, 10001)),
        CMD_SET_DEBUG_MODE: lambda: get_validated_input("Enter Debug Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOW_VOLTAGE_TH: lambda: get_validated_input("Enter Low Voltage Threshold (3–22): ", range(3, 23)),
        CMD_SET_HIGH_VOLTAGE_TH: lambda: get_validated_input("Enter High Voltage Threshold (22-30): ", range(22, 31)),
        CMD_SET_CRATE_JAM_TIME: lambda: get_validated_input("Enter Crate Jam Time (0–60000): ", range(0, 60001)),
        CMD_SET_MOTOR_TICKS_TH: lambda: get_validated_input("Enter Motor Ticks Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_MERGER_MODE: lambda: get_validated_input("Enter Merger Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_GRAVITY_MODE: lambda: get_validated_input("Enter Gravity Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CAN_RETRY_TIME: lambda: get_validated_input("Enter CAN Retry Time (0–65535): ", range(0, 65536)),
        CMD_SET_SLUG_CRATE_JAM_TICKS: lambda: get_validated_input("Enter Slug Crate Jam Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_SLUG_NEAR_BOX_TICKS: lambda: get_validated_input("Enter Slug Near Box Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_BOX_PASS_TIME_TH: lambda: get_validated_input("Enter Box Pass Time Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_CURRENT_PRINT: lambda: get_validated_input("Enter Current Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_VOLTAGE_PRINT: lambda: get_validated_input("Enter Voltage Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_RPM_PRINT: lambda: get_validated_input("Enter RPM Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CROSSOVER_MODE: lambda: get_validated_input("Enter Crossover Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_REVERSE_MODE: lambda: get_validated_input("Enter Reverse Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SENSOR_MODE: lambda: get_validated_input("Enter Sensor Mode (0: Dark, 1: Light): ", [0, 1]),
        CMD_SET_STORE_PARAMETERS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOG_LEVEL: lambda: get_validated_input("Enter Log Level (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_MODBUS_MODE: lambda: get_validated_input("Enter Modbus Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_BAUDRATE: lambda: get_validated_input("Enter Baudrate (0: 9600, 1: 115200): ", [0, 1]),
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: lambda: get_validated_input("Enter PLC Motor Control Stop Time (0–65535): ", range(0, 65536)),
        CMD_SET_DELAY_SLUG_FREE_TIME: lambda: get_validated_input("Enter Delay Slug Free Time (0–65535): ", range(0, 65536)),
        CMD_SET_ERROR_SIGNAL_MODE: lambda: get_validated_input("Enter Error Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
        CMD_SET_RESET_SIGNAL_MODE: lambda: get_validated_input("Enter Reset Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
    }

    try:
        while True:
            _print_menu(connected_to=f"{ip}:{port}")

            try:
                selection = int(input(Fore.CYAN + Style.BRIGHT + "\n  ❯  Select option  " + Fore.WHITE + Style.DIM + "›  " + Style.RESET_ALL))

                # File-driven configuration
                if selection == SELECTION_CONFIGURE_WITH_FILE:
                    config = load_configuration_file()
                    if config:
                        print(Fore.BLUE + "[✓] Configuration loaded successfully!" + Style.RESET_ALL)
                        print(Fore.YELLOW + "\n[!] Applying configuration to the device..." + Style.RESET_ALL)
                        if apply_config(sock, config):
                            print(Fore.GREEN + "[✓] Configuration applied successfully!" + Style.RESET_ALL)
                            time.sleep(0.2)
                            print(Fore.MAGENTA + "[SYS]  Resetting..." + Style.RESET_ALL)
                            send_can_command(sock, '00000a170001')
                        else:
                            print(Fore.RED + "[x] Failed to apply configuration" + Style.RESET_ALL)
                    continue
            except ValueError:
                print(Fore.RED + "  [✗] Invalid selection — enter a number." + Style.RESET_ALL)
                continue

            if selection == SELECTION_SET_SINGLE_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                print(Fore.GREEN + "1. In/Out" + Style.RESET_ALL)
                print(Fore.GREEN + "2. Tote Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "3. Ethernet Retry Count" + Style.RESET_ALL)
                print(Fore.GREEN + "4. Conveyor Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "5. S1 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "6. S2 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "7. S3 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "8. S4 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "9. Divert-X Motor Control CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "10. Barcode 1 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "11. Barcode 2 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "12. Barcode 3 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "13. Barcode 4 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "14. Parallel Transfer" + Style.RESET_ALL)
                print(Fore.GREEN + "15. Tote Rejection Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "16. URL" + Style.RESET_ALL)
                print(Fore.GREEN + "17. Divert-X IP" + Style.RESET_ALL)
                print(Fore.GREEN + "18. Divert-X Subnet" + Style.RESET_ALL)
                print(Fore.GREEN + "19. Divert-X Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "20. Destination IP" + Style.RESET_ALL)
                print(Fore.GREEN + "21. Destination Port" + Style.RESET_ALL)
                print(Fore.GREEN + "22. Ethernet Master" + Style.RESET_ALL)
                print(Fore.GREEN + "23. Reset Pop Up" + Style.RESET_ALL)
                print(Fore.GREEN + "24. S1 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "25. S2 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "26. S3 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "27. S4 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "28. Divert-X Motor Control Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "29. Barcode 1 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "30. Barcode 2 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "31. Barcode 3 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "32. Barcode 4 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "33. Pop Up Type" + Style.RESET_ALL)
                print(Fore.GREEN + "34. Debug Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "35. Debug Device IP" + Style.RESET_ALL)
                print(Fore.GREEN + "36. Debug Device Port" + Style.RESET_ALL)
                print(Fore.GREEN + "37. S1 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "38. S2 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "39. S3 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "40. S4 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "41. S1 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "42. S2 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "43. S3 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "44. S4 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "45. Tote Retry Time" + Style.RESET_ALL)
                print(Fore.GREEN + "46. S1 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "47. S2 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "48. S3 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "49. S4 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "50. Store Parameter" + Style.RESET_ALL)
                print(Fore.GREEN + "51. PLC Load Presence Feedback Update Time" + Style.RESET_ALL)
                print(Fore.GREEN + "52. Ethernet Log Port" + Style.RESET_ALL)
                print(Fore.GREEN + "55. Set MQTT Broker IP" + Style.RESET_ALL)
                print(Fore.GREEN + "57. Set MQTT Broker Port" + Style.RESET_ALL)
                print(Fore.GREEN + "58. Set MQTT Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "59. Set MQTT Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "60. Set SCADA Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "61. Set SCADA Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "62. S1 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "63. S2 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "64. S3 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "65. S4 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "66. Force Diversion Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "67. Force Diversion Enable" + Style.RESET_ALL)
                print(Fore.GREEN + "56. Enable Tote Tracking" + Style.RESET_ALL)
                print(Fore.GREEN + "68. S1 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "69. S2 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "70. S3 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "71. S4 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "72. S1 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "73. S2 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "74. S3 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "75. S4 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "76. S1 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "77. S2 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "78. S3 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "79. S4 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "81. Divert-X Tag Number" + Style.RESET_ALL)
                # NEW in v7 — Output-ratio wheel (Default_Output_Ratio mode)
                print(Fore.GREEN + "83. S1 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "84. S2 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "85. S3 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "86. S4 Output Ratio" + Style.RESET_ALL)

                cmd_type = int(input(Fore.CYAN + "Enter Config Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                param_list = None

                if cmd_type in cmd_handlers:
                    param_list = cmd_handlers[cmd_type]()
                else:
                    print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                    continue

                if param_list is not None:
                    command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                    if cmd_type == 50:
                        print(Fore.BLUE + f"[CMD] Sending Store Parameter command: {command}" + Style.RESET_ALL)
                    send_can_command(sock, command)
                else:
                    print(Fore.RED + "[x] Invalid parameters. Command not sent." + Style.RESET_ALL)

            elif selection == SELECTION_SET_ALL_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all parameters..." + Style.RESET_ALL)
                for cmd_type, handler in cmd_handlers.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        try:
                            description = cmd_descriptions.get(cmd_type, f"Unknown Command Type {cmd_type:02X}")
                            skip = input(Fore.CYAN + f"\n[?] Do you want to configure {description}? (y/n): " + Style.RESET_ALL).strip().lower()
                            if skip == 'n' or skip == 'no':
                                print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                                continue
                            print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                            param_list = handler()
                            if param_list is not None:
                                command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_SINGLE_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Commands:" + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                    if cmd_type not in cmd_handlers or cmd_type == CMD_RESET_POP_UP:
                        print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                        continue
                    command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        _device_ip = response_data.get("IP", "Unknown IP")
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The server might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_ALL_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all parameters..." + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    try:
                        if cmd_type != CMD_RESET_POP_UP:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                _device_ip = response_data.get("IP", "Unknown IP")
                                system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                # --- check-only params (read-only) ---
                for cmd_type, description in [(CMD_FW_VERSION_CONFIG, "Firmware Version"),
                                             (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "Pop-Up Control Device Type")]:
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("All parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Health Check..." + Style.RESET_ALL)
                cmd_health_check_descriptions = {CMD_CHECK_DIVERT_X_ERROR: "Divert-X Error"}
                for cmd_type, description in cmd_health_check_descriptions.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            _device_ip = response_data.get("IP", "Unknown IP")
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("Health check complete")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type}. {description}" + Style.RESET_ALL)
                try:
                    conveyor_side = 5
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in motor_param_handlers:
                        print(Fore.RED + "[x] Invalid motor command type." + Style.RESET_ALL)
                        continue
                    param = motor_param_handlers[cmd_type]()
                    if param is not None:
                        command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                        send_can_command(sock, command)
                    else:
                        print(Fore.RED + "[x] Invalid input. Command not sent." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all motor parameters..." + Style.RESET_ALL)
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        user_input = input(Fore.CYAN + f"\n[?] Do you want to configure '{description}'? (y/n): " + Style.RESET_ALL).strip().lower()
                        if user_input in ['n', 'no']:
                            print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                            continue
                        print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                        try:
                            param = motor_param_handlers[cmd_type]()
                            if param is not None:
                                command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Available Motor Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Motor Check Command: " + Style.RESET_ALL))
                    if cmd_type != CMD_RESET_DEVICE:
                        if cmd_type not in motor_param_descriptions:
                            print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                            continue
                        command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Checking all motor parameters..." + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        try:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                system_code = response_data.get("SYSTEM_CODE", "Unknown")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON for {description}" + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All motor parameters checked")
                _pause()

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions.items():
                    print(Fore.GREEN + f"{int(cmd_type):02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    param = conveyor_param_handlers[cmd_type]()
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                    command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                    send_can_command(sock, command)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                for cmd_type, description in conveyor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE and cmd_type != CMD_UNIQUE_ADDRESS and cmd_type != CMD_ADDRESSING_MODE:
                        try:
                            print(Fore.GREEN + f"[?] Setting {description}..." + Style.RESET_ALL)
                            param = conveyor_param_handlers[cmd_type]()
                            command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                            send_can_command(sock, command)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Available Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Check Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions_check:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All conveyor card parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Motor Health Check..." + Style.RESET_ALL)
                try:
                    command = generate_command_with_flexibility(5, 0, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Motor health check complete")
                _pause()

            elif selection == SELECTION_CONVEYOR_CARD_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Conveyor Card Health Check..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4): ", range(1, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                try:
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Conveyor card health check complete")
                _pause()

            elif selection == SELECTION_EXIT:
                _rule("─", Fore.CYAN)
                print(Fore.GREEN + "  [✓] Session ended. Goodbye." + Style.RESET_ALL)
                _rule("─", Fore.CYAN)
                break

            elif selection == SELECTION_CONFIGURE_MOTOR_WITH_FILE:
                print(Fore.YELLOW + "\n[?] Select Motor Parameters Configuration File..." + Style.RESET_ALL)
                config = load_configuration_file()
                if not config:
                    print(Fore.RED + "[x] No configuration loaded or file invalid. Aborting." + Style.RESET_ALL)
                    continue
                if 'MotorParameters' not in config or not config['MotorParameters']:
                    print(Fore.RED + "[x] 'MotorParameters' key not found or empty in the selected configuration file. Cannot proceed." + Style.RESET_ALL)
                    continue
                print(Fore.GREEN + "[✓] Applying Motor Parameters from selected config file..." + Style.RESET_ALL)
                apply_motor_config(sock, config)

            elif selection == SELECTION_DOWNLOAD_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading DivertX configuration from device to JSON file..." + Style.RESET_ALL)
                download_config_to_file(sock)
                _pause()

            elif selection == SELECTION_DOWNLOAD_MOTOR_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading Motor Parameters from device to JSON file..." + Style.RESET_ALL)
                download_motor_config_to_file(sock)
                _pause()

            else:
                print(Fore.RED + "[x] Unknown option. Try again." + Style.RESET_ALL)

    except KeyboardInterrupt:
        print(Fore.RED + "\n  [✗] Interrupted by user." + Style.RESET_ALL)
    finally:
        sock.close()
        print(Fore.GREEN + "  [✓] Connection closed." + Style.RESET_ALL)
        _rule("─", Fore.CYAN)


if __name__ == "__main__":
    main()import socket
import json
import os
from tkinter import Tk, filedialog
from colorama import Fore, Back, Style, init
import time

# Initialize colorama
init(autoreset=False)

# ── Visual layer ─────────────────────────────────────────────────────────────
import re as _re
import shutil as _shutil

def _term_width():
    try:
        return _shutil.get_terminal_size((80, 24)).columns
    except Exception:
        return 80

_W     = max(62, min(78, _term_width()))     # total card width (incl. borders)
_INNER = _W - 2                              # printable width between borders

# Palette
_ACCENT = Fore.CYAN
_MUTE   = Fore.WHITE + Style.DIM
_OK     = Fore.GREEN
_WARN   = Fore.YELLOW
_BAD    = Fore.RED

_ANSI = _re.compile(r"\x1b\[[0-9;]*m")
def _vis(s):
    """Visible width of a string, ignoring ANSI colour codes."""
    return len(_ANSI.sub("", s))

def _clear():
    os.system("cls" if os.name == "nt" else "clear")

def _rule(char="─", color=Fore.CYAN):
    print(color + char * _W + Style.RESET_ALL)

# ── framed-card primitives ───────────────────────────────────────────────────
def _edge(left, right, color=_ACCENT):
    print(color + left + "─" * _INNER + right + Style.RESET_ALL)

def _sep(color=_ACCENT):
    print(color + "├" + "─" * _INNER + "┤" + Style.RESET_ALL)

def _row(text="", color=Fore.WHITE, indent=3):
    body = " " * indent + text
    pad  = max(0, _INNER - _vis(body))
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + body + " " * pad + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_center(text="", color=Fore.WHITE):
    left  = max(0, (_INNER - _vis(text)) // 2)
    right = max(0, _INNER - _vis(text) - left)
    print(_ACCENT + "│" + Style.RESET_ALL
          + color + " " * left + text + " " * right + Style.RESET_ALL
          + _ACCENT + "│" + Style.RESET_ALL)

def _row_split(left_text, right_text, lcolor=Fore.WHITE, rcolor=Fore.WHITE, indent=3):
    gap = max(1, _INNER - indent - _vis(left_text) - _vis(right_text) - 2)
    print(_ACCENT + "│" + Style.RESET_ALL
          + lcolor + " " * indent + left_text + Style.RESET_ALL
          + " " * gap
          + rcolor + right_text + Style.RESET_ALL
          + "  " + _ACCENT + "│" + Style.RESET_ALL)

def _done(msg="Operation complete"):
    """Tidy success line (used outside the framed menu)."""
    print()
    print(_OK + Style.BRIGHT + "  ✓  " + msg + Style.RESET_ALL)

def _pause(msg="Press Enter to return to the menu"):
    """Wait for the user before the screen is cleared and the menu redrawn."""
    print()
    print(_MUTE + "  ↵  " + msg + " …" + Style.RESET_ALL)
    input()

_LOGO = [
    "██████╗ ██╗██╗   ██╗███████╗██████╗ ████████╗   ██╗  ██╗",
    "██╔══██╗██║██║   ██║██╔════╝██╔══██╗╚══██╔══╝   ╚██╗██╔╝",
    "██║  ██║██║██║   ██║█████╗  ██████╔╝   ██║        ╚███╔╝ ",
    "██║  ██║██║╚██╗ ██╔╝██╔══╝  ██╔══██╗   ██║        ██╔██╗ ",
    "██████╔╝██║ ╚████╔╝ ███████╗██║  ██║   ██║       ██╔╝ ██╗",
    "╚═════╝ ╚═╝  ╚═══╝  ╚══════╝╚═╝  ╚═╝   ╚═╝       ╚═╝  ╚═╝",
]

def _banner():
    _clear()
    _edge("╭", "╮")
    _row_center("")
    if _vis(_LOGO[0]) <= _INNER:
        for ln in _LOGO:
            _row_center(ln, _ACCENT + Style.BRIGHT)
    else:
        _row_center("D I V E R T · X", _ACCENT + Style.BRIGHT)
    _row_center("")
    _row_split("Divert-X Configuration Tool", "v7", _MUTE, _WARN + Style.BRIGHT)
    _row_center("")
    _edge("╰", "╯")

def _section(label, color=_WARN):
    _row("")
    _row(label.upper(), color + Style.BRIGHT, indent=3)

def _print_menu(connected_to=""):
    _banner()
    _edge("╭", "╮")
    if connected_to:
        _row_split("●  Connected", connected_to, _OK + Style.BRIGHT, Fore.WHITE)
    else:
        _row_split("○  Not connected", "—", _BAD + Style.BRIGHT, _MUTE)
    _sep()
    groups = [
        ("Divert-X", _OK, [
            (1, "Set Parameter — Single"),
            (2, "Set Parameters — All"),
            (3, "Check Parameter — Single"),
            (4, "Check Parameters — All"),
            (5, "Health Check"),
        ]),
        ("Divert-X Motor", _ACCENT, [
            (6,  "Set Motor Parameter — Single"),
            (7,  "Set Motor Parameters — All"),
            (8,  "Check Motor Parameter — Single"),
            (9,  "Check Motor Parameters — All"),
            (10, "Motor Health Check"),
        ]),
        ("Conveyor Card", Fore.MAGENTA, [
            (11, "Set Parameter — Single"),
            (12, "Set Parameters — All"),
            (13, "Check Parameter — Single"),
            (14, "Check Parameters — All"),
            (15, "Health Check"),
        ]),
        ("File Operations", _WARN, [
            (16, "Configure Divert-X from Config File"),
            (17, "Configure Motor Parameters from Config File"),
            (18, "Download Divert-X Config  →  JSON"),
            (19, "Download Motor Config  →  JSON"),
        ]),
    ]
    for title, color, items in groups:
        _section(title, color)
        for k, v in items:
            _row(f"{k:>2}  ·  {v}", color, indent=5)
    _sep()
    _row(f"{20:>2}  ·  Exit", _BAD + Style.BRIGHT, indent=5)
    _edge("╰", "╯")

# === Constants ===
SELECTIONS = {
    1: "Divert-X: Set Parameter - Single",
    2: "Divert-X: Set Parameters - All",
    3: "Divert-X: Check Parameter - Single",
    4: "Divert-X: Check Parameters - All",
    5: "Divert-X: Health Check",
    6: "Divert-X: Set Motor Parameter - Single",
    7: "Divert-X: Set Motor Parameters - All",
    8: "Divert-X: Check Motor Parameter - Single",
    9: "Divert-X: Check Motor Parameters - All",
    10: "Divert-X: Motor Health Check",
    11: "Conveyor Card: Set Parameter - Single",
    12: "Conveyor Card: Set Parameters - All",
    13: "Conveyor Card: Check Parameter - Single",
    14: "Conveyor Card: Check Parameters - All",
    15: "Conveyor Card: Health Check",
    16: "Configure Divert-X using Config File",
    17: "Configure Motor Parameters using Config File",
    18: "Download DivertX Config to JSON File",
    19: "Download Motor Config to JSON File",
    20: "Exit"
}

SELECTION_SET_SINGLE_PARAM      = 1
SELECTION_SET_ALL_PARAM         = 2
SELECTION_CHECK_SINGLE_PARAM    = 3
SELECTION_CHECK_ALL_PARAM       = 4
SELECTION_SET_DIVERT_X_HEALTH_CHECK = 5
SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE   = 6
SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL      = 7
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE = 8
SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL    = 9
SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK   = 10
SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE   = 11
SELECTION_SET_CONVEYOR_CARD_PARAM_ALL      = 12
SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE = 13
SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL    = 14
SELECTION_CONVEYOR_CARD_HEALTH_CHECK = 15
SELECTION_CONFIGURE_WITH_FILE = 16
SELECTION_CONFIGURE_MOTOR_WITH_FILE = 17
SELECTION_DOWNLOAD_CONFIG           = 18
SELECTION_DOWNLOAD_MOTOR_CONFIG     = 19
SELECTION_EXIT                  = 20

CMD_TYPE_CHECK_CONFIG	        = 0x04
CMD_TYPE_SET_CONFIG		        = 0x08
CMD_TYPE_POP_UP_MOTOR_CONTROL	= 0x09
CMD_TYPE_SET_POP_UP_CONFIG		= 0x0A
CMD_TYPE_CHECK_POP_UP_CONFIG	= 0x0B
CMD_TYPE_HEALTH_CHECK			= 0x0C
CMD_TYPE_OUTPUT_PIN_CHECK		= 0x0D

CMD_TYPE_CHECK_PARAM_RESPONSE	= 0x81

CMD_CAN_IN_OUT_CONFIG                       = 0x01
CMD_TOTE_DEFAULT_OUT_CONFIG                 = 0x02
CMD_WCS_RETRY_COUNTS_CONFIG                 = 0x03
CMD_CONVEYOR_MODE_CONFIG                    = 0x04
CMD_S1_CAN_ID_CONFIG                        = 0x05
CMD_S2_CAN_ID_CONFIG                        = 0x06
CMD_S3_CAN_ID_CONFIG                        = 0x07
CMD_S4_CAN_ID_CONFIG                        = 0x08
CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG    = 0x09
CMD_BARCODE_1_PORT_CONFIG                   = 0x0A
CMD_BARCODE_2_PORT_CONFIG                   = 0x0B
CMD_BARCODE_3_PORT_CONFIG                   = 0x0C
CMD_BARCODE_4_PORT_CONFIG                   = 0x0D
CMD_PARALLEL_TRANSFER_CONFIG                = 0x0E
CMD_TOTE_REJECTION_FLOW_CONFIG              = 0x0F
CMD_URL_CONFIG                              = 0x10
CMD_DIVERT_X_IP_CONFIG                      = 0x11
CMD_DIVERT_X_SUBNET_CONFIG                  = 0x12
CMD_DIVERT_X_GATEWAY_CONFIG                 = 0x13
CMD_DEST_IP_CONFIG                          = 0x14
CMD_DEST_PORT_CONFIG                        = 0x15
CMD_ETH_MASTER_CONFIG                       = 0x16
CMD_RESET_POP_UP                            = 0x17
CMD_S1_CAN_GATEWAY                          = 0x18
CMD_S2_CAN_GATEWAY                          = 0x19
CMD_S3_CAN_GATEWAY                          = 0x1A
CMD_S4_CAN_GATEWAY                          = 0x1B
CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY          = 0x1C
CMD_BARCODE_1_GATEWAY                       = 0x1D
CMD_BARCODE_2_GATEWAY                       = 0x1E
CMD_BARCODE_3_GATEWAY                       = 0x1F
CMD_BARCODE_4_GATEWAY                       = 0x20
CMD_POP_TYPE_CONFIG                         = 0x21
CMD_DEBUG_MODE_CONFIG                       = 0x22
CMD_DEBUG_DEVICE_IP_CONFIG                  = 0x23
CMD_DEBUG_DEVICE_PORT_CONFIG                = 0x24
CMD_S1_REVERSE_CMD                          = 0x25
CMD_S2_REVERSE_CMD                          = 0x26
CMD_S3_REVERSE_CMD                          = 0x27
CMD_S4_REVERSE_CMD                          = 0x28
CMD_S1_SLUG_FREE_DELAY_TIME                 = 0x29
CMD_S2_SLUG_FREE_DELAY_TIME                 = 0x2A
CMD_S3_SLUG_FREE_DELAY_TIME                 = 0x2B
CMD_S4_SLUG_FREE_DELAY_TIME                 = 0x2C
CMD_TOTE_RETRY_TIME                         = 0x2D
CMD_S1_TOTE_CENTRE_TIMEOUT                  = 0x2E
CMD_S2_TOTE_CENTRE_TIMEOUT                  = 0x2F
CMD_S3_TOTE_CENTRE_TIMEOUT                  = 0x30
CMD_S4_TOTE_CENTRE_TIMEOUT                  = 0x31
CMD_STORE_PARAMETER                         = 0x32
CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME  = 0x33
CMD_ETHERNET_LOG_PORT                       = 0x34
CMD_FW_VERSION_CONFIG                       = 0x35
# 0x36 reserved / unused
CMD_SET_MQTT_BROKER_IP                      = 0x37
CMD_ENABLE_TOTE_TRACKING                    = 0x38
CMD_SET_MQTT_BROKER_PORT                    = 0x39
CMD_SET_REQUEST_TOPIC                       = 0x3A
CMD_SET_RESPONSE_TOPIC                      = 0x3B
CMD_SET_SCADA_REQUEST_TOPIC                 = 0x3C
CMD_SET_SCADA_RESPONSE_TOPIC                = 0x3D
CMD_S1_ALT_OUT_DIR_CONFIG                   = 0x3E
CMD_S2_ALT_OUT_DIR_CONFIG                   = 0x3F
CMD_S3_ALT_OUT_DIR_CONFIG                   = 0x40
CMD_S4_ALT_OUT_DIR_CONFIG                   = 0x41
CMD_FORCE_DIV_TIMEOUT_CONFIG                = 0x42
CMD_FORCE_DIV_ENABLE_CONFIG                 = 0x43
CMD_S1_INPUT_RATIO_CONFIG                   = 0x44
CMD_S2_INPUT_RATIO_CONFIG                   = 0x45
CMD_S3_INPUT_RATIO_CONFIG                   = 0x46
CMD_S4_INPUT_RATIO_CONFIG                   = 0x47
CMD_S1_INRATIO_TIMER_CONFIG                 = 0x48
CMD_S2_INRATIO_TIMER_CONFIG                 = 0x49
CMD_S3_INRATIO_TIMER_CONFIG                 = 0x4A
CMD_S4_INRATIO_TIMER_CONFIG                 = 0x4B
CMD_S1_DEVICE_TYPE_CONFIG                   = 0x4C
CMD_S2_DEVICE_TYPE_CONFIG                   = 0x4D
CMD_S3_DEVICE_TYPE_CONFIG                   = 0x4E
CMD_S4_DEVICE_TYPE_CONFIG                   = 0x4F
CMD_POP_CTRL_DEVICE_TYPE_CONFIG             = 0x50   # check only (Pop-Up Ctrl is always AT Card)
CMD_DIVERTX_TAG_CONFIG                      = 0x51   # WES tag (4 ASCII decimal digits, 1-9999)
# --- Output-ratio wheel (Default_Output_Ratio mode) — new in v7 ------------
CMD_S1_OUTPUT_RATIO_CONFIG                  = 0x53   # per-port wheel weight, 0..25
CMD_S2_OUTPUT_RATIO_CONFIG                  = 0x54
CMD_S3_OUTPUT_RATIO_CONFIG                  = 0x55
CMD_S4_OUTPUT_RATIO_CONFIG                  = 0x56

RESP_TYPE_POP_CHECK_RESPONSE	= 0x8A
RESP_TYPE_HEALTH_CHECK			= 0x8B
RESP_TYPE_POP_UP_ERROR_GENERATION	= 0x8C
RESP_POP_UP_ANY_ERROR			= 0x01
RESP_POP_UP_CRATE_JAM_ERROR		= 0x02
CMD_SET_BOOT_MODE				= 0x65
CMD_CHECK_DIVERT_X_ERROR        = 0x01


# === Tri-Motor Variables ===
CMD_MOTOR_RPM					= 0x01
CMD_MOTOR_ACCELERATION			= 0x02
CMD_MOTOR_DECELERATION			= 0x03
CMD_MOTOR_DIRECTION				= 0x04
CMD_TOTAL_CARDS					= 0x05
CMD_CONVEYOR_MODE				= 0x06
CMD_STOP_TIME					= 0x07
CMD_EMPTY_STOP_TIME				= 0x08
CMD_ERROR_DESTINATION_ADDRESS	= 0x09
CMD_UNIQUE_ADDRESS				= 0x0A
CMD_ADDRESSING_MODE				= 0x0B
CMD_RESET_DEVICE				= 0x0C
CMD_MOTOR_OC					= 0x0D
CMD_DEBUG_MODE					= 0x0F
CMD_MOTOR_SUDDEN_STOP			= 0x10
CMD_MOTOR_UV					= 0x11
CMD_MOTOR_OV					= 0x12
CMD_CRATE_JAM_TIME				= 0x13
CMD_MOTOR_TICKS					= 0x14
CMD_MERGE_MODE					= 0x15
CMD_GRAVITY_MODE				= 0x16
CMD_RETRY_TIME					= 0x17
CMD_SLUG_CRATE_JAM_TICKS		= 0x18
CMD_SLUG_NEAR_BOX_TICKS			= 0x19
CMD_BOX_PASS_TIME_THRESHOLD		= 0x1A
CMD_CURRENT_PRINT				= 0x1B
CMD_VOLTAGE_PRINT				= 0x1C
CMD_RPM_PRINT					= 0x1D
CMD_CROSSOVER_MODE				= 0x1E
CMD_REVERSE_MODE				= 0x1F
CMD_SENSOR_MODE					= 0x20
CMD_STORE_PARAMS				= 0x21
CMD_LOG							= 0x22
CMD_MODBUS_MODE					= 0x23
CMD_FW_VERSION					= 0x24

# === Command Types Conveyor Card===
CMD_SET_RPM                         = 0x01
CMD_SET_ACCELERATION                = 0x02
CMD_SET_DECELERATION                = 0x03
CMD_SET_MOTOR_DIRECTION             = 0x04
CMD_SET_TOTAL_CARDS                 = 0x05
CMD_SET_CONVEYOR_MODE               = 0x06
CMD_SET_STOP_TIME                   = 0x07
CMD_SET_EMPTY_STOP_TIME             = 0x08
CMD_SET_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_SET_UNIQUE_ID                   = 0x0A
CMD_SET_ADDRESSING_MODE             = 0x0B
CMD_RESET_DEVICE                    = 0x0C
CMD_SET_MOTOR_ON_TH                 = 0x0D
CMD_SET_MOTOR_OFF_TH                = 0x0E
CMD_SET_DEBUG_MODE                  = 0x0F
CMD_SET_SUDDEN_STOP                 = 0x10
CMD_SET_LOW_VOLTAGE_TH              = 0x11
CMD_SET_HIGH_VOLTAGE_TH             = 0x12
CMD_SET_CRATE_JAM_TIME              = 0x13
CMD_SET_MOTOR_TICKS_TH              = 0x14
CMD_SET_MERGER_MODE                 = 0x15
CMD_SET_GRAVITY_MODE                = 0x16
CMD_SET_CAN_RETRY_TIME              = 0x17
CMD_SET_SLUG_CRATE_JAM_TICKS        = 0x18
CMD_SET_SLUG_NEAR_BOX_TICKS         = 0x19
CMD_SET_BOX_PASS_TIME_TH            = 0x1A
CMD_SET_CURRENT_PRINT               = 0x1B
CMD_SET_VOLTAGE_PRINT               = 0x1C
CMD_SET_RPM_PRINT                   = 0x1D
CMD_SET_CROSSOVER_MODE              = 0x1E
CMD_SET_REVERSE_MODE                = 0x1F
CMD_SET_SENSOR_MODE                 = 0x20
CMD_SET_STORE_PARAMETERS            = 0x21
CMD_SET_LOG_LEVEL                   = 0x22
CMD_SET_MODBUS_MODE                 = 0x23
CMD_SET_BAUDRATE                    = 0x24
CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME = 0x25
CMD_SET_DELAY_SLUG_FREE_TIME        = 0x26
CMD_SET_ERROR_SIGNAL_MODE           = 0x27
CMD_SET_RESET_SIGNAL_MODE           = 0x28
CMD_CAN_ADDRESS_COUNTER             = 0x29

CMD_CHECK_RPM                         = 0x01
CMD_CHECK_ACCELERATION                = 0x02
CMD_CHECK_DECELERATION                = 0x03
CMD_CHECK_MOTOR_DIRECTION             = 0x04
CMD_CHECK_TOTAL_CARDS                 = 0x05
CMD_CHECK_CONVEYOR_MODE               = 0x06
CMD_CHECK_STOP_TIME                   = 0x07
CMD_CHECK_EMPTY_STOP_TIME             = 0x08
CMD_CHECK_ERROR_DESTINATION_ADDRESS   = 0x09
CMD_CHECK_MOTOR_ON_TH                 = 0x0A
CMD_CHECK_MOTOR_OFF_TH                = 0x0B
CMD_CHECK_DEBUG_MODE                  = 0x0C
CMD_CHECK_SUDDEN_STOP                 = 0x0D
CMD_CHECK_LOW_VOLTAGE_TH              = 0x0E
CMD_CHECK_HIGH_VOLTAGE_TH             = 0x0F
CMD_CHECK_CRATE_JAM_TIME              = 0x10
CMD_CHECK_MOTOR_TICKS_TH              = 0x11
CMD_CHECK_MERGER_MODE                 = 0x12
CMD_CHECK_GRAVITY_MODE                = 0x13
CMD_CHECK_CAN_RETRY_TIME              = 0x14
CMD_CHECK_SLUG_CRATE_JAM_TICKS        = 0x15
CMD_CHECK_SLUG_NEAR_BOX_TICKS         = 0x16
CMD_CHECK_BOX_PASS_TIME_TH            = 0x17
CMD_CHECK_CROSSOVER_MODE              = 0x18
CMD_CHECK_REVERSE_MODE                = 0x19
CMD_CHECK_SENSOR_MODE                 = 0x1A
CMD_CHECK_STORE_PARAMETERS            = 0x1B
CMD_CHECK_FIRMWARE_VERSION            = 0x1C
CMD_CHECK_LOG_LEVEL                   = 0x1E
CMD_CHECK_MODBUS_MODE                 = 0x1F
CMD_CHECK_BAUDRATE                    = 0x20
CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME = 0x21
CMD_CHECK_DELAY_SLUG_FREE_TIME        = 0x22
CMD_CHECK_ERROR_SIGNAL_MODE           = 0x23
CMD_CHECK_RESET_SIGNAL_MODE           = 0x24

# === Functions ===

def connect_to_server(ip, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((ip, port))
        print(Fore.GREEN + f"  [✓] Connected to {ip}:{port}" + Style.RESET_ALL)
        return sock
    except Exception as e:
        print(Fore.RED + f"  [✗] Connection error: {e}" + Style.RESET_ALL)
        return None

def send_can_command(sock, command):
    try:
        json_data = json.dumps({"SYSTEM_CODE": command})
        sock.sendall(json_data.encode("utf-8") + b'\n')
    except Exception as e:
        print(Fore.RED + f"[x] Sending error: {e}" + Style.RESET_ALL)

def display_msg_in_out_config(selection_type):
    messages = {
        SELECTION_SET_SINGLE_PARAM: "Set In/Out",
        SELECTION_CHECK_SINGLE_PARAM: "Check In/Out"
    }
    return messages.get(selection_type, "Unknown selection")

def get_validated_input(prompt, valid_range=None, input_type=int):
    while True:
        try:
            value = input_type(input(prompt).strip())
            if valid_range and value not in valid_range:
                print(f"[x] Invalid input! Must be one of {valid_range}.")
                continue
            return value
        except ValueError:
            print("[x] Invalid input! Must be a valid value.")

def get_in_out_params():
    try:
        print("\n[?] Enter In/Out values for S1 to S4 (0: None, 1: Out, 2: In)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_tote_flow_params():
    """
    Prompts the user to enter tote flow values for S1 to S4 and validates the input.
    Firmware Tote_Flow_Default_Config enum (typedefs.h):
        0 = WCS, 1 = Straight, 2 = Left, 3 = Right, 4 = I/O, 5 = Output Ratio.

    Returns:
        list: A list of integers representing the tote flow values for S1 to S4.
        None: If the input is invalid.
    """
    try:
        print("\n[?] Enter tote flow values for S1 to S4")
        print("    (0: WCS, 1: Straight, 2: Left, 3: Right, 4: I/O, 5: Output Ratio)")
        params = [get_validated_input(f"S{i+1}: ", valid_range=[0, 1, 2, 3, 4, 5]) for i in range(4)]
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def get_network_params():
    try:
        ip_address = input("Enter: ").strip()
        ip_parts = ip_address.split(".")
        if len(ip_parts) == 4:
            ip_parts = [int(part) for part in ip_parts]
            if all(0 <= part <= 255 for part in ip_parts):
                return ip_parts
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None
    except ValueError:
        print("[x] Invalid input! Must be a valid IPv4 address.")
        return None

def get_ethernet_retry_time_param():
    try:
        print("\n[?] Enter value for ethernet retry count:")
        retry_time = int(input("Enter ethernet retry count: ").strip())
        return retry_time
    except ValueError:
        print("[x] Invalid input! Must be a valid integer.")
        return None

def get_parallel_transfer_params():
    try:
        print("\n[?] Enter parallel transfer values for S1 to S4 (0: Disable, 1: Enable)")
        params = []
        for i in range(4):
            while True:
                try:
                    value = int(input(f"S{i+1}: ").strip())
                    if value in [0, 1]:
                        params.append(value)
                        break
                    else:
                        print("[x] Invalid input! Must be 0 (Disable) or 1 (Enable).")
                except ValueError:
                    print("[x] Invalid input! Must be an integer.")
        return params
    except Exception as e:
        print(f"[x] Unexpected error: {e}")
        return None

def generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type):
    prefix = f"{conveyor_side:02X}{card_id:02X}{decesion_type:02X}{cmd_type:02X}"

    if (decesion_type == CMD_TYPE_CHECK_POP_UP_CONFIG) or (decesion_type == CMD_TYPE_CHECK_CONFIG) or (decesion_type == CMD_TYPE_HEALTH_CHECK):
        return prefix
    else:
        try:
            if isinstance(param, list):
                if not param:
                    print("[x] Error: Parameter list is empty.")
                    return None
                param = [int(val) for val in param]
                special_cmd_types = {
                    CMD_CAN_IN_OUT_CONFIG,
                    CMD_TOTE_DEFAULT_OUT_CONFIG,
                    CMD_PARALLEL_TRANSFER_CONFIG,
                    CMD_TOTE_REJECTION_FLOW_CONFIG,
                }
                if cmd_type in special_cmd_types:
                    return f"{prefix}{''.join(f'{val:01X}' for val in param)}"
                else:
                    return f"{prefix}{''.join(f'{val:02X}' for val in param)}"
            elif isinstance(param, str):
                return f"{prefix}{param}"
            else:
                param = int(param)
                if (decesion_type == CMD_TYPE_SET_CONFIG and (conveyor_side >=1 and conveyor_side <= 4)):
                    special_cmd_types = {
                        CMD_SET_MOTOR_DIRECTION, CMD_SET_TOTAL_CARDS, CMD_SET_CONVEYOR_MODE,
                        CMD_SET_ERROR_DESTINATION_ADDRESS, CMD_SET_UNIQUE_ID, CMD_SET_ADDRESSING_MODE,
                        CMD_RESET_DEVICE, CMD_SET_MERGER_MODE, CMD_SET_GRAVITY_MODE,
                        CMD_SET_SLUG_NEAR_BOX_TICKS, CMD_SET_CURRENT_PRINT, CMD_SET_VOLTAGE_PRINT,
                        CMD_SET_RPM_PRINT, CMD_SET_CROSSOVER_MODE, CMD_SET_REVERSE_MODE,
                        CMD_SET_SENSOR_MODE, CMD_SET_STORE_PARAMETERS, CMD_SET_LOG_LEVEL,
                        CMD_SET_MODBUS_MODE, CMD_SET_BAUDRATE, CMD_SET_ERROR_SIGNAL_MODE,
                        CMD_SET_RESET_SIGNAL_MODE, CMD_CAN_ADDRESS_COUNTER,
                    }
                    if cmd_type in special_cmd_types:
                        return f"{prefix}{param:02X}"
                    else:
                        return f"{prefix}{param:04X}"
                else:
                    return f"{prefix}{param:04X}"
        except ValueError:
            print("[x] Error: param contains non-integer or invalid values.")
            return None

def parse_system_code(system_code):
    if len(system_code) < 12:
        print("[x] SYSTEM_CODE is too short to parse.")
        return

    prefix = system_code[0:4]
    conveyor_side = int(system_code[0:2], 16)
    response_type = system_code[4:6].upper()
    command_type = str(int(system_code[6:8].upper(), 16))
    additional_data = system_code[8:]

    if response_type == f"{RESP_TYPE_POP_CHECK_RESPONSE:02X}":
        command_types = {
            "1": "In/Out", "2": "Tote Flow", "3": "Ethernet Retry Count", "4": "Conveyor Mode",
            "5": "S1 CAN ID", "6": "S2 CAN ID", "7": "S3 CAN ID", "8": "S4 CAN ID",
            "9": "Divert-X Motor Control CAN ID",
            "10": "Barcode 1 Port", "11": "Barcode 2 Port", "12": "Barcode 3 Port", "13": "Barcode 4 Port",
            "14": "Parallel Transfer", "15": "Tote Rejection Flow", "16": "URL",
            "17": "Divert-X IP", "18": "Divert-X Subnet", "19": "Divert-X Gateway",
            "20": "Destination IP", "21": "Destination Port", "22": "Ethernet Master",
            "23": "Reset Pop-Up",
            "24": "S1 CAN Gateway", "25": "S2 CAN Gateway", "26": "S3 CAN Gateway", "27": "S4 CAN Gateway",
            "28": "Divert-X Motor Control Gateway",
            "29": "Barcode 1 Gateway", "30": "Barcode 2 Gateway", "31": "Barcode 3 Gateway", "32": "Barcode 4 Gateway",
            "33": "Pop-Up Type", "34": "Debug Mode", "35": "Debug Device IP", "36": "Debug Device Port",
            "37": "S1 Reverse Command", "38": "S2 Reverse Command", "39": "S3 Reverse Command", "40": "S4 Reverse Command",
            "41": "S1 Slug Free Delay Time", "42": "S2 Slug Free Delay Time",
            "43": "S3 Slug Free Delay Time", "44": "S4 Slug Free Delay Time",
            "45": "Tote Retry Time",
            "46": "S1 Tote Centre Timeout", "47": "S2 Tote Centre Timeout",
            "48": "S3 Tote Centre Timeout", "49": "S4 Tote Centre Timeout",
            "50": "Store Parameter", "51": "PLC Load Presence Feedback Update Time",
            "55": "Set MQTT Broker IP", "56": "Enable Tote Tracking", "57": "Set MQTT Broker Port",
            "58": "Set Request Topic", "59": "Set Response Topic",
            "52": "Ethernet Log Port", "53": "Firmware Version",
            "60": "SCADA Request Topic", "61": "SCADA Response Topic",
            "62": "S1 Alt Out Direction", "63": "S2 Alt Out Direction",
            "64": "S3 Alt Out Direction", "65": "S4 Alt Out Direction",
            "66": "Force Diversion Timeout", "67": "Force Diversion Enable",
            "68": "S1 Input Ratio", "69": "S2 Input Ratio", "70": "S3 Input Ratio", "71": "S4 Input Ratio",
            "72": "S1 In-Ratio Timer", "73": "S2 In-Ratio Timer", "74": "S3 In-Ratio Timer", "75": "S4 In-Ratio Timer",
            "76": "S1 Device Type", "77": "S2 Device Type", "78": "S3 Device Type", "79": "S4 Device Type",
            "80": "Pop-Up Control Device Type",
            "81": "Divert-X Tag Number",
            # 0x53-0x56 = 83..86 — Output-ratio wheel (Default_Output_Ratio mode)
            "83": "S1 Output Ratio", "84": "S2 Output Ratio",
            "85": "S3 Output Ratio", "86": "S4 Output Ratio",
        }

        if command_type == "1":  # In/Out
            config_map = {"0": "None", "1": "Out", "2": "In"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {config_map.get(char, 'Unknown')}")
        elif command_type == "2":  # Tote Flow  — includes 5 = Output Ratio
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')} for S{i + 1}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "3":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "4":
            mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["5", "6", "7", "8", "9"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["10", "11", "12", "13"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "14":
            transfer_map = {"0": "Disable", "1": "Enable"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {transfer_map.get(char, 'Unknown')}")
        elif command_type == "15":  # Tote Rejection Flow
            flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
            for i, char in enumerate(additional_data):
                print(f"{command_types.get(command_type, 'Unknown')}: {flow_map.get(char, 'Unknown')}")
        elif command_type == "16":
            url_clean = "".join(ch for ch in additional_data if 32 <= ord(ch) < 127)
            print(f"URL: {url_clean if url_clean else '(not set)'}")
        elif command_type in ["17", "18", "19", "20", "35"]:
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "21":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "22":
            master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
            print(f"{command_types.get(command_type, 'Unknown')}: {master_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["24", "25", "26", "27"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["28", "29", "30", "31", "32"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type == "33":
            popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
            print(f"{command_types.get(command_type, 'Unknown')}: {popup_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "34":
            debug_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {debug_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "36":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["37", "38", "39", "40"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {'Enable' if additional_data == '01' else 'Disable'}")
        elif command_type in ["41", "42", "43", "44"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "45":
            print(f"Tote Retry Time: {int(additional_data, 16)} ms")
        elif command_type in ["46", "47", "48", "49"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "50":
            print(f"{command_types.get(command_type, 'Unknown')}: {'Stored' if additional_data == '01' else 'Not Stored'}")
        elif command_type == "51":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "55":
            ip_parts = [str(int(additional_data[i:i+2], 16)) for i in range(0, len(additional_data), 2)]
            print(f"{command_types.get(command_type)}: {'.'.join(ip_parts)}")
        elif command_type == "56":
            tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
            print(f"{command_types.get(command_type, 'Unknown')}: {tracking_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type == "57":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "58":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "59":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "52":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type == "53":
            fw_val = int(additional_data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            fw_char = ""
            if len(additional_data) >= 8:
                try:
                    fw_char = " - " + bytes.fromhex(additional_data[4:8]).decode('ascii', errors='ignore').rstrip('\x00')
                except Exception:
                    pass
            print(f"{command_types.get(command_type, 'Unknown')}: {major}.{minor:02d}{fw_char}")
        elif command_type == "60":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type == "61":
            print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["62", "63", "64", "65"]:
            dir_map = {"0": "None", "1": "S1", "2": "S2", "3": "S3", "4": "S4"}
            idx = int(command_type) - 61
            raw_val = int(additional_data, 16)
            print(f"{command_types.get(command_type, 'Unknown')} S{idx}: {dir_map.get(str(raw_val), str(raw_val))}")
        elif command_type == "66":
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type == "67":
            enable_map = {"0": "Disable", "1": "Enable"}
            print(f"{command_types.get(command_type, 'Unknown')}: {enable_map.get(str(int(additional_data, 16)), 'Unknown')}")
        elif command_type in ["68", "69", "70", "71"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        elif command_type in ["72", "73", "74", "75"]:
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)} ms")
        elif command_type in ["76", "77", "78", "79", "80"]:
            device_map = {"0": "None", "1": "AT Card", "2": "RollX"}
            print(f"{command_types.get(command_type, 'Unknown')}: {device_map.get(str(int(additional_data, 16)), str(int(additional_data, 16)))}")
        elif command_type == "81":
            try:
                print(f"{command_types.get(command_type, 'Unknown')}: {int(str(additional_data).strip())}")
            except Exception:
                print(f"{command_types.get(command_type, 'Unknown')}: {additional_data}")
        elif command_type in ["83", "84", "85", "86"]:  # S1-S4 Output Ratio (0..MAX_OUTPUT_RATIO)
            print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data, 16)}")
        else:
            print(f"[x] Unknown command type: {command_type}")
    elif response_type == f"{CMD_TYPE_CHECK_PARAM_RESPONSE:02X}":
        if (conveyor_side == 5):
            command_types = {
                str(CMD_MOTOR_RPM): "Motor RPM",
                str(CMD_MOTOR_ACCELERATION): "Acceleration",
                str(CMD_MOTOR_DECELERATION): "Deceleration",
                str(CMD_STOP_TIME): "Stop Time",
                str(CMD_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_MOTOR_OC): "Motor Overcurrent",
                str(CMD_MOTOR_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_MOTOR_UV): "Motor Undervoltage",
                str(CMD_MOTOR_OV): "Motor Overvoltage",
                str(CMD_MOTOR_TICKS): "Motor Ticks",
                str(CMD_STORE_PARAMS): "Store Parameters",
            }
            if command_type in command_types:
                print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
        else:
            command_types = {
                str(CMD_CHECK_RPM): "Motor RPM", str(CMD_CHECK_ACCELERATION): "Acceleration",
                str(CMD_CHECK_DECELERATION): "Deceleration", str(CMD_CHECK_MOTOR_DIRECTION): "Motor Direction",
                str(CMD_CHECK_TOTAL_CARDS): "Total Cards", str(CMD_CHECK_CONVEYOR_MODE): "Conveyor Mode",
                str(CMD_CHECK_STOP_TIME): "Stop Time", str(CMD_CHECK_EMPTY_STOP_TIME): "Empty Stop Time",
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS): "Error Destination Address",
                str(CMD_CHECK_MOTOR_ON_TH): "Motor Overcurrent",
                str(CMD_CHECK_DEBUG_MODE): "Debug Mode", str(CMD_CHECK_MERGER_MODE): "Merger Mode",
                str(CMD_CHECK_SUDDEN_STOP): "Motor Sudden Stop",
                str(CMD_CHECK_LOW_VOLTAGE_TH): "Motor Undervoltage",
                str(CMD_CHECK_HIGH_VOLTAGE_TH): "Motor Overvoltage",
                str(CMD_CHECK_CRATE_JAM_TIME): "Crate Jam Time",
                str(CMD_CHECK_SENSOR_MODE): "Sensor Mode",
                str(CMD_CHECK_STORE_PARAMETERS): "Store Parameters",
                str(CMD_CHECK_FIRMWARE_VERSION): "Firmware Version",
                str(CMD_CHECK_GRAVITY_MODE): "Gravity Mode",
                str(CMD_CHECK_CAN_RETRY_TIME): "Retry Time",
                str(CMD_CHECK_SLUG_CRATE_JAM_TICKS): "Slug Crate Jam Ticks",
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS): "Slug Near Box Ticks",
                str(CMD_CHECK_BOX_PASS_TIME_TH): "Box Pass Time Threshold",
                str(CMD_CHECK_CROSSOVER_MODE): "Crossover Mode",
                str(CMD_CHECK_MOTOR_TICKS_TH): "Motor Ticks",
                str(CMD_CHECK_LOG_LEVEL): "Log Level",
                str(CMD_CHECK_MODBUS_MODE): "Modbus Mode",
                str(CMD_CHECK_BAUDRATE): "Baudrate",
                str(CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME): "PLC Motor Control Stop Time",
                str(CMD_CHECK_DELAY_SLUG_FREE_TIME): "Delay Slug Free Time",
                str(CMD_CHECK_ERROR_SIGNAL_MODE): "Error Signal Mode",
                str(CMD_CHECK_RESET_SIGNAL_MODE): "Reset Signal Mode",
            }
            special_cmd_types = {
                str(CMD_CHECK_MOTOR_DIRECTION), str(CMD_CHECK_TOTAL_CARDS), str(CMD_CHECK_CONVEYOR_MODE),
                str(CMD_CHECK_ERROR_DESTINATION_ADDRESS), str(CMD_CHECK_SUDDEN_STOP),
                str(CMD_CHECK_MERGER_MODE), str(CMD_CHECK_GRAVITY_MODE),
                str(CMD_CHECK_SLUG_NEAR_BOX_TICKS), str(CMD_CHECK_DEBUG_MODE),
                str(CMD_CHECK_SENSOR_MODE), str(CMD_CHECK_STORE_PARAMETERS),
                str(CMD_CHECK_LOG_LEVEL), str(CMD_CHECK_MODBUS_MODE),
                str(CMD_CHECK_BAUDRATE), str(CMD_CHECK_ERROR_SIGNAL_MODE),
                str(CMD_CHECK_RESET_SIGNAL_MODE), str(CMD_CHECK_LOW_VOLTAGE_TH),
                str(CMD_CHECK_HIGH_VOLTAGE_TH), str(CMD_CHECK_CROSSOVER_MODE),
            }
            if command_type in command_types:
                if command_type in special_cmd_types:
                    if command_type == str(CMD_CHECK_MOTOR_DIRECTION):
                        direction_map = {"0": "Clockwise", "1": "Anti-Clockwise"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {direction_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_CONVEYOR_MODE):
                        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {mode_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_MERGER_MODE):
                        merger_map = {"0": "Disable", "1": "Enable", "2": "Zippy Mode"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {merger_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_GRAVITY_MODE):
                        gravity_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {gravity_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_SENSOR_MODE):
                        sensor_map = {"0": "Dark", "1": "Light"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {sensor_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif (command_type == str(CMD_CHECK_STORE_PARAMETERS) or command_type == str(CMD_CHECK_LOG_LEVEL) or command_type == str(CMD_CHECK_MODBUS_MODE) or command_type == str(CMD_CHECK_DEBUG_MODE) or command_type == str(CMD_CHECK_SUDDEN_STOP) or command_type == str(CMD_CHECK_CROSSOVER_MODE)):
                        store_map = {"0": "Disable", "1": "Enable"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {store_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_BAUDRATE):
                        baudrate_map = {"0": "9600", "1": "115200"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {baudrate_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_ERROR_SIGNAL_MODE):
                        error_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {error_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    elif command_type == str(CMD_CHECK_RESET_SIGNAL_MODE):
                        reset_signal_map = {"0": "Stable", "1": "Pulsating"}
                        print(f"{command_types.get(command_type, 'Unknown')}: {reset_signal_map.get(str(int(additional_data[0:2], 16)), 'Unknown')}")
                    else:
                        print(f"{command_types.get(command_type, 'Unknown')}: {int(additional_data[0:2], 16)}")
                else:
                    if (command_type == str(CMD_CHECK_FIRMWARE_VERSION)):
                        firmware_version = int(additional_data[0:2], 16)
                        fw_char = ""
                        if len(additional_data) >= 6:
                            try:
                                fw_char = " - " + bytes.fromhex(additional_data[2:6]).decode('ascii', errors='ignore').rstrip('\x00')
                            except Exception:
                                pass
                        print(f"{command_types.get(command_type, 'Unknown')}: {((firmware_version & 0xFF00)>> 8)}.{(firmware_version & 0x00FF)}{fw_char}")
                    else:
                        print(f"{command_types[command_type]}: {int(additional_data, 16)}")
            else:
                print(f"[x] Unknown command type in response: {command_type}")
    elif response_type == f"{RESP_TYPE_HEALTH_CHECK:02X}":
        health_check_map = {
            "0": "Healthy", "1": "Start Up Tote Error", "2": "Crate Jam Error",
            "3": "Tri Motor Error", "4": "Tote Misaligned Error",
            "5": "Extra Direction Error", "6": "CAN Heartbeat Error",
            "7": "No Direction Error",
        }
        print(f" Divert-X Health Check: {health_check_map.get(str(int(additional_data[0:5], 16)), 'Unknown')}")
    else:
        print(f"[x] Unknown response type: {response_type}")

def get_conveyor_side():
    valid_conveyor_side = [1, 2, 3, 4, 5]
    while True:
        try:
            conveyor_side = int(input(Fore.CYAN + "Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4, 5: Divert-X Motors): " + Style.RESET_ALL))
            if conveyor_side in valid_conveyor_side:
                return conveyor_side
            else:
                print(Fore.RED + f"[x] Invalid conveyor_side! Must be one of {valid_conveyor_side}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def get_motor_type():
    valid_motor_types = [1, 2, 3]
    while True:
        try:
            motor_type = int(input(Fore.CYAN + "Enter Motor Type (1: Roller, 2: Belt, 3: Lifter): " + Style.RESET_ALL))
            if motor_type in valid_motor_types:
                return motor_type
            else:
                print(Fore.RED + f"[x] Invalid motor type! Must be one of {valid_motor_types}." + Style.RESET_ALL)
        except ValueError:
            print(Fore.RED + "[x] Invalid input! Must be an integer." + Style.RESET_ALL)


def load_configuration_file():
    """Open file dialog to select and load a configuration file."""
    try:
        root = Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        file_path = None
        try:
            file_path = filedialog.askopenfilename(
                title="Select Configuration File",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
        finally:
            root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected." + Style.RESET_ALL)
            return None
        try:
            with open(file_path, 'r') as f:
                config = json.load(f)
            print(Fore.BLUE + f"[✓] Configuration file '{os.path.basename(file_path)}' loaded successfully!" + Style.RESET_ALL)
            return config
        except json.JSONDecodeError:
            print(Fore.RED + f"[x] Error: Invalid JSON in file '{os.path.basename(file_path)}'" + Style.RESET_ALL)
            return None
        except Exception as e:
            print(Fore.RED + f"[x] Error reading file: {str(e)}" + Style.RESET_ALL)
            return None
    except Exception as e:
        print(Fore.RED + f"[x] Error: {str(e)}" + Style.RESET_ALL)
        return None

def format_config_value(value, indent=2):
    if isinstance(value, dict):
        if not value:
            return "{}"
        lines = []
        for k, v in value.items():
            if isinstance(v, dict):
                formatted_value = format_config_value(v, indent + 2)
                lines.append(f"{k}:{formatted_value}")
            else:
                lines.append(f"{k}: {v}")
        return '\n' + ' ' * indent + ('\n' + ' ' * indent).join(lines)
    return str(value)

def to_hex_str(val, length=4):
    return format(val, '0{}X'.format(length)).upper()

def apply_config(sock, config):
    """
    Apply configuration from a dictionary to the device.
    """
    if not config:
        print(Fore.RED + "[x] No configuration provided to apply." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Configuration ===" + Style.RESET_ALL + "\n")

    sections = [
        ('In/Out Configuration', [('InOut', '')]),
        ('Tote Flow', [('ToteFlow', '')]),
        ('Network Settings', [
            ('EthernetRetryCount', ''),
            ('DivertX', 'DivertX'),
            ('Destination', 'Destination'),
            ('EthernetMaster', '')
        ]),
        ('Conveyor Settings', [
            ('ConveyorMode', ''),
            ('PopUpType', ''),
            ('StoreParameter', '')
        ]),
        ('CAN Configuration', [
            ('CAN_ID', 'CAN IDs'),
            ('CANGateways', 'Gateways')
        ]),
        ('Barcode Settings', [('BarcodePorts', 'Ports')]),
        ('Transfer Settings', [
            ('ParallelTransfer', 'Parallel Transfer'),
            ('ToteRejectionFlow', 'Tote Rejection Flow')
        ]),
        ('Timing Settings', [
            ('SlugFreeDelayTime', 'Slug Free Delay Time'),
            ('ToteRetryTime', 'Tote Retry Time'),
            ('ToteCentreTimeout', 'Tote Centre Timeout'),
            ('PLCLoadPresenceFeedbackUpdateTime', 'PLC Load Presence Feedback Update Time')
        ]),
        ('Debug Settings', [('Debug', '')]),
        ('Reverse Commands', [('ReverseCommand', '')]),
        ('Multi-Lane / Device', [
            ('InputRatio', 'Input Ratio'),
            ('InRatioTimer', 'In-Ratio Timer (ms)'),
            ('OutputRatio', 'Output Ratio (Default_Output_Ratio wheel weight)'),
            ('DeviceType', 'Device Type'),
            ('DivertXTag', ''),
            ('EthernetLogPort', '')
        ])
    ]

    for section_name, section_items in sections:
        print(Fore.YELLOW + section_name + ":" + Style.RESET_ALL)
        section_has_content = False
        for key, display_name in section_items:
            if key in config:
                value = config[key]
                if value is not None:
                    section_has_content = True
                    if isinstance(value, dict):
                        if display_name:
                            print(f"  {display_name}:")
                            indent = '    '
                        else:
                            indent = '  '
                        for k, v in value.items():
                            print(f"{indent}{k}: {v}")
                    else:
                        print(f"  {key}: {value}")
        if section_has_content:
            print()

    if 'URLCheck' in config and 'Error' in config['URLCheck']:
        print(Fore.RED + "Note: URL Check Error - " + str(config['URLCheck']['Error']) + Style.RESET_ALL + "\n")

    while True:
        confirm = input(Fore.CYAN + "Do you want to apply this configuration? (yes/no): " + Style.RESET_ALL).strip().lower()
        if confirm in ['y', 'yes']:
            break
        elif confirm in ['n', 'no']:
            print(Fore.YELLOW + "[!] Configuration application cancelled." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending configuration commands..." + Style.RESET_ALL)

    # --- Store Parameter ENABLE (unlock EEPROM writes) ---
    cmd_store_enable = "00000A320001"
    print(Fore.MAGENTA + f"[CMD]  {cmd_store_enable} (Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
    send_can_command(sock, cmd_store_enable)
    time.sleep(0.3)

    # --- InOut ---
    inout_map = {'NONE': '0', 'OUT': '1', 'IN': '2'}
    inout = config.get('InOut', {})
    s1 = inout_map.get(str(inout.get('S1', 'None')).upper(), '0')
    s2 = inout_map.get(str(inout.get('S2', 'None')).upper(), '0')
    s3 = inout_map.get(str(inout.get('S3', 'None')).upper(), '0')
    s4 = inout_map.get(str(inout.get('S4', 'None')).upper(), '0')
    cmd_inout = f"00000A01{s1}{s2}{s3}{s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_inout} (InOut S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_inout)
    time.sleep(0.2)

    # --- ToteFlow (accepts 5 = Output Ratio) ---
    tote_flow_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    tote_flow = config.get('ToteFlow', {})
    tf_s1 = tote_flow_map.get(str(tote_flow.get('S1', 'WCS')).upper(), '0')
    tf_s2 = tote_flow_map.get(str(tote_flow.get('S2', 'WCS')).upper(), '0')
    tf_s3 = tote_flow_map.get(str(tote_flow.get('S3', 'WCS')).upper(), '0')
    tf_s4 = tote_flow_map.get(str(tote_flow.get('S4', 'WCS')).upper(), '0')
    cmd_tote_flow = f"00000A02{tf_s1}{tf_s2}{tf_s3}{tf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_tote_flow} (Tote Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_tote_flow)
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    eth_retry_count = int(config.get('EthernetRetryCount', 1))
    if not (1 <= eth_retry_count <= 255):
        print(Fore.YELLOW + f"[!] Invalid EthernetRetryCount '{eth_retry_count}', defaulting to 1." + Style.RESET_ALL)
        eth_retry_count = 1
    cmd_eth_retry = f"00000A03{eth_retry_count:04X}"
    print(Fore.BLUE + f"[CMD]  {cmd_eth_retry} (Ethernet Retry Count)" + Style.RESET_ALL)
    send_can_command(sock, cmd_eth_retry)
    time.sleep(0.2)

    # --- ConveyorMode ---
    conveyor_mode_map = {'SINGULATED': '1', 'SLUG': '2', 'DISABLE': '3'}
    conveyor_mode_value = str(config.get('ConveyorMode', 'Singulated')).upper()
    conveyor_mode_digit = conveyor_mode_map.get(conveyor_mode_value, '1')
    cmd_conveyor_mode = f"00000A04{conveyor_mode_digit.zfill(4)}"
    print(Fore.BLUE + f"[CMD]  {cmd_conveyor_mode} (Conveyor Mode: {conveyor_mode_value})" + Style.RESET_ALL)
    send_can_command(sock, cmd_conveyor_mode)
    time.sleep(0.2)

    # --- CAN IDs ---
    can_id_config = config.get('CAN_ID', {})
    can_id_cmds = [
        ('S1', '00000A05', 'Belt Clockwise'),
        ('S2', '00000A06', 'Roller Clockwise'),
        ('S3', '00000A07', 'Belt Anticlockwise'),
        ('S4', '00000A08', 'Roller Anticlockwise'),
        ('DivertXMotorControl', '00000A09', 'Motor Control'),
    ]
    for key, opcode, desc in can_id_cmds:
        can_id = int(can_id_config.get(key, 0))
        if not (1 <= can_id <= 255):
            print(Fore.YELLOW + f"[!] Invalid CAN ID for {desc} ({key}): '{can_id}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{can_id:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- BarcodePorts ---
    barcode_ports = config.get('BarcodePorts', {})
    barcode_cmds = [
        ('Barcode1', '00000A0A', 'Barcode Scanner 1'),
        ('Barcode2', '00000A0B', 'Barcode Scanner 2'),
        ('Barcode3', '00000A0C', 'Barcode Scanner 3'),
        ('Barcode4', '00000A0D', 'Barcode Scanner 4'),
    ]
    for key, opcode, desc in barcode_cmds:
        port_val = barcode_ports.get(key)
        if port_val is None:
            print(Fore.YELLOW + f"[!] No port value for {desc} ({key}), skipping." + Style.RESET_ALL)
            continue
        try:
            port_digit = int(port_val)
        except Exception:
            print(Fore.YELLOW + f"[!] Invalid port value for {desc} ({key}): '{port_val}', skipping." + Style.RESET_ALL)
            continue
        if not (1 <= port_digit <= 4):
            print(Fore.YELLOW + f"[!] Port value for {desc} ({key}) out of range: '{port_digit}', skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{port_digit:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} ({desc} /{key})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ParallelTransfer ---
    parallel_transfer = config.get('ParallelTransfer', {})
    pt_map = {'ENABLE': '1', 'DISABLE': '0'}
    pt_s1 = pt_map.get(str(parallel_transfer.get('S1', 'Disable')).upper(), '0')
    pt_s2 = pt_map.get(str(parallel_transfer.get('S2', 'Disable')).upper(), '0')
    pt_s3 = pt_map.get(str(parallel_transfer.get('S3', 'Disable')).upper(), '0')
    pt_s4 = pt_map.get(str(parallel_transfer.get('S4', 'Disable')).upper(), '0')
    cmd_parallel_transfer = f"00000A0E{pt_s1}{pt_s2}{pt_s3}{pt_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_parallel_transfer} (Parallel Transfer S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_parallel_transfer)
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts 5 = Output Ratio same as ToteFlow) ---
    tote_rejection_flow = config.get('ToteRejectionFlow', {})
    trf_map = {
        'WCS': '0', 'STRAIGHT': '1', 'LEFT': '2', 'RIGHT': '3', 'I/O': '4',
        'OUTPUT RATIO': '5', 'OUTPUTRATIO': '5', 'OUTPUT_RATIO': '5', 'OUT RATIO': '5',
    }
    trf_s1 = trf_map.get(str(tote_rejection_flow.get('S1', 'WCS')).upper(), '0')
    trf_s2 = trf_map.get(str(tote_rejection_flow.get('S2', 'WCS')).upper(), '0')
    trf_s3 = trf_map.get(str(tote_rejection_flow.get('S3', 'WCS')).upper(), '0')
    trf_s4 = trf_map.get(str(tote_rejection_flow.get('S4', 'WCS')).upper(), '0')
    cmd_trf = f"00000A0F{trf_s1}{trf_s2}{trf_s3}{trf_s4}"
    print(Fore.BLUE + f"[CMD]  {cmd_trf} (Tote Rejection Flow S1-S4)" + Style.RESET_ALL)
    send_can_command(sock, cmd_trf)
    time.sleep(0.2)

    # --- DivertX IP ---
    mb_ip = config.get('DivertX', {}).get('IP')
    if mb_ip:
        try:
            ip_parts = [int(part) for part in mb_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mbip = f"00000A11{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mbip} (DivertX IP {mb_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mbip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.IP value: '{mb_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.IP: '{mb_ip}', skipping." + Style.RESET_ALL)

    # --- DivertX Subnet ---
    subnet_mask = config.get('DivertX', {}).get('Subnet')
    if subnet_mask:
        try:
            subnet_parts = [int(part) for part in subnet_mask.strip().split('.')]
            if len(subnet_parts) == 4 and all(0 <= p <= 255 for p in subnet_parts):
                hex_subnet = ''.join(f'{p:02x}' for p in subnet_parts)
                cmd_subnet = f"00000A12{hex_subnet}"
                print(Fore.BLUE + f"[CMD]  {cmd_subnet} (Subnet Mask {subnet_mask})" + Style.RESET_ALL)
                send_can_command(sock, cmd_subnet)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Subnet value: '{subnet_mask}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Subnet: '{subnet_mask}', skipping." + Style.RESET_ALL)

    # --- DivertX Gateway ---
    gateway = config.get('DivertX', {}).get('Gateway')
    if gateway:
        try:
            gateway_parts = [int(part) for part in gateway.strip().split('.')]
            if len(gateway_parts) == 4 and all(0 <= p <= 255 for p in gateway_parts):
                hex_gateway = ''.join(f'{p:02x}' for p in gateway_parts)
                cmd_gateway = f"00000A13{hex_gateway}"
                print(Fore.BLUE + f"[CMD]  {cmd_gateway} (Gateway {gateway})" + Style.RESET_ALL)
                send_can_command(sock, cmd_gateway)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid DivertX.Gateway value: '{gateway}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing DivertX.Gateway: '{gateway}', skipping." + Style.RESET_ALL)

    # --- Destination IP ---
    dest_ip = config.get('Destination', {}).get('IP')
    if dest_ip:
        try:
            dest_ip_parts = [int(part) for part in dest_ip.strip().split('.')]
            if len(dest_ip_parts) == 4 and all(0 <= p <= 255 for p in dest_ip_parts):
                hex_dest_ip = ''.join(f'{p:02x}' for p in dest_ip_parts)
                cmd_dest_ip = f"00000A14{hex_dest_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_ip} (Destination IP {dest_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.IP value: '{dest_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.IP: '{dest_ip}', skipping." + Style.RESET_ALL)

    # --- Destination Port ---
    dest_port = config.get('Destination', {}).get('Port')
    if dest_port is not None:
        try:
            port_int = int(dest_port)
            if 0 <= port_int <= 65535:
                cmd_dest_port = f"00000A15{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_dest_port} (Destination Port {dest_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_dest_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Destination.Port value: '{dest_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Destination.Port: '{dest_port}', skipping." + Style.RESET_ALL)

    # --- EthernetMaster ---
    eth_master = config.get('EthernetMaster')
    if eth_master is not None:
        master_map = {'NO MASTER': '0', 'WCS': '1', 'PLC': '2'}
        master_digit = master_map.get(str(eth_master).upper(), '0')
        cmd_eth_master = f"00000A16{master_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_eth_master} (Ethernet Master: {eth_master})" + Style.RESET_ALL)
        send_can_command(sock, cmd_eth_master)
        time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = config.get('CANGateways', {})
    gateway_map = {'ENABLE': '1', 'DISABLE': '0'}
    gateway_cmds = [
        ('S2', '00000A18', 'Roller Clockwise'),
        ('S4', '00000A19', 'Roller Anticlockwise'),
        ('S1', '00000A1A', 'Belt Clockwise'),
        ('S3', '00000A1B', 'Belt Anticlockwise'),
        ('DivertXMotorControl', '00000A1C', 'Pop CAN'),
        ('Barcode1', '00000A1D', 'Barcode-1'),
        ('Barcode2', '00000A1E', 'Barcode-2'),
        ('Barcode3', '00000A1F', 'Barcode-3'),
        ('Barcode4', '00000A20', 'Barcode-4'),
    ]
    for key, opcode, desc in gateway_cmds:
        val = gateway_map.get(str(can_gateways.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Gateway {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- PopUpType ---
    pop_type_map = {'NINETY DEGREE': '1', 'DIVERTER LEFT': '2', 'DIVERTER RIGHT': '3', 'GATEWAY': '4'}
    pop_type_val = str(config.get('PopUpType', '')).strip()
    pop_type_digit = pop_type_map.get(pop_type_val.upper())
    if pop_type_digit:
        cmd_pop_type = f"00000A21{'000' + pop_type_digit}"
        print(Fore.BLUE + f"[CMD]  {cmd_pop_type} (PopUpType: {pop_type_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd_pop_type)
        time.sleep(0.2)
    elif pop_type_val:
        print(Fore.YELLOW + f"[!] Invalid PopUpType value: '{pop_type_val}', skipping." + Style.RESET_ALL)

    # --- Debug Mode ---
    debug_mode = config.get('Debug', {}).get('Mode')
    if debug_mode is not None:
        debug_mode_map = {'DISABLE': '0', 'UART': '1', 'ETHERNET': '3'}
        debug_digit = debug_mode_map.get(str(debug_mode).upper(), '0')
        cmd_debug_mode = f"00000A22{debug_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_debug_mode} (Debug Mode: {debug_mode})" + Style.RESET_ALL)
        send_can_command(sock, cmd_debug_mode)
        time.sleep(0.2)

    # --- Debug Device IP ---
    debug_ip = config.get('Debug', {}).get('DeviceIP')
    if debug_ip:
        try:
            debug_ip_parts = [int(part) for part in debug_ip.strip().split('.')]
            if len(debug_ip_parts) == 4 and all(0 <= p <= 255 for p in debug_ip_parts):
                hex_debug_ip = ''.join(f'{p:02x}' for p in debug_ip_parts)
                cmd_debug_ip = f"00000A23{hex_debug_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_ip} (Debug Device IP {debug_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DeviceIP value: '{debug_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DeviceIP: '{debug_ip}', skipping." + Style.RESET_ALL)

    # --- Debug Device Port ---
    debug_port = config.get('Debug', {}).get('DevicePort')
    if debug_port is not None:
        try:
            debug_port_int = int(debug_port)
            if 0 <= debug_port_int <= 65535:
                cmd_debug_port = f"00000A24{debug_port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_debug_port} (Debug Device Port {debug_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_debug_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid Debug.DevicePort value: '{debug_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing Debug.DevicePort: '{debug_port}', skipping." + Style.RESET_ALL)

    # --- ReverseCommand ---
    reverse_cmds = [
        ('S2', '00000A25', 'Roller Clockwise'),
        ('S4', '00000A26', 'Roller Anticlockwise'),
        ('S1', '00000A27', 'Belt Clockwise'),
        ('S3', '00000A28', 'Belt Anticlockwise'),
    ]
    reverse_map = {'ENABLE': '1', 'DISABLE': '0'}
    reverse_config = config.get('ReverseCommand', {})
    for key, opcode, desc in reverse_cmds:
        val = reverse_map.get(str(reverse_config.get(key, 'Disable')).upper(), '0')
        payload = '0001' if val == '1' else '0000'
        cmd = f"{opcode}{payload}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Reverse {desc} /{key}: {'Enable' if val == '1' else 'Disable'})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.5)

    # --- SlugFreeDelayTime ---
    slug_delay_cmds = [
        ('S2', '00000A29', 'Roller Clockwise'),
        ('S4', '00000A2A', 'Roller Anticlockwise'),
        ('S1', '00000A2B', 'Belt Clockwise'),
        ('S3', '00000A2C', 'Belt Anticlockwise'),
    ]
    slug_delay_config = config.get('SlugFreeDelayTime', {})
    for key, opcode, desc in slug_delay_cmds:
        raw_val = str(slug_delay_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Slug Free Delay {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] SlugFreeDelayTime for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing SlugFreeDelayTime for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- ToteRetryTime ---
    tote_retry_raw = str(config.get('ToteRetryTime', '0 ms')).strip().lower()
    try:
        tote_retry_ms = int(tote_retry_raw.replace('ms', '').strip())
        if 0 <= tote_retry_ms <= 65535:
            cmd_tote_retry = f"00000A2D{tote_retry_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_tote_retry} (Tote Retry Time: {tote_retry_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_tote_retry)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ToteRetryTime out of range: '{tote_retry_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing ToteRetryTime: '{tote_retry_raw}', skipping." + Style.RESET_ALL)

    # --- ToteCentreTimeout ---
    tote_centre_cmds = [
        ('S2', '00000A2E', 'Roller Clockwise'),
        ('S4', '00000A2F', 'Roller Anticlockwise'),
        ('S1', '00000A30', 'Belt Clockwise'),
        ('S3', '00000A31', 'Belt Anticlockwise'),
    ]
    tote_centre_config = config.get('ToteCentreTimeout', {})
    for key, opcode, desc in tote_centre_cmds:
        raw_val = str(tote_centre_config.get(key, '0 ms')).strip().lower()
        try:
            ms_val = int(raw_val.replace('ms', '').strip())
            if 0 <= ms_val <= 65535:
                cmd = f"{opcode}{ms_val:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd} (Tote Centre Timeout {desc} /{key}: {ms_val} ms)" + Style.RESET_ALL)
                send_can_command(sock, cmd)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] ToteCentreTimeout for {desc} /{key} out of range: '{ms_val}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteCentreTimeout for {desc} /{key}: '{raw_val}', skipping." + Style.RESET_ALL)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    plc_raw = str(config.get('PLCLoadPresenceFeedbackUpdateTime', '0 ms')).strip().lower()
    try:
        plc_ms = int(plc_raw.replace('ms', '').strip())
        if 0 <= plc_ms <= 65535:
            cmd_plc = f"00000A33{plc_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_plc} (PLC Load Presence Feedback Update Time: {plc_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_plc)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] PLCLoadPresenceFeedbackUpdateTime out of range: '{plc_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        print(Fore.YELLOW + f"[!] Error parsing PLCLoadPresenceFeedbackUpdateTime: '{plc_raw}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker IP ---
    mqtt_broker_ip = config.get('MQTTBroker', {}).get('IP')
    if mqtt_broker_ip:
        try:
            ip_parts = [int(part) for part in mqtt_broker_ip.strip().split('.')]
            if len(ip_parts) == 4 and all(0 <= p <= 255 for p in ip_parts):
                hex_ip = ''.join(f'{p:02x}' for p in ip_parts)
                cmd_mqtt_ip = f"00000A37{hex_ip}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_ip} (MQTT Broker IP {mqtt_broker_ip})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_ip)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.IP value: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.IP: '{mqtt_broker_ip}', skipping." + Style.RESET_ALL)

    # --- ToteTracking ---
    tote_tracking = config.get('ToteTracking', {}).get('Mode')
    if tote_tracking is not None:
        tracking_str_map = {'DISABLE': 0, 'CAN': 1, 'ETHERNET': 2}
        try:
            if isinstance(tote_tracking, str):
                tracking_mode = tracking_str_map.get(tote_tracking.upper(), 0)
            else:
                tracking_mode = int(tote_tracking)
            if 0 <= tracking_mode <= 2:
                mode_desc = {0: 'Disable', 1: 'CAN', 2: 'Ethernet'}.get(tracking_mode, 'Unknown')
                cmd_tote_tracking = f"00000A38{tracking_mode:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_tote_tracking} (Tote Tracking: {mode_desc})" + Style.RESET_ALL)
                send_can_command(sock, cmd_tote_tracking)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid ToteTracking.Mode value: '{tote_tracking}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing ToteTracking.Mode: '{tote_tracking}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Port ---
    mqtt_broker_port = config.get('MQTTBroker', {}).get('Port')
    if mqtt_broker_port is not None:
        try:
            port_int = int(mqtt_broker_port)
            if 1 <= port_int <= 65535:
                cmd_mqtt_port = f"00000A39{port_int:04x}"
                print(Fore.BLUE + f"[CMD]  {cmd_mqtt_port} (MQTT Broker Port {mqtt_broker_port})" + Style.RESET_ALL)
                send_can_command(sock, cmd_mqtt_port)
                time.sleep(0.2)
            else:
                print(Fore.YELLOW + f"[!] Invalid MQTTBroker.Port value: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)
        except Exception:
            print(Fore.YELLOW + f"[!] Error parsing MQTTBroker.Port: '{mqtt_broker_port}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Request Topic ---
    mqtt_request_topic = config.get('MQTTBroker', {}).get('RequestTopic')
    if mqtt_request_topic:
        try:
            cmd_req_topic = f"00000A3A{mqtt_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_req_topic} (MQTT Request Topic: {mqtt_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_req_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Request Topic: '{mqtt_request_topic}', skipping." + Style.RESET_ALL)

    # --- MQTTBroker Response Topic ---
    mqtt_response_topic = config.get('MQTTBroker', {}).get('ResponseTopic')
    if mqtt_response_topic:
        try:
            cmd_resp_topic = f"00000A3B{mqtt_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_resp_topic} (MQTT Response Topic: {mqtt_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_resp_topic)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending MQTT Response Topic: '{mqtt_response_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Request Topic ---
    scada_request_topic = config.get('SCADATopics', {}).get('RequestTopic')
    if scada_request_topic:
        try:
            cmd_scada_req = f"00000A3C{scada_request_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_req} (SCADA Request Topic: {scada_request_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_req)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Request Topic: '{scada_request_topic}', skipping." + Style.RESET_ALL)

    # --- SCADA Response Topic ---
    scada_response_topic = config.get('SCADATopics', {}).get('ResponseTopic')
    if scada_response_topic:
        try:
            cmd_scada_resp = f"00000A3D{scada_response_topic}"
            print(Fore.BLUE + f"[CMD]  {cmd_scada_resp} (SCADA Response Topic: {scada_response_topic})" + Style.RESET_ALL)
            send_can_command(sock, cmd_scada_resp)
            time.sleep(0.2)
        except Exception:
            print(Fore.YELLOW + f"[!] Error sending SCADA Response Topic: '{scada_response_topic}', skipping." + Style.RESET_ALL)

    # --- AltOutDirection ---
    alt_out_dir = config.get('AltOutDirection', {})
    alt_out_cmds = [
        ('S1', '00000A3E'), ('S2', '00000A3F'), ('S3', '00000A40'), ('S4', '00000A41'),
    ]
    for key, opcode in alt_out_cmds:
        raw = str(alt_out_dir.get(key, '0')).strip()
        try:
            int_val = int(raw)
        except ValueError:
            print(Fore.YELLOW + f"[!] AltOutDirection {key} value '{raw}' is not a number, skipping." + Style.RESET_ALL)
            continue
        cmd = f"{opcode}{int_val:04X}"
        print(Fore.BLUE + f"[CMD]  {cmd} (Alt Out Direction {key} -> S{int_val})" + Style.RESET_ALL)
        send_can_command(sock, cmd)
        time.sleep(0.2)

    # --- ForceDiversion Timeout ---
    force_div_timeout_raw = str(config.get('ForceDiversion', {}).get('Timeout', '0 ms')).strip().lower()
    try:
        fdt_ms = int(force_div_timeout_raw.replace('ms', '').strip())
        if 0 <= fdt_ms <= 65535:
            cmd_fdt = f"00000A42{fdt_ms:04x}"
            print(Fore.BLUE + f"[CMD]  {cmd_fdt} (Force Diversion Timeout: {fdt_ms} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd_fdt)
            time.sleep(0.2)
        else:
            print(Fore.YELLOW + f"[!] ForceDiversion.Timeout out of range: '{fdt_ms}', skipping." + Style.RESET_ALL)
    except Exception:
        pass

    # --- ForceDiversion Enable ---
    force_div_enable = config.get('ForceDiversion', {}).get('Enable')
    if force_div_enable is not None:
        fde_map = {'DISABLE': '0', 'ENABLE': '1'}
        fde_digit = fde_map.get(str(force_div_enable).upper(), '0')
        cmd_fde = f"00000A43{fde_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_fde} (Force Diversion Enable: {force_div_enable})" + Style.RESET_ALL)
        send_can_command(sock, cmd_fde)
        time.sleep(0.2)

    # --- Ethernet Log Port (0x34) ---
    eth_log_port = config.get('EthernetLogPort')
    if eth_log_port is not None:
        try:
            elp = int(eth_log_port)
            if 1 <= elp <= 65535:
                cmd_elp = f"00000A34{elp:04X}"
                print(Fore.BLUE + f"[CMD]  {cmd_elp} (Ethernet Log Port: {elp})" + Style.RESET_ALL)
                send_can_command(sock, cmd_elp)
                time.sleep(0.2)
        except Exception:
            pass

    # --- Input Ratio (0x44-0x47) ---
    input_ratio_cfg = config.get('InputRatio', {})
    for key, opcode in [('S1', '00000A44'), ('S2', '00000A45'), ('S3', '00000A46'), ('S4', '00000A47')]:
        val = input_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            iv = max(0, min(25, int(val)))
            cmd = f"{opcode}{iv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Input Ratio {key}: {iv})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer_cfg = config.get('InRatioTimer', {})
    for key, opcode in [('S1', '00000A48'), ('S2', '00000A49'), ('S3', '00000A4A'), ('S4', '00000A4B')]:
        val = inratio_timer_cfg.get(key)
        if val is None:
            continue
        try:
            tv = max(50, min(5000, int(str(val).lower().replace('ms', '').strip())))
            cmd = f"{opcode}{tv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (In-Ratio Timer {key}: {tv} ms)" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Device Type (0x4C-0x4F): 0=None 1=AT Card 2=RollX ---
    device_type_cfg = config.get('DeviceType', {})
    dtype_map = {'NONE': 0, 'AT CARD': 1, 'AT_CARD': 1, 'ROLLX': 2}
    for key, opcode in [('S1', '00000A4C'), ('S2', '00000A4D'), ('S3', '00000A4E'), ('S4', '00000A4F')]:
        val = device_type_cfg.get(key)
        if val is None:
            continue
        try:
            dv = dtype_map.get(str(val).upper().strip(), None)
            if dv is None:
                dv = max(0, min(2, int(val)))
            cmd = f"{opcode}{dv:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Device Type {key}: {val})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Divert-X Tag Number (0x51): 4 ASCII DECIMAL digits ---
    divertx_tag = config.get('DivertXTag')
    if divertx_tag is not None:
        try:
            tag = max(1, min(9999, int(divertx_tag)))
            cmd_tag = f"00000A51{tag:04d}"
            print(Fore.BLUE + f"[CMD]  {cmd_tag} (Divert-X Tag Number: {tag})" + Style.RESET_ALL)
            send_can_command(sock, cmd_tag)
            time.sleep(0.2)
        except Exception:
            pass

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights, 0..MAX_OUTPUT_RATIO(25) ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio_cfg = config.get('OutputRatio', {})
    for key, opcode in [('S1', '00000A53'), ('S2', '00000A54'), ('S3', '00000A55'), ('S4', '00000A56')]:
        val = output_ratio_cfg.get(key)
        if val is None:
            continue
        try:
            ov = max(0, min(25, int(val)))
            cmd = f"{opcode}{ov:04X}"
            print(Fore.BLUE + f"[CMD]  {cmd} (Output Ratio {key}: {ov})" + Style.RESET_ALL)
            send_can_command(sock, cmd)
            time.sleep(0.2)
        except Exception:
            pass

    # --- StoreParameter ---
    store_param = config.get('StoreParameter')
    if store_param is not None:
        store_digit = '1' if str(store_param).upper() in ('STORED', '1', 'ENABLE') else '0'
        cmd_store = f"00000A32{store_digit.zfill(4)}"
        print(Fore.BLUE + f"[CMD]  {cmd_store} (Store Parameter: {store_param})" + Style.RESET_ALL)
        send_can_command(sock, cmd_store)
        time.sleep(0.2)

    return True


def apply_motor_config(sock, config):
    """Apply motor parameters (Roller/Belt/Lifter) from a config dict."""
    motor_type_id_map = {"Roller": 1, "Belt": 2, "Lifter": 3}

    # Motor param name → (cmd_code, is_4byte) mapping
    motor_param_cmd_map = {
        "MotorRPM":         (CMD_MOTOR_RPM,         True),
        "Acceleration":     (CMD_MOTOR_ACCELERATION, True),
        "Deceleration":     (CMD_MOTOR_DECELERATION, True),
        "StopTime":         (CMD_STOP_TIME,          True),
        "EmptyStopTime":    (CMD_EMPTY_STOP_TIME,    True),
        "MotorOvercurrent": (CMD_MOTOR_OC,           True),
        "MotorSuddenStop":  (CMD_MOTOR_SUDDEN_STOP,  False),
        "MotorUndervoltage":(CMD_MOTOR_UV,           False),
        "MotorOvervoltage": (CMD_MOTOR_OV,           False),
        "MotorTicks":       (CMD_MOTOR_TICKS,        True),
        "StoreParameters":  (CMD_STORE_PARAMS,       False),
    }

    conveyor_side = 5  # DivertX Motor side

    motor_params = None
    if config and isinstance(config, dict):
        motor_params = config.get('MotorParameters')
    if not motor_params:
        json_path = os.path.join(os.path.dirname(__file__), 'motor_parameters.json')
        try:
            with open(json_path, 'r') as f:
                file_data = json.load(f)
                motor_params = file_data.get('MotorParameters', {})
        except Exception as e:
            print(Fore.RED + f"[x] Failed to load motor_parameters.json: {e}" + Style.RESET_ALL)
            return False

    if not motor_params:
        print(Fore.RED + "[x] No motor parameters found to display." + Style.RESET_ALL)
        return False

    print("\n" + Fore.CYAN + "=== Motor Parameters Configuration ===" + Style.RESET_ALL + "\n")

    def format_dict(d, indent=2):
        for key, value in d.items():
            if isinstance(value, dict):
                print(' ' * indent + Fore.YELLOW + f"{key}:" + Style.RESET_ALL)
                format_dict(value, indent + 2)
            else:
                print(' ' * indent + f"{key}: {value}")

    for motor_type_name, params in motor_params.items():
        print(Fore.GREEN + f"{motor_type_name}:" + Style.RESET_ALL)
        format_dict(params, indent=2)
        print()

    while True:
        user_input = input(Fore.CYAN + "Do you want to apply these motor parameters? (yes/no): " + Style.RESET_ALL).strip().lower()
        if user_input in ['y', 'yes']:
            break
        elif user_input in ['n', 'no']:
            print(Fore.YELLOW + "[!] Skipping motor parameter application." + Style.RESET_ALL)
            return False
        else:
            print(Fore.RED + "[x] Please enter 'yes' or 'no'." + Style.RESET_ALL)

    print(Fore.GREEN + "[✓] Sending motor parameter commands..." + Style.RESET_ALL)

    for motor_type_name, params in motor_params.items():
        motor_type_id = motor_type_id_map.get(motor_type_name)
        if motor_type_id is None:
            print(Fore.YELLOW + f"[!] Unknown motor type '{motor_type_name}', skipping." + Style.RESET_ALL)
            continue

        print(Fore.YELLOW + f"\n[→] Applying {motor_type_name} motor parameters (type id={motor_type_id})..." + Style.RESET_ALL)

        # --- Store Parameter ENABLE for this motor type ---
        cmd_store_enable = generate_command_with_flexibility(conveyor_side, motor_type_id, 1, CMD_STORE_PARAMS, CMD_TYPE_SET_CONFIG)
        print(Fore.MAGENTA + f"  [CMD]  {cmd_store_enable} ({motor_type_name} Store Parameter: ENABLE — unlocking EEPROM)" + Style.RESET_ALL)
        send_can_command(sock, cmd_store_enable)
        time.sleep(0.3)

        for param_name, param_value in params.items():
            cmd_info = motor_param_cmd_map.get(param_name)
            if cmd_info is None:
                print(Fore.YELLOW + f"  [!] No command mapping for '{param_name}', skipping." + Style.RESET_ALL)
                continue

            cmd_code, is_4byte = cmd_info

            if isinstance(param_value, str) and 'Unknown' in param_value:
                print(Fore.YELLOW + f"  [!] Skipping '{param_name}' — value not available: {param_value}" + Style.RESET_ALL)
                continue

            try:
                int_val = int(param_value)
            except (ValueError, TypeError):
                print(Fore.YELLOW + f"  [!] Invalid value for '{param_name}': '{param_value}', skipping." + Style.RESET_ALL)
                continue

            command = generate_command_with_flexibility(conveyor_side, motor_type_id, int_val, cmd_code, CMD_TYPE_SET_CONFIG)
            print(Fore.BLUE + f"  [CMD]  {command} ({motor_type_name} {param_name}: {int_val})" + Style.RESET_ALL)
            send_can_command(sock, command)
            time.sleep(0.2)

    print(Fore.GREEN + "[✓] Motor parameters applied." + Style.RESET_ALL)
    return True


def download_config_to_file(sock):
    """Read DivertX config from the device (via check commands) and save to JSON."""
    config = {}

    def check_param(cmd_type):
        try:
            command = generate_command_with_flexibility(0, 0, None, cmd_type, CMD_TYPE_CHECK_POP_UP_CONFIG)
            send_can_command(sock, command)
            sock.settimeout(5)
            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
            response_data = json.loads(response)
            system_code = response_data.get("SYSTEM_CODE", "")
            if len(system_code) >= 8:
                return system_code[8:]
            return None
        except Exception as e:
            print(Fore.YELLOW + f"[!] Could not read cmd 0x{cmd_type:02X}: {e}" + Style.RESET_ALL)
            return None

    print(Fore.CYAN + "\n[→] Downloading DivertX configuration from device..." + Style.RESET_ALL)

    # --- InOut ---
    data = check_param(CMD_CAN_IN_OUT_CONFIG)
    if data:
        inout_map = {"0": "None", "1": "Out", "2": "In"}
        keys = ["S1", "S2", "S3", "S4"]
        config["InOut"] = {keys[i]: inout_map.get(data[i], "None") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_DEFAULT_OUT_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- EthernetRetryCount ---
    data = check_param(CMD_WCS_RETRY_COUNTS_CONFIG)
    if data:
        try:
            config["EthernetRetryCount"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- ConveyorMode ---
    data = check_param(CMD_CONVEYOR_MODE_CONFIG)
    if data:
        mode_map = {"1": "Singulated", "2": "Slug", "3": "Disable"}
        try:
            config["ConveyorMode"] = mode_map.get(str(int(data, 16)), "Singulated")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CAN_ID ---
    can_id = {}
    for cmd, key in [
        (CMD_S1_CAN_ID_CONFIG, "S1"), (CMD_S2_CAN_ID_CONFIG, "S2"),
        (CMD_S3_CAN_ID_CONFIG, "S3"), (CMD_S4_CAN_ID_CONFIG, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG, "DivertXMotorControl"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                can_id[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if can_id:
        config["CAN_ID"] = can_id

    # --- BarcodePorts ---
    barcode_ports = {}
    for cmd, key in [
        (CMD_BARCODE_1_PORT_CONFIG, "Barcode1"), (CMD_BARCODE_2_PORT_CONFIG, "Barcode2"),
        (CMD_BARCODE_3_PORT_CONFIG, "Barcode3"), (CMD_BARCODE_4_PORT_CONFIG, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                barcode_ports[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if barcode_ports:
        config["BarcodePorts"] = barcode_ports

    # --- ParallelTransfer ---
    data = check_param(CMD_PARALLEL_TRANSFER_CONFIG)
    if data:
        pt_map = {"0": "Disable", "1": "Enable"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ParallelTransfer"] = {keys[i]: pt_map.get(data[i], "Disable") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- ToteRejectionFlow (accepts value 5 = Output Ratio) ---
    data = check_param(CMD_TOTE_REJECTION_FLOW_CONFIG)
    if data:
        flow_map = {"0": "WCS", "1": "Straight", "2": "Left", "3": "Right", "4": "I/O", "5": "Output Ratio"}
        keys = ["S1", "S2", "S3", "S4"]
        config["ToteRejectionFlow"] = {keys[i]: flow_map.get(data[i], "WCS") for i in range(min(4, len(data)))}
    time.sleep(0.2)

    # --- DivertX IP / Subnet / Gateway ---
    divertx = {}
    for cmd, field in [
        (CMD_DIVERT_X_IP_CONFIG, "IP"),
        (CMD_DIVERT_X_SUBNET_CONFIG, "Subnet"),
        (CMD_DIVERT_X_GATEWAY_CONFIG, "Gateway"),
    ]:
        data = check_param(cmd)
        if data and len(data) >= 8:
            try:
                parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
                divertx[field] = ".".join(parts)
            except Exception:
                pass
        time.sleep(0.2)
    if divertx:
        config["DivertX"] = divertx

    # --- Destination IP / Port ---
    destination = {}
    data = check_param(CMD_DEST_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            destination["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEST_PORT_CONFIG)
    if data:
        try:
            destination["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if destination:
        config["Destination"] = destination

    # --- EthernetMaster ---
    data = check_param(CMD_ETH_MASTER_CONFIG)
    if data:
        master_map = {"0": "No Master", "1": "WCS", "2": "PLC"}
        try:
            config["EthernetMaster"] = master_map.get(str(int(data, 16)), "No Master")
        except Exception:
            pass
    time.sleep(0.2)

    # --- CANGateways ---
    can_gateways = {}
    for cmd, key in [
        (CMD_S1_CAN_GATEWAY, "S1"), (CMD_S2_CAN_GATEWAY, "S2"),
        (CMD_S3_CAN_GATEWAY, "S3"), (CMD_S4_CAN_GATEWAY, "S4"),
        (CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY, "DivertXMotorControl"),
        (CMD_BARCODE_1_GATEWAY, "Barcode1"), (CMD_BARCODE_2_GATEWAY, "Barcode2"),
        (CMD_BARCODE_3_GATEWAY, "Barcode3"), (CMD_BARCODE_4_GATEWAY, "Barcode4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                can_gateways[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                can_gateways[key] = "Disable"
        time.sleep(0.2)
    if can_gateways:
        config["CANGateways"] = can_gateways

    # --- PopUpType ---
    data = check_param(CMD_POP_TYPE_CONFIG)
    if data:
        popup_map = {"1": "Ninety Degree", "2": "Diverter Left", "3": "Diverter Right", "4": "Gateway"}
        try:
            config["PopUpType"] = popup_map.get(str(int(data, 16)), "")
        except Exception:
            pass
    time.sleep(0.2)

    # --- Debug ---
    debug = {}
    data = check_param(CMD_DEBUG_MODE_CONFIG)
    if data:
        debug_mode_map = {"0": "Disable", "1": "UART", "3": "Ethernet"}
        try:
            debug["Mode"] = debug_mode_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_IP_CONFIG)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            debug["DeviceIP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_DEBUG_DEVICE_PORT_CONFIG)
    if data:
        try:
            debug["DevicePort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    if debug:
        config["Debug"] = debug

    # --- ReverseCommand ---
    reverse_cmd = {}
    for cmd, key in [
        (CMD_S1_REVERSE_CMD, "S1"), (CMD_S2_REVERSE_CMD, "S2"),
        (CMD_S3_REVERSE_CMD, "S3"), (CMD_S4_REVERSE_CMD, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                reverse_cmd[key] = "Enable" if int(data, 16) == 1 else "Disable"
            except Exception:
                reverse_cmd[key] = "Disable"
        time.sleep(0.2)
    if reverse_cmd:
        config["ReverseCommand"] = reverse_cmd

    # --- SlugFreeDelayTime ---
    slug_delay = {}
    for cmd, key in [
        (CMD_S1_SLUG_FREE_DELAY_TIME, "S1"), (CMD_S2_SLUG_FREE_DELAY_TIME, "S2"),
        (CMD_S3_SLUG_FREE_DELAY_TIME, "S3"), (CMD_S4_SLUG_FREE_DELAY_TIME, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                slug_delay[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if slug_delay:
        config["SlugFreeDelayTime"] = slug_delay

    # --- ToteRetryTime ---
    data = check_param(CMD_TOTE_RETRY_TIME)
    if data:
        try:
            config["ToteRetryTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- ToteCentreTimeout ---
    tote_centre = {}
    for cmd, key in [
        (CMD_S1_TOTE_CENTRE_TIMEOUT, "S1"), (CMD_S2_TOTE_CENTRE_TIMEOUT, "S2"),
        (CMD_S3_TOTE_CENTRE_TIMEOUT, "S3"), (CMD_S4_TOTE_CENTRE_TIMEOUT, "S4"),
    ]:
        data = check_param(cmd)
        if data:
            try:
                tote_centre[key] = f"{int(data, 16)} ms"
            except Exception:
                pass
        time.sleep(0.2)
    if tote_centre:
        config["ToteCentreTimeout"] = tote_centre

    # --- StoreParameter ---
    data = check_param(CMD_STORE_PARAMETER)
    if data:
        try:
            config["StoreParameter"] = "Stored" if int(data, 16) == 1 else "Not Stored"
        except Exception:
            pass
    time.sleep(0.2)

    # --- PLCLoadPresenceFeedbackUpdateTime ---
    data = check_param(CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME)
    if data:
        try:
            config["PLCLoadPresenceFeedbackUpdateTime"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)

    # --- EthernetLogPort ---
    data = check_param(CMD_ETHERNET_LOG_PORT)
    if data:
        try:
            config["EthernetLogPort"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)

    # --- FirmwareVersion ---
    data = check_param(CMD_FW_VERSION_CONFIG)
    if data and len(data) >= 4:
        try:
            fw_val = int(data[0:4], 16)
            major = (fw_val & 0xFF00) >> 8
            minor = fw_val & 0x00FF
            config["FirmwareVersion"] = f"{major}.{minor}"
        except Exception:
            pass
    time.sleep(0.2)

    # --- MQTTBroker ---
    mqtt_broker = {}
    data = check_param(CMD_SET_MQTT_BROKER_IP)
    if data and len(data) >= 8:
        try:
            parts = [str(int(data[i:i+2], 16)) for i in range(0, 8, 2)]
            mqtt_broker["IP"] = ".".join(parts)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_MQTT_BROKER_PORT)
    if data:
        try:
            mqtt_broker["Port"] = int(data, 16)
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_SET_REQUEST_TOPIC)
    if data:
        mqtt_broker["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_RESPONSE_TOPIC)
    if data:
        mqtt_broker["ResponseTopic"] = data
    time.sleep(0.2)
    if mqtt_broker:
        config["MQTTBroker"] = mqtt_broker

    # --- SCADATopics ---
    scada = {}
    data = check_param(CMD_SET_SCADA_REQUEST_TOPIC)
    if data:
        scada["RequestTopic"] = data
    time.sleep(0.2)
    data = check_param(CMD_SET_SCADA_RESPONSE_TOPIC)
    if data:
        scada["ResponseTopic"] = data
    time.sleep(0.2)
    if scada:
        config["SCADATopics"] = scada

    # --- ToteTracking ---
    data = check_param(CMD_ENABLE_TOTE_TRACKING)
    if data:
        tracking_map = {"0": "Disable", "1": "CAN", "2": "Ethernet"}
        try:
            config["ToteTracking"] = {"Mode": tracking_map.get(str(int(data, 16)), "Disable")}
        except Exception:
            pass
    time.sleep(0.2)

    # --- AltOutDirection ---
    alt_out = {}
    for cmd, key in [
        (CMD_S1_ALT_OUT_DIR_CONFIG, "S1"), (CMD_S2_ALT_OUT_DIR_CONFIG, "S2"),
        (CMD_S3_ALT_OUT_DIR_CONFIG, "S3"), (CMD_S4_ALT_OUT_DIR_CONFIG, "S4"),
    ]:
        data = check_param(cmd)
        if data is not None:
            try:
                alt_out[key] = str(int(data, 16))
            except Exception:
                alt_out[key] = "0"
        time.sleep(0.2)
    if alt_out:
        config["AltOutDirection"] = alt_out

    # --- ForceDiversion ---
    force_div = {}
    data = check_param(CMD_FORCE_DIV_TIMEOUT_CONFIG)
    if data:
        try:
            force_div["Timeout"] = f"{int(data, 16)} ms"
        except Exception:
            pass
    time.sleep(0.2)
    data = check_param(CMD_FORCE_DIV_ENABLE_CONFIG)
    if data:
        enable_map = {"0": "Disable", "1": "Enable"}
        try:
            force_div["Enable"] = enable_map.get(str(int(data, 16)), "Disable")
        except Exception:
            pass
    time.sleep(0.2)
    if force_div:
        config["ForceDiversion"] = force_div

    # --- Input Ratio (0x44-0x47) ---
    input_ratio = {}
    for cmd, key in [(CMD_S1_INPUT_RATIO_CONFIG, "S1"), (CMD_S2_INPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_INPUT_RATIO_CONFIG, "S3"), (CMD_S4_INPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                input_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if input_ratio:
        config["InputRatio"] = input_ratio

    # --- In-Ratio Timer (0x48-0x4B), ms ---
    inratio_timer = {}
    for cmd, key in [(CMD_S1_INRATIO_TIMER_CONFIG, "S1"), (CMD_S2_INRATIO_TIMER_CONFIG, "S2"),
                     (CMD_S3_INRATIO_TIMER_CONFIG, "S3"), (CMD_S4_INRATIO_TIMER_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                inratio_timer[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if inratio_timer:
        config["InRatioTimer"] = inratio_timer

    # --- Device Type (0x4C-0x4F + Pop-Up Ctrl 0x50) ---
    dtype_name = {0: "None", 1: "AT Card", 2: "RollX"}
    device_type = {}
    for cmd, key in [(CMD_S1_DEVICE_TYPE_CONFIG, "S1"), (CMD_S2_DEVICE_TYPE_CONFIG, "S2"),
                     (CMD_S3_DEVICE_TYPE_CONFIG, "S3"), (CMD_S4_DEVICE_TYPE_CONFIG, "S4"),
                     (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "PopUpControl")]:
        data = check_param(cmd)
        if data is not None:
            try:
                device_type[key] = dtype_name.get(int(data, 16), str(int(data, 16)))
            except Exception:
                pass
        time.sleep(0.2)
    if device_type:
        config["DeviceType"] = device_type

    # --- Divert-X Tag Number (0x51): read-back is DECIMAL (%04u) ---
    data = check_param(CMD_DIVERTX_TAG_CONFIG)
    if data is not None:
        try:
            config["DivertXTag"] = int(str(data).strip())
        except Exception:
            pass
    time.sleep(0.2)

    # --- Output Ratio (0x53-0x56) — Default_Output_Ratio wheel weights ---
    # NEW in v7: matches firmware CMD_S1..S4_OUTPUT_RATIO_CONFIG at 0x53-0x56.
    output_ratio = {}
    for cmd, key in [(CMD_S1_OUTPUT_RATIO_CONFIG, "S1"), (CMD_S2_OUTPUT_RATIO_CONFIG, "S2"),
                     (CMD_S3_OUTPUT_RATIO_CONFIG, "S3"), (CMD_S4_OUTPUT_RATIO_CONFIG, "S4")]:
        data = check_param(cmd)
        if data is not None:
            try:
                output_ratio[key] = int(data, 16)
            except Exception:
                pass
        time.sleep(0.2)
    if output_ratio:
        config["OutputRatio"] = output_ratio

    # ── Save to file via file dialog ──────────────────────────────────────────
    print(Fore.GREEN + "\n[✓] Configuration downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save DivertX Config JSON",
            defaultextension=".json",
            initialfile="divertx-config.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Configuration not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(config, f, indent=2)
        print(Fore.GREEN + f"[✓] DivertX config saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 16 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save config file: {e}" + Style.RESET_ALL)
        return False


def download_motor_config_to_file(sock):
    """Read Roller/Belt/Lifter motor params from the device and save to JSON."""
    motor_params = {}
    motor_types = {1: "Roller", 2: "Belt", 3: "Lifter"}
    conveyor_side = 5

    motor_check_cmds = [
        (CMD_MOTOR_RPM,         "MotorRPM"),
        (CMD_MOTOR_ACCELERATION,"Acceleration"),
        (CMD_MOTOR_DECELERATION,"Deceleration"),
        (CMD_STOP_TIME,         "StopTime"),
        (CMD_EMPTY_STOP_TIME,   "EmptyStopTime"),
        (CMD_MOTOR_OC,          "MotorOvercurrent"),
        (CMD_MOTOR_SUDDEN_STOP, "MotorSuddenStop"),
        (CMD_MOTOR_UV,          "MotorUndervoltage"),
        (CMD_MOTOR_OV,          "MotorOvervoltage"),
        (CMD_MOTOR_TICKS,       "MotorTicks"),
        (CMD_STORE_PARAMS,      "StoreParameters"),
    ]

    print(Fore.CYAN + "\n[->] Downloading Motor Parameters from device..." + Style.RESET_ALL)

    for motor_type_id, motor_type_name in motor_types.items():
        print(Fore.YELLOW + f"\n[?] Reading {motor_type_name} motor parameters..." + Style.RESET_ALL)
        params = {}

        for cmd_type, param_name in motor_check_cmds:
            try:
                command = generate_command_with_flexibility(conveyor_side, motor_type_id, None, cmd_type, CMD_TYPE_CHECK_CONFIG)
                send_can_command(sock, command)
                sock.settimeout(5)
                response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                try:
                    response_data = json.loads(response)
                    system_code = response_data.get("SYSTEM_CODE", "")
                    if len(system_code) >= 8:
                        additional_data = system_code[8:]
                        try:
                            value = int(additional_data, 16)
                            params[param_name] = value
                            print(Fore.GREEN + f"  [OK] {param_name}: {value}" + Style.RESET_ALL)
                        except Exception:
                            params[param_name] = f"Unknown command type in response: {cmd_type}"
                            print(Fore.YELLOW + f"  [!] {param_name}: parse error" + Style.RESET_ALL)
                    else:
                        params[param_name] = f"Unknown command type in response: {cmd_type}"
                        print(Fore.YELLOW + f"  [!] {param_name}: short response" + Style.RESET_ALL)
                except json.JSONDecodeError:
                    params[param_name] = f"Unknown command type in response: {cmd_type}"
                    print(Fore.YELLOW + f"  [!] {param_name}: JSON decode error" + Style.RESET_ALL)
            except Exception as e:
                params[param_name] = f"Unknown command type in response: {cmd_type}"
                print(Fore.YELLOW + f"  [!] {param_name}: {e}" + Style.RESET_ALL)
            time.sleep(0.2)

        motor_params[motor_type_name] = params

    result = {"MotorParameters": motor_params}

    print(Fore.GREEN + "\n[OK] Motor parameters downloaded. Choose where to save the file..." + Style.RESET_ALL)
    try:
        root = Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        file_path = filedialog.asksaveasfilename(
            title="Save Motor Parameters JSON",
            defaultextension=".json",
            initialfile="motor_parameters.json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        root.destroy()
        if not file_path:
            print(Fore.YELLOW + "[!] No file selected. Motor parameters not saved." + Style.RESET_ALL)
            return False
        with open(file_path, "w") as f:
            json.dump(result, f, indent=2)
        print(Fore.GREEN + f"[OK] Motor parameters saved to: {file_path}" + Style.RESET_ALL)
        print(Fore.CYAN + "[i] You can now use option 17 to re-apply this file to any device." + Style.RESET_ALL)
        return True
    except Exception as e:
        print(Fore.RED + f"[x] Failed to save motor parameters file: {e}" + Style.RESET_ALL)
        return False


def main():
    _banner()
    _edge("╭", "╮")
    _row("CONNECTION SETUP", _ACCENT + Style.BRIGHT)
    _edge("╰", "╯")
    print()
    ip = input(Fore.WHITE + "  Server IP    " + _MUTE + "›  " + Style.RESET_ALL).strip()
    while True:
        try:
            port = int(input(Fore.WHITE + "  Server Port  " + _MUTE + "›  " + Style.RESET_ALL).strip())
            break
        except ValueError:
            print(Fore.RED + "  [✗] Invalid port — must be a number." + Style.RESET_ALL)

    print(Fore.YELLOW + f"\n  [→] Connecting to {ip}:{port} ..." + Style.RESET_ALL)
    sock = connect_to_server(ip, port)
    if not sock:
        print(Fore.RED + "  [✗] Connection failed. Exiting." + Style.RESET_ALL)
        return
    _rule("─", Fore.CYAN)

    # ── Divert-X (Pop-Up) parameter handlers ──────────────────────────────
    cmd_handlers = {
        CMD_CAN_IN_OUT_CONFIG: get_in_out_params,
        CMD_TOTE_DEFAULT_OUT_CONFIG: get_tote_flow_params,
        CMD_WCS_RETRY_COUNTS_CONFIG: lambda: get_validated_input(
            "Enter ethernet retry count (0 : 5): ", valid_range=range(0, 6)),
        CMD_CONVEYOR_MODE_CONFIG: lambda: get_validated_input(
            "Enter conveyor mode (1: Singulated, 2: Slug, 3: Disable): ", valid_range=range(1, 4)),
        CMD_S1_CAN_ID_CONFIG: lambda: get_validated_input("Enter S1 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S2_CAN_ID_CONFIG: lambda: get_validated_input("Enter S2 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S3_CAN_ID_CONFIG: lambda: get_validated_input("Enter S3 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_S4_CAN_ID_CONFIG: lambda: get_validated_input("Enter S4 CAN ID (1 : 80) : ", valid_range=range(1, 81)),
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: lambda: get_validated_input(
            "Enter Divert-X Motor Control CAN ID (1 : 255) : ", valid_range=range(1, 255)),
        CMD_BARCODE_1_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 1 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_2_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 2 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_3_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 3 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_BARCODE_4_PORT_CONFIG: lambda: get_validated_input("Enter Barcode 4 Port (1 : 65535) : ", valid_range=range(1, 65536)),
        CMD_PARALLEL_TRANSFER_CONFIG: get_parallel_transfer_params,
        CMD_TOTE_REJECTION_FLOW_CONFIG: get_tote_flow_params,
        CMD_URL_CONFIG: lambda: input("Enter URL: ").strip(),
        CMD_DIVERT_X_IP_CONFIG: get_network_params,
        CMD_DIVERT_X_SUBNET_CONFIG: get_network_params,
        CMD_DIVERT_X_GATEWAY_CONFIG: get_network_params,
        CMD_DEST_IP_CONFIG: get_network_params,
        CMD_DEST_PORT_CONFIG: lambda: get_validated_input("Enter destination port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_ETH_MASTER_CONFIG: lambda: get_validated_input(
            "Enter ethernet master (0: No Master, 1: WCS, 2: PLC): ", valid_range=range(0, 3)),
        CMD_RESET_POP_UP: lambda: get_validated_input("Enter reset pop up (1: Reset): ", valid_range=[1]),
        CMD_S1_CAN_GATEWAY: lambda: get_validated_input("Enter S1 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_CAN_GATEWAY: lambda: get_validated_input("Enter S2 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_CAN_GATEWAY: lambda: get_validated_input("Enter S3 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_CAN_GATEWAY: lambda: get_validated_input("Enter S4 CAN Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: lambda: get_validated_input(
            "Enter Divert-X Motor Control Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_1_GATEWAY: lambda: get_validated_input("Enter Barcode 1 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_2_GATEWAY: lambda: get_validated_input("Enter Barcode 2 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_3_GATEWAY: lambda: get_validated_input("Enter Barcode 3 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_BARCODE_4_GATEWAY: lambda: get_validated_input("Enter Barcode 4 Gateway (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_POP_TYPE_CONFIG: lambda: get_validated_input(
            "Enter Pop Up Type (1: Ninety Degree, 2: Diverter Left, 3: Diverter Right, 4: Gateway): ",
            valid_range=range(0, 5)),
        CMD_DEBUG_MODE_CONFIG: lambda: get_validated_input(
            "Enter Debug Mode (0: Disable, 1: UART, 3: Ethernet): ", valid_range=[0, 1, 3]),
        CMD_DEBUG_DEVICE_IP_CONFIG: get_network_params,
        CMD_DEBUG_DEVICE_PORT_CONFIG: lambda: get_validated_input("Enter Debug Device Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_S1_REVERSE_CMD: lambda: get_validated_input("Enter S1 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S2_REVERSE_CMD: lambda: get_validated_input("Enter S2 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S3_REVERSE_CMD: lambda: get_validated_input("Enter S3 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S4_REVERSE_CMD: lambda: get_validated_input("Enter S4 Reverse Command (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_S1_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S1 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S2 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S3 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_SLUG_FREE_DELAY_TIME: lambda: get_validated_input("Enter S4 Slug Free Delay Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_TOTE_RETRY_TIME: lambda: get_validated_input("Enter Tote Retry Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S1_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S1 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S2_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S2 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S3_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S3 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_S4_TOTE_CENTRE_TIMEOUT: lambda: get_validated_input("Enter S4 Tote Centre Timeout (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_STORE_PARAMETER: lambda: get_validated_input("Enter Store Parameter (0: Disable, 1: Enable): ", valid_range=range(0, 2)),
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: lambda: get_validated_input(
            "Enter PLC Load Presence Feedback Update Time (0 : 65535): ", valid_range=range(0, 65536)),
        CMD_SET_MQTT_BROKER_IP: get_network_params,
        CMD_SET_MQTT_BROKER_PORT: lambda: get_validated_input("Enter MQTT Broker Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_REQUEST_TOPIC: lambda: input("Enter MQTT Request Topic: ").strip(),
        CMD_SET_RESPONSE_TOPIC: lambda: input("Enter MQTT Response Topic: ").strip(),
        CMD_ENABLE_TOTE_TRACKING: lambda: get_validated_input(
            "Enter Tote Tracking Mode (0: Disable, 1: CAN, 2: Ethernet): ", valid_range=range(0, 3)),
        CMD_ETHERNET_LOG_PORT: lambda: get_validated_input("Enter Ethernet Log Port (1 : 65535): ", valid_range=range(1, 65536)),
        CMD_SET_SCADA_REQUEST_TOPIC: lambda: input("Enter MQTT SCADA Request Topic: ").strip(),
        CMD_SET_SCADA_RESPONSE_TOPIC: lambda: input("Enter MQTT SCADA Response Topic: ").strip(),
        CMD_S1_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S1 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S2_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S2 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S3_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S3 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_S4_ALT_OUT_DIR_CONFIG: lambda: get_validated_input(
            "Enter S4 Alt Out Direction (dest 0: None, 1: S1, 2: S2, 3: S3, 4: S4): ", valid_range=range(0, 5)),
        CMD_FORCE_DIV_TIMEOUT_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Timeout (0 : 65535) ms: ", valid_range=range(0, 65536)),
        CMD_FORCE_DIV_ENABLE_CONFIG: lambda: get_validated_input(
            "Enter Force Diversion Enable (0: Disable, 1: Enable): ", valid_range=[0, 1]),
        CMD_S1_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_INPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Input Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S1_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S1 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S2_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S2 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S3_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S3 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S4_INRATIO_TIMER_CONFIG: lambda: get_validated_input("Enter S4 In-Ratio Timer (50 : 5000) ms: ", valid_range=range(50, 5001)),
        CMD_S1_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S1 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S2_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S2 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S3_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S3 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_S4_DEVICE_TYPE_CONFIG: lambda: get_validated_input("Enter S4 Device Type (0: None, 1: AT Card, 2: RollX): ", valid_range=range(0, 3)),
        CMD_DIVERTX_TAG_CONFIG: lambda: f"{get_validated_input('Enter Divert-X Tag Number (1 : 9999): ', valid_range=range(1, 10000)):04d}",
        # NEW in v7: Output-ratio wheel weights (Default_Output_Ratio mode) — 0..MAX_OUTPUT_RATIO
        CMD_S1_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S1 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S2_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S2 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S3_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S3 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
        CMD_S4_OUTPUT_RATIO_CONFIG: lambda: get_validated_input("Enter S4 Output Ratio (0 : 25): ", valid_range=range(0, 26)),
    }

    cmd_descriptions = {
        CMD_CAN_IN_OUT_CONFIG: "In/Out",
        CMD_TOTE_DEFAULT_OUT_CONFIG: "Tote Flow",
        CMD_WCS_RETRY_COUNTS_CONFIG: "Ethernet Retry Count",
        CMD_CONVEYOR_MODE_CONFIG: "Conveyor Mode",
        CMD_S1_CAN_ID_CONFIG: "S1 CAN ID",
        CMD_S2_CAN_ID_CONFIG: "S2 CAN ID",
        CMD_S3_CAN_ID_CONFIG: "S3 CAN ID",
        CMD_S4_CAN_ID_CONFIG: "S4 CAN ID",
        CMD_DIVERT_X_MOTOR_CONTROL_CAN_ID_CONFIG: "Divert-X Motor Control CAN ID",
        CMD_BARCODE_1_PORT_CONFIG: "Barcode 1 Port",
        CMD_BARCODE_2_PORT_CONFIG: "Barcode 2 Port",
        CMD_BARCODE_3_PORT_CONFIG: "Barcode 3 Port",
        CMD_BARCODE_4_PORT_CONFIG: "Barcode 4 Port",
        CMD_PARALLEL_TRANSFER_CONFIG: "Parallel Transfer",
        CMD_TOTE_REJECTION_FLOW_CONFIG: "Tote Rejection Flow",
        CMD_URL_CONFIG: "URL",
        CMD_DIVERT_X_IP_CONFIG: "Divert-X IP",
        CMD_DIVERT_X_SUBNET_CONFIG: "Divert-X Subnet",
        CMD_DIVERT_X_GATEWAY_CONFIG: "Divert-X Gateway",
        CMD_DEST_IP_CONFIG: "Destination IP",
        CMD_DEST_PORT_CONFIG: "Destination Port",
        CMD_ETH_MASTER_CONFIG: "Ethernet Master",
        CMD_RESET_POP_UP: "Reset Pop-Up",
        CMD_S1_CAN_GATEWAY: "S1 CAN Gateway",
        CMD_S2_CAN_GATEWAY: "S2 CAN Gateway",
        CMD_S3_CAN_GATEWAY: "S3 CAN Gateway",
        CMD_S4_CAN_GATEWAY: "S4 CAN Gateway",
        CMD_DIVERT_X_MOTOR_CONTROL_GATEWAY: "Divert-X Motor Control Gateway",
        CMD_BARCODE_1_GATEWAY: "Barcode 1 Gateway",
        CMD_BARCODE_2_GATEWAY: "Barcode 2 Gateway",
        CMD_BARCODE_3_GATEWAY: "Barcode 3 Gateway",
        CMD_BARCODE_4_GATEWAY: "Barcode 4 Gateway",
        CMD_POP_TYPE_CONFIG: "Pop-Up Type",
        CMD_DEBUG_MODE_CONFIG: "Debug Mode",
        CMD_DEBUG_DEVICE_IP_CONFIG: "Debug Device IP",
        CMD_DEBUG_DEVICE_PORT_CONFIG: "Debug Device Port",
        CMD_S1_REVERSE_CMD: "S1 Reverse Command",
        CMD_S2_REVERSE_CMD: "S2 Reverse Command",
        CMD_S3_REVERSE_CMD: "S3 Reverse Command",
        CMD_S4_REVERSE_CMD: "S4 Reverse Command",
        CMD_S1_SLUG_FREE_DELAY_TIME: "S1 Slug Free Delay Time",
        CMD_S2_SLUG_FREE_DELAY_TIME: "S2 Slug Free Delay Time",
        CMD_S3_SLUG_FREE_DELAY_TIME: "S3 Slug Free Delay Time",
        CMD_S4_SLUG_FREE_DELAY_TIME: "S4 Slug Free Delay Time",
        CMD_TOTE_RETRY_TIME: "Tote Retry Time",
        CMD_S1_TOTE_CENTRE_TIMEOUT: "S1 Tote Centre Timeout",
        CMD_S2_TOTE_CENTRE_TIMEOUT: "S2 Tote Centre Timeout",
        CMD_S3_TOTE_CENTRE_TIMEOUT: "S3 Tote Centre Timeout",
        CMD_S4_TOTE_CENTRE_TIMEOUT: "S4 Tote Centre Timeout",
        CMD_STORE_PARAMETER: "Store Parameter",
        CMD_PLC_LOAD_PRESENCE_FEEDBACK_UPDATE_TIME: "PLC Load Presence Feedback Update Time",
        CMD_SET_MQTT_BROKER_IP: "Set MQTT Broker IP",
        CMD_SET_MQTT_BROKER_PORT: "Set MQTT Broker Port",
        CMD_SET_REQUEST_TOPIC: "Set Request Topic",
        CMD_SET_RESPONSE_TOPIC: "Set Response Topic",
        CMD_ENABLE_TOTE_TRACKING: "Enable Tote Tracking",
        CMD_ETHERNET_LOG_PORT: "Ethernet Log Port",
        CMD_SET_SCADA_REQUEST_TOPIC: "Set SCADA Request Topic",
        CMD_SET_SCADA_RESPONSE_TOPIC: "Set SCADA Response Topic",
        CMD_S1_ALT_OUT_DIR_CONFIG: "S1 Alt Out Direction",
        CMD_S2_ALT_OUT_DIR_CONFIG: "S2 Alt Out Direction",
        CMD_S3_ALT_OUT_DIR_CONFIG: "S3 Alt Out Direction",
        CMD_S4_ALT_OUT_DIR_CONFIG: "S4 Alt Out Direction",
        CMD_FORCE_DIV_TIMEOUT_CONFIG: "Force Diversion Timeout",
        CMD_FORCE_DIV_ENABLE_CONFIG: "Force Diversion Enable",
        CMD_S1_INPUT_RATIO_CONFIG: "S1 Input Ratio",
        CMD_S2_INPUT_RATIO_CONFIG: "S2 Input Ratio",
        CMD_S3_INPUT_RATIO_CONFIG: "S3 Input Ratio",
        CMD_S4_INPUT_RATIO_CONFIG: "S4 Input Ratio",
        CMD_S1_INRATIO_TIMER_CONFIG: "S1 In-Ratio Timer",
        CMD_S2_INRATIO_TIMER_CONFIG: "S2 In-Ratio Timer",
        CMD_S3_INRATIO_TIMER_CONFIG: "S3 In-Ratio Timer",
        CMD_S4_INRATIO_TIMER_CONFIG: "S4 In-Ratio Timer",
        CMD_S1_DEVICE_TYPE_CONFIG: "S1 Device Type",
        CMD_S2_DEVICE_TYPE_CONFIG: "S2 Device Type",
        CMD_S3_DEVICE_TYPE_CONFIG: "S3 Device Type",
        CMD_S4_DEVICE_TYPE_CONFIG: "S4 Device Type",
        CMD_DIVERTX_TAG_CONFIG: "Divert-X Tag Number",
        # NEW in v7:
        CMD_S1_OUTPUT_RATIO_CONFIG: "S1 Output Ratio",
        CMD_S2_OUTPUT_RATIO_CONFIG: "S2 Output Ratio",
        CMD_S3_OUTPUT_RATIO_CONFIG: "S3 Output Ratio",
        CMD_S4_OUTPUT_RATIO_CONFIG: "S4 Output Ratio",
    }

    # ── Motor parameter handlers / descriptions ──────────────────────────
    motor_param_handlers = {
        CMD_MOTOR_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_MOTOR_ACCELERATION: lambda: get_validated_input("Enter Acceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DECELERATION: lambda: get_validated_input("Enter Deceleration (0–10000): ", range(0, 10001)),
        CMD_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_STOP_TIME: lambda: get_validated_input("Enter Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (ms, 0–60000): ", range(0, 60001)),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_MOTOR_OC: lambda: get_validated_input("Enter Overcurrent Threshold (1000–15000): ", range(1000, 15001)),
        CMD_MOTOR_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_MOTOR_UV: lambda: get_validated_input("Enter Undervoltage Threshold (3–22): ", range(3, 23)),
        CMD_MOTOR_OV: lambda: get_validated_input("Enter Overvoltage Threshold (22-30): ", range(22, 31)),
        CMD_MOTOR_TICKS: lambda: get_validated_input("Enter Ticks (0–65500): ", range(0, 65501)),
        CMD_STORE_PARAMS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
    }

    motor_param_descriptions = {
        CMD_MOTOR_RPM: "Motor RPM",
        CMD_MOTOR_ACCELERATION: "Acceleration",
        CMD_MOTOR_DECELERATION: "Deceleration",
        CMD_STOP_TIME: "Stop Time",
        CMD_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_RESET_DEVICE: "Reset Device",
        CMD_MOTOR_OC: "Motor Overcurrent",
        CMD_MOTOR_SUDDEN_STOP: "Motor Sudden Stop",
        CMD_MOTOR_UV: "Motor Undervoltage",
        CMD_MOTOR_OV: "Motor Overvoltage",
        CMD_MOTOR_TICKS: "Motor Ticks",
        CMD_STORE_PARAMS: "Store Parameters",
    }

    # ── Conveyor-card parameter handlers / descriptions ─────────────────
    conveyor_param_descriptions = {
        CMD_SET_RPM: "Motor RPM", CMD_SET_ACCELERATION: "Acceleration",
        CMD_SET_DECELERATION: "Deceleration", CMD_SET_MOTOR_DIRECTION: "Motor Direction",
        CMD_SET_TOTAL_CARDS: "Total Cards", CMD_SET_CONVEYOR_MODE: "Conveyor Mode",
        CMD_SET_STOP_TIME: "Stop Time", CMD_SET_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_SET_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_SET_UNIQUE_ID: "Unique ID", CMD_SET_ADDRESSING_MODE: "Addressing Mode",
        CMD_RESET_DEVICE: "Reset Device", CMD_SET_MOTOR_ON_TH: "Motor On Threshold",
        CMD_SET_DEBUG_MODE: "Debug Mode", CMD_SET_SUDDEN_STOP: "Sudden Stop",
        CMD_SET_LOW_VOLTAGE_TH: "Low Voltage Threshold", CMD_SET_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_SET_CRATE_JAM_TIME: "Crate Jam Time", CMD_SET_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_SET_MERGER_MODE: "Merger Mode", CMD_SET_GRAVITY_MODE: "Gravity Mode",
        CMD_SET_CAN_RETRY_TIME: "CAN Retry Time", CMD_SET_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_SET_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_SET_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_SET_CURRENT_PRINT: "Current Print", CMD_SET_VOLTAGE_PRINT: "Voltage Print",
        CMD_SET_RPM_PRINT: "RPM Print", CMD_SET_CROSSOVER_MODE: "Crossover Mode",
        CMD_SET_REVERSE_MODE: "Reverse Mode", CMD_SET_SENSOR_MODE: "Sensor Mode",
        CMD_SET_STORE_PARAMETERS: "Store Parameters", CMD_SET_LOG_LEVEL: "Log Level",
        CMD_SET_MODBUS_MODE: "Modbus Mode", CMD_SET_BAUDRATE: "Baudrate",
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_SET_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_SET_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_SET_RESET_SIGNAL_MODE: "Reset Signal Mode",
    }

    conveyor_param_descriptions_check = {
        CMD_CHECK_RPM: "Motor RPM", CMD_CHECK_ACCELERATION: "Acceleration",
        CMD_CHECK_DECELERATION: "Deceleration", CMD_CHECK_MOTOR_DIRECTION: "Motor Direction",
        CMD_CHECK_TOTAL_CARDS: "Total Cards", CMD_CHECK_CONVEYOR_MODE: "Conveyor Mode",
        CMD_CHECK_STOP_TIME: "Stop Time", CMD_CHECK_EMPTY_STOP_TIME: "Empty Stop Time",
        CMD_CHECK_ERROR_DESTINATION_ADDRESS: "Error Destination Address",
        CMD_CHECK_MOTOR_ON_TH: "Motor On Threshold",
        CMD_CHECK_DEBUG_MODE: "Debug Mode", CMD_CHECK_SUDDEN_STOP: "Sudden Stop",
        CMD_CHECK_LOW_VOLTAGE_TH: "Low Voltage Threshold",
        CMD_CHECK_HIGH_VOLTAGE_TH: "High Voltage Threshold",
        CMD_CHECK_CRATE_JAM_TIME: "Crate Jam Time",
        CMD_CHECK_MOTOR_TICKS_TH: "Motor Ticks Threshold",
        CMD_CHECK_MERGER_MODE: "Merger Mode", CMD_CHECK_GRAVITY_MODE: "Gravity Mode",
        CMD_CHECK_CAN_RETRY_TIME: "CAN Retry Time",
        CMD_CHECK_SLUG_CRATE_JAM_TICKS: "Slug Crate Jam Ticks",
        CMD_CHECK_SLUG_NEAR_BOX_TICKS: "Slug Near Box Ticks",
        CMD_CHECK_BOX_PASS_TIME_TH: "Box Pass Time Threshold",
        CMD_CHECK_CROSSOVER_MODE: "Crossover Mode",
        CMD_CHECK_REVERSE_MODE: "Reverse Mode", CMD_CHECK_SENSOR_MODE: "Sensor Mode",
        CMD_CHECK_STORE_PARAMETERS: "Store Parameters",
        CMD_CHECK_FIRMWARE_VERSION: "Firmware Version",
        CMD_CHECK_LOG_LEVEL: "Log Level", CMD_CHECK_MODBUS_MODE: "Modbus Mode",
        CMD_CHECK_BAUDRATE: "Baudrate",
        CMD_CHECK_PLC_MOTOR_CONTROL_STOP_TIME: "PLC Motor Control Stop Time",
        CMD_CHECK_DELAY_SLUG_FREE_TIME: "Delay Slug Free Time",
        CMD_CHECK_ERROR_SIGNAL_MODE: "Error Signal Mode",
        CMD_CHECK_RESET_SIGNAL_MODE: "Reset Signal Mode"
    }

    conveyor_param_handlers = {
        CMD_SET_RPM: lambda: get_validated_input("Enter Motor RPM (50–395): ", range(50, 396)),
        CMD_SET_ACCELERATION: lambda: get_validated_input("Enter Acceleration (250–10000): ", range(250, 10001)),
        CMD_SET_DECELERATION: lambda: get_validated_input("Enter Deceleration (250–10000): ", range(250, 10001)),
        CMD_SET_MOTOR_DIRECTION: lambda: get_validated_input("Enter Direction (0: Clockwise, 1: Anticlockwise): ", [0, 1]),
        CMD_SET_STOP_TIME: lambda: get_validated_input("Enter Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_EMPTY_STOP_TIME: lambda: get_validated_input("Enter Empty Stop Time (0–60000): ", range(0, 60001)),
        CMD_SET_ERROR_DESTINATION_ADDRESS: lambda: get_validated_input("Enter Error Destination Address (0–255): ", range(0, 256)),
        CMD_SET_UNIQUE_ID: lambda: get_validated_input("Enter Unique ID (0–255): ", range(0, 256)),
        CMD_SET_ADDRESSING_MODE: lambda: get_validated_input("Enter Addressing Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_RESET_DEVICE: lambda: get_validated_input("Reset Device (1: Reset): ", range(0, 2)),
        CMD_SET_TOTAL_CARDS: lambda: get_validated_input("Enter Total Cards (0–255): ", range(0, 256)),
        CMD_SET_CONVEYOR_MODE: lambda: get_validated_input("Enter Conveyor Mode (1: Singulated, 2: Slug, 3: Disable): ", range(1, 4)),
        CMD_SET_MOTOR_ON_TH: lambda: get_validated_input("Enter Motor On Threshold (0–10000): ", range(0, 10001)),
        CMD_SET_DEBUG_MODE: lambda: get_validated_input("Enter Debug Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SUDDEN_STOP: lambda: get_validated_input("Enter Sudden Stop Command (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOW_VOLTAGE_TH: lambda: get_validated_input("Enter Low Voltage Threshold (3–22): ", range(3, 23)),
        CMD_SET_HIGH_VOLTAGE_TH: lambda: get_validated_input("Enter High Voltage Threshold (22-30): ", range(22, 31)),
        CMD_SET_CRATE_JAM_TIME: lambda: get_validated_input("Enter Crate Jam Time (0–60000): ", range(0, 60001)),
        CMD_SET_MOTOR_TICKS_TH: lambda: get_validated_input("Enter Motor Ticks Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_MERGER_MODE: lambda: get_validated_input("Enter Merger Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_GRAVITY_MODE: lambda: get_validated_input("Enter Gravity Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CAN_RETRY_TIME: lambda: get_validated_input("Enter CAN Retry Time (0–65535): ", range(0, 65536)),
        CMD_SET_SLUG_CRATE_JAM_TICKS: lambda: get_validated_input("Enter Slug Crate Jam Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_SLUG_NEAR_BOX_TICKS: lambda: get_validated_input("Enter Slug Near Box Ticks (0–65500): ", range(0, 65501)),
        CMD_SET_BOX_PASS_TIME_TH: lambda: get_validated_input("Enter Box Pass Time Threshold (0–65500): ", range(0, 65501)),
        CMD_SET_CURRENT_PRINT: lambda: get_validated_input("Enter Current Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_VOLTAGE_PRINT: lambda: get_validated_input("Enter Voltage Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_RPM_PRINT: lambda: get_validated_input("Enter RPM Print (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_CROSSOVER_MODE: lambda: get_validated_input("Enter Crossover Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_REVERSE_MODE: lambda: get_validated_input("Enter Reverse Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_SENSOR_MODE: lambda: get_validated_input("Enter Sensor Mode (0: Dark, 1: Light): ", [0, 1]),
        CMD_SET_STORE_PARAMETERS: lambda: get_validated_input("Store Parameters (0: Disable - 1: Enable): ", range(0, 2)),
        CMD_SET_LOG_LEVEL: lambda: get_validated_input("Enter Log Level (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_MODBUS_MODE: lambda: get_validated_input("Enter Modbus Mode (0: Disable, 1: Enable): ", [0, 1]),
        CMD_SET_BAUDRATE: lambda: get_validated_input("Enter Baudrate (0: 9600, 1: 115200): ", [0, 1]),
        CMD_SET_PLC_MOTOR_CONTROL_STOP_TIME: lambda: get_validated_input("Enter PLC Motor Control Stop Time (0–65535): ", range(0, 65536)),
        CMD_SET_DELAY_SLUG_FREE_TIME: lambda: get_validated_input("Enter Delay Slug Free Time (0–65535): ", range(0, 65536)),
        CMD_SET_ERROR_SIGNAL_MODE: lambda: get_validated_input("Enter Error Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
        CMD_SET_RESET_SIGNAL_MODE: lambda: get_validated_input("Enter Reset Signal Mode (0: Stable, 1: Pulsating): ", [0, 1]),
    }

    try:
        while True:
            _print_menu(connected_to=f"{ip}:{port}")

            try:
                selection = int(input(Fore.CYAN + Style.BRIGHT + "\n  ❯  Select option  " + Fore.WHITE + Style.DIM + "›  " + Style.RESET_ALL))

                # File-driven configuration
                if selection == SELECTION_CONFIGURE_WITH_FILE:
                    config = load_configuration_file()
                    if config:
                        print(Fore.BLUE + "[✓] Configuration loaded successfully!" + Style.RESET_ALL)
                        print(Fore.YELLOW + "\n[!] Applying configuration to the device..." + Style.RESET_ALL)
                        if apply_config(sock, config):
                            print(Fore.GREEN + "[✓] Configuration applied successfully!" + Style.RESET_ALL)
                            time.sleep(0.2)
                            print(Fore.MAGENTA + "[SYS]  Resetting..." + Style.RESET_ALL)
                            send_can_command(sock, '00000a170001')
                        else:
                            print(Fore.RED + "[x] Failed to apply configuration" + Style.RESET_ALL)
                    continue
            except ValueError:
                print(Fore.RED + "  [✗] Invalid selection — enter a number." + Style.RESET_ALL)
                continue

            if selection == SELECTION_SET_SINGLE_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                print(Fore.GREEN + "1. In/Out" + Style.RESET_ALL)
                print(Fore.GREEN + "2. Tote Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "3. Ethernet Retry Count" + Style.RESET_ALL)
                print(Fore.GREEN + "4. Conveyor Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "5. S1 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "6. S2 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "7. S3 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "8. S4 CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "9. Divert-X Motor Control CAN ID" + Style.RESET_ALL)
                print(Fore.GREEN + "10. Barcode 1 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "11. Barcode 2 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "12. Barcode 3 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "13. Barcode 4 Port" + Style.RESET_ALL)
                print(Fore.GREEN + "14. Parallel Transfer" + Style.RESET_ALL)
                print(Fore.GREEN + "15. Tote Rejection Flow" + Style.RESET_ALL)
                print(Fore.GREEN + "16. URL" + Style.RESET_ALL)
                print(Fore.GREEN + "17. Divert-X IP" + Style.RESET_ALL)
                print(Fore.GREEN + "18. Divert-X Subnet" + Style.RESET_ALL)
                print(Fore.GREEN + "19. Divert-X Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "20. Destination IP" + Style.RESET_ALL)
                print(Fore.GREEN + "21. Destination Port" + Style.RESET_ALL)
                print(Fore.GREEN + "22. Ethernet Master" + Style.RESET_ALL)
                print(Fore.GREEN + "23. Reset Pop Up" + Style.RESET_ALL)
                print(Fore.GREEN + "24. S1 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "25. S2 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "26. S3 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "27. S4 CAN Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "28. Divert-X Motor Control Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "29. Barcode 1 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "30. Barcode 2 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "31. Barcode 3 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "32. Barcode 4 Gateway" + Style.RESET_ALL)
                print(Fore.GREEN + "33. Pop Up Type" + Style.RESET_ALL)
                print(Fore.GREEN + "34. Debug Mode" + Style.RESET_ALL)
                print(Fore.GREEN + "35. Debug Device IP" + Style.RESET_ALL)
                print(Fore.GREEN + "36. Debug Device Port" + Style.RESET_ALL)
                print(Fore.GREEN + "37. S1 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "38. S2 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "39. S3 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "40. S4 Reverse Command" + Style.RESET_ALL)
                print(Fore.GREEN + "41. S1 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "42. S2 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "43. S3 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "44. S4 Slug Free Delay Time" + Style.RESET_ALL)
                print(Fore.GREEN + "45. Tote Retry Time" + Style.RESET_ALL)
                print(Fore.GREEN + "46. S1 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "47. S2 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "48. S3 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "49. S4 Tote Centre Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "50. Store Parameter" + Style.RESET_ALL)
                print(Fore.GREEN + "51. PLC Load Presence Feedback Update Time" + Style.RESET_ALL)
                print(Fore.GREEN + "52. Ethernet Log Port" + Style.RESET_ALL)
                print(Fore.GREEN + "55. Set MQTT Broker IP" + Style.RESET_ALL)
                print(Fore.GREEN + "57. Set MQTT Broker Port" + Style.RESET_ALL)
                print(Fore.GREEN + "58. Set MQTT Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "59. Set MQTT Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "60. Set SCADA Request Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "61. Set SCADA Response Topic" + Style.RESET_ALL)
                print(Fore.GREEN + "62. S1 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "63. S2 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "64. S3 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "65. S4 Alt Out Direction" + Style.RESET_ALL)
                print(Fore.GREEN + "66. Force Diversion Timeout" + Style.RESET_ALL)
                print(Fore.GREEN + "67. Force Diversion Enable" + Style.RESET_ALL)
                print(Fore.GREEN + "56. Enable Tote Tracking" + Style.RESET_ALL)
                print(Fore.GREEN + "68. S1 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "69. S2 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "70. S3 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "71. S4 Input Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "72. S1 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "73. S2 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "74. S3 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "75. S4 In-Ratio Timer" + Style.RESET_ALL)
                print(Fore.GREEN + "76. S1 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "77. S2 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "78. S3 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "79. S4 Device Type" + Style.RESET_ALL)
                print(Fore.GREEN + "81. Divert-X Tag Number" + Style.RESET_ALL)
                # NEW in v7 — Output-ratio wheel (Default_Output_Ratio mode)
                print(Fore.GREEN + "83. S1 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "84. S2 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "85. S3 Output Ratio" + Style.RESET_ALL)
                print(Fore.GREEN + "86. S4 Output Ratio" + Style.RESET_ALL)

                cmd_type = int(input(Fore.CYAN + "Enter Config Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                param_list = None

                if cmd_type in cmd_handlers:
                    param_list = cmd_handlers[cmd_type]()
                else:
                    print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                    continue

                if param_list is not None:
                    command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                    if cmd_type == 50:
                        print(Fore.BLUE + f"[CMD] Sending Store Parameter command: {command}" + Style.RESET_ALL)
                    send_can_command(sock, command)
                else:
                    print(Fore.RED + "[x] Invalid parameters. Command not sent." + Style.RESET_ALL)

            elif selection == SELECTION_SET_ALL_PARAM:
                decesion_type = CMD_TYPE_SET_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all parameters..." + Style.RESET_ALL)
                for cmd_type, handler in cmd_handlers.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        try:
                            description = cmd_descriptions.get(cmd_type, f"Unknown Command Type {cmd_type:02X}")
                            skip = input(Fore.CYAN + f"\n[?] Do you want to configure {description}? (y/n): " + Style.RESET_ALL).strip().lower()
                            if skip == 'n' or skip == 'no':
                                print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                                continue
                            print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                            param_list = handler()
                            if param_list is not None:
                                command = generate_command_with_flexibility(0, 0, param_list, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_SINGLE_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Available Commands:" + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    if cmd_type != CMD_RESET_POP_UP:
                        print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Command (e.g., 1 for In/Out): " + Style.RESET_ALL))
                    if cmd_type not in cmd_handlers or cmd_type == CMD_RESET_POP_UP:
                        print(Fore.RED + "[x] Invalid command type. Command not sent." + Style.RESET_ALL)
                        continue
                    command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        _device_ip = response_data.get("IP", "Unknown IP")
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The server might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_ALL_PARAM:
                decesion_type = CMD_TYPE_CHECK_POP_UP_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all parameters..." + Style.RESET_ALL)
                for cmd_type, description in cmd_descriptions.items():
                    try:
                        if cmd_type != CMD_RESET_POP_UP:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                _device_ip = response_data.get("IP", "Unknown IP")
                                system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                # --- check-only params (read-only) ---
                for cmd_type, description in [(CMD_FW_VERSION_CONFIG, "Firmware Version"),
                                             (CMD_POP_CTRL_DEVICE_TYPE_CONFIG, "Pop-Up Control Device Type")]:
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("All parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Health Check..." + Style.RESET_ALL)
                cmd_health_check_descriptions = {CMD_CHECK_DIVERT_X_ERROR: "Divert-X Error"}
                for cmd_type, description in cmd_health_check_descriptions.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(0, 0, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            _device_ip = response_data.get("IP", "Unknown IP")
                            system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + f"[x] Failed to parse JSON response for {description}." + Style.RESET_ALL)
                    except socket.timeout:
                        print(Fore.RED + f"[x] No response received for {description}. The server might be busy or unresponsive." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while processing {description}: {e}" + Style.RESET_ALL)
                _done("Health check complete")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type}. {description}" + Style.RESET_ALL)
                try:
                    conveyor_side = 5
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in motor_param_handlers:
                        print(Fore.RED + "[x] Invalid motor command type." + Style.RESET_ALL)
                        continue
                    param = motor_param_handlers[cmd_type]()
                    if param is not None:
                        command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                        send_can_command(sock, command)
                    else:
                        print(Fore.RED + "[x] Invalid input. Command not sent." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all motor parameters..." + Style.RESET_ALL)
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        user_input = input(Fore.CYAN + f"\n[?] Do you want to configure '{description}'? (y/n): " + Style.RESET_ALL).strip().lower()
                        if user_input in ['n', 'no']:
                            print(Fore.YELLOW + f"[!] Skipping {description}." + Style.RESET_ALL)
                            continue
                        print(Fore.GREEN + f"[?] Configuring {description}..." + Style.RESET_ALL)
                        try:
                            param = motor_param_handlers[cmd_type]()
                            if param is not None:
                                command = generate_command_with_flexibility(conveyor_side, motor_type, param, cmd_type, decesion_type)
                                send_can_command(sock, command)
                            else:
                                print(Fore.RED + f"[x] Skipping {description} due to invalid input." + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Available Motor Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Motor Check Command: " + Style.RESET_ALL))
                    if cmd_type != CMD_RESET_DEVICE:
                        if cmd_type not in motor_param_descriptions:
                            print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                            continue
                        command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_DIVERT_X_MOTOR_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                motor_type = get_motor_type()
                print(Fore.GREEN + f"Selected Motor Type: {motor_type}" + Style.RESET_ALL)
                conveyor_side = 5
                print(Fore.YELLOW + "\n[?] Checking all motor parameters..." + Style.RESET_ALL)
                for cmd_type, description in motor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE:
                        try:
                            print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                            command = generate_command_with_flexibility(conveyor_side, motor_type, None, cmd_type, decesion_type)
                            send_can_command(sock, command)
                            sock.settimeout(5)
                            response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                            try:
                                response_data = json.loads(response)
                                system_code = response_data.get("SYSTEM_CODE", "Unknown")
                                parse_system_code(system_code)
                            except json.JSONDecodeError:
                                print(Fore.RED + f"[x] Failed to parse JSON for {description}" + Style.RESET_ALL)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All motor parameters checked")
                _pause()

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Available Config Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions.items():
                    print(Fore.GREEN + f"{int(cmd_type):02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Config Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    param = conveyor_param_handlers[cmd_type]()
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                    command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                    send_can_command(sock, command)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_SET_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_SET_CONFIG
                print(Fore.YELLOW + "\n[?] Setting all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                for cmd_type, description in conveyor_param_descriptions.items():
                    if cmd_type != CMD_RESET_DEVICE and cmd_type != CMD_UNIQUE_ADDRESS and cmd_type != CMD_ADDRESSING_MODE:
                        try:
                            print(Fore.GREEN + f"[?] Setting {description}..." + Style.RESET_ALL)
                            param = conveyor_param_handlers[cmd_type]()
                            command = generate_command_with_flexibility(conveyor_side, card_id, param, cmd_type, decesion_type)
                            send_can_command(sock, command)
                        except Exception as e:
                            print(Fore.RED + f"[x] Error while setting {description}: {e}" + Style.RESET_ALL)

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_SINGLE:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Available Check Commands:" + Style.RESET_ALL)
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    print(Fore.GREEN + f"{cmd_type:02d}. {description}" + Style.RESET_ALL)
                try:
                    cmd_type = int(input(Fore.CYAN + "Enter Check Command: " + Style.RESET_ALL))
                    if cmd_type not in conveyor_param_descriptions_check:
                        print(Fore.RED + "[x] Invalid command type." + Style.RESET_ALL)
                        continue
                    conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                    card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error: {e}" + Style.RESET_ALL)
                else:
                    _pause()

            elif selection == SELECTION_CHECK_CONVEYOR_CARD_PARAM_ALL:
                decesion_type = CMD_TYPE_CHECK_CONFIG
                print(Fore.YELLOW + "\n[?] Checking all conveyor card parameters..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4:S4): ", range(0, 5))
                card_id = get_validated_input("Enter Card ID (Range: 1 - 100): ", range(1, 101))
                for cmd_type, description in conveyor_param_descriptions_check.items():
                    try:
                        print(Fore.GREEN + f"[?] Checking {description}..." + Style.RESET_ALL)
                        command = generate_command_with_flexibility(conveyor_side, card_id, None, cmd_type, decesion_type)
                        send_can_command(sock, command)
                        sock.settimeout(5)
                        response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                        try:
                            response_data = json.loads(response)
                            system_code = response_data.get("SYSTEM_CODE", "Unknown")
                            parse_system_code(system_code)
                        except json.JSONDecodeError:
                            print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                    except Exception as e:
                        print(Fore.RED + f"[x] Error while checking {description}: {e}" + Style.RESET_ALL)
                _done("All conveyor card parameters checked")
                _pause()

            elif selection == SELECTION_SET_DIVERT_X_MOTOR_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Divert-X Motor Health Check..." + Style.RESET_ALL)
                try:
                    command = generate_command_with_flexibility(5, 0, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Motor health check complete")
                _pause()

            elif selection == SELECTION_CONVEYOR_CARD_HEALTH_CHECK:
                decesion_type = CMD_TYPE_HEALTH_CHECK
                print(Fore.YELLOW + "\n[?] Conveyor Card Health Check..." + Style.RESET_ALL)
                conveyor_side = get_validated_input("Enter Conveyor Side (1: S1, 2: S2, 3: S3, 4: S4): ", range(1, 5))
                card_id = get_validated_input("Enter Card ID (Note: 255 for all cards): ", range(1, 256))
                try:
                    command = generate_command_with_flexibility(conveyor_side, card_id, None, CMD_CHECK_DIVERT_X_ERROR, decesion_type)
                    send_can_command(sock, command)
                    sock.settimeout(5)
                    response = sock.recv(1024).decode("utf-8", errors="replace").strip()
                    try:
                        response_data = json.loads(response)
                        system_code = response_data.get("SYSTEM_CODE", "Unknown SYSTEM_CODE")
                        parse_system_code(system_code)
                    except json.JSONDecodeError:
                        print(Fore.RED + "[x] Failed to parse JSON response." + Style.RESET_ALL)
                except socket.timeout:
                    print(Fore.RED + "[x] No response received. The device might be busy or unresponsive." + Style.RESET_ALL)
                except Exception as e:
                    print(Fore.RED + f"[x] Error while receiving response: {e}" + Style.RESET_ALL)
                _done("Conveyor card health check complete")
                _pause()

            elif selection == SELECTION_EXIT:
                _rule("─", Fore.CYAN)
                print(Fore.GREEN + "  [✓] Session ended. Goodbye." + Style.RESET_ALL)
                _rule("─", Fore.CYAN)
                break

            elif selection == SELECTION_CONFIGURE_MOTOR_WITH_FILE:
                print(Fore.YELLOW + "\n[?] Select Motor Parameters Configuration File..." + Style.RESET_ALL)
                config = load_configuration_file()
                if not config:
                    print(Fore.RED + "[x] No configuration loaded or file invalid. Aborting." + Style.RESET_ALL)
                    continue
                if 'MotorParameters' not in config or not config['MotorParameters']:
                    print(Fore.RED + "[x] 'MotorParameters' key not found or empty in the selected configuration file. Cannot proceed." + Style.RESET_ALL)
                    continue
                print(Fore.GREEN + "[✓] Applying Motor Parameters from selected config file..." + Style.RESET_ALL)
                apply_motor_config(sock, config)

            elif selection == SELECTION_DOWNLOAD_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading DivertX configuration from device to JSON file..." + Style.RESET_ALL)
                download_config_to_file(sock)
                _pause()

            elif selection == SELECTION_DOWNLOAD_MOTOR_CONFIG:
                print(Fore.YELLOW + "\n[?] Downloading Motor Parameters from device to JSON file..." + Style.RESET_ALL)
                download_motor_config_to_file(sock)
                _pause()

            else:
                print(Fore.RED + "[x] Unknown option. Try again." + Style.RESET_ALL)

    except KeyboardInterrupt:
        print(Fore.RED + "\n  [✗] Interrupted by user." + Style.RESET_ALL)
    finally:
        sock.close()
        print(Fore.GREEN + "  [✓] Connection closed." + Style.RESET_ALL)
        _rule("─", Fore.CYAN)


if __name__ == "__main__":
    main()